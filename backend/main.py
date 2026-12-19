"""CineMatch reads the five highest-ranked matches exported from your notebook."""

import base64
import logging
import os
import json
import textwrap
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from functools import lru_cache
from html import escape
from pathlib import Path

import requests
from fastapi import FastAPI, HTTPException, Query, Request
from pydantic import BaseModel

HERE = Path(__file__).resolve().parent
API_KEY = os.getenv("TMDB_API_KEY")
TOKEN = os.getenv("TMDB_READ_TOKEN")
log = logging.getLogger("uvicorn.error")


# Pydantic describes the JSON returned by the API. FastAPI validates these
# fields and displays them in the interactive documentation at /docs.
class Movie(BaseModel):
    movie_id: int
    title: str
    poster_url: str
    overview: str | None = None
    rating: float | None = None


class Recommendation(BaseModel):
    movie: str
    recommendations: list[Movie]


@asynccontextmanager
async def lifespan(app: FastAPI):
    # The notebook already computed cosine scores. Only 5 positions per film
    # are required for the website. Keep the catalog private to FastAPI.
    rows = json.loads((HERE / "catalog.json").read_text(encoding="utf-8"))
    app.state.movies = rows
    app.state.positions = {row["title"].casefold(): i for i, row in enumerate(rows)}
    app.state.titles = sorted((row["title"] for row in rows), key=str.casefold)
    with ThreadPoolExecutor(max_workers=8) as pool:
        app.state.pool = pool
        yield


app = FastAPI(title="CineMatch", lifespan=lifespan)


@lru_cache(maxsize=512)
def fallback_poster(movie_id: int, title: str) -> str:
    """Return a self-contained image URL. No external placeholder service."""
    art = HERE / "art" / f"{movie_id}.webp"
    if art.is_file():
        data = base64.b64encode(art.read_bytes()).decode()
        return "data:image/webp;base64," + data

    # A small illustrated title card for films without bundled or TMDB art.
    colors = [("#442140", "#fc8469"), ("#112f54", "#79dcfd"),
              ("#13474d", "#e6dda5"), ("#43213c", "#ec9ee6"),
              ("#203454", "#ffbe57"), ("#251f54", "#c2a5ff")]
    sky, sun = colors[movie_id % len(colors)]
    x = 95 + movie_id % 205
    lines = textwrap.wrap(title.upper(), width=17, max_lines=4, placeholder="…")
    label = "".join(f'<text x="200" y="{426+i*38}">{escape(line)}</text>'
                    for i, line in enumerate(lines))
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 600">
    <linearGradient id="sky" x2="0" y2="1"><stop stop-color="{sky}"/>
    <stop offset=".6" stop-color="{sun}"/></linearGradient>
    <rect width="400" height="600" fill="url(#sky)"/>
    <circle cx="{x}" cy="210" r="102" fill="{sun}"/>
    <path d="M0 170L105 278 210 230 400 320V600H0" fill="{sky}" opacity=".6"/>
    <path d="M0 280L145 327 344 219 400 245V600H0" fill="{sky}"/>
    <path d="M0 328L163 370 400 302V600H0" fill="#080c18"/>
    <g text-anchor="middle" font-family="monospace" font-weight="bold"
       font-size="31" fill="white">{label}</g></svg>"""
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


@lru_cache(maxsize=1024)
def tmdb_details(movie_id: int) -> dict:
    """Cache successful lookups. A failed request can be retried next time."""
    if not TOKEN and not API_KEY:
        return {}
    headers = {"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}
    params = {} if TOKEN else {"api_key": API_KEY}
    response = requests.get(f"https://api.themoviedb.org/3/movie/{movie_id}",
                            headers=headers, params=params, timeout=(2, 4))
    response.raise_for_status()
    data = response.json()
    return data if isinstance(data, dict) else {}


def movie_details(row: dict) -> Movie:
    movie_id, title = row["movie_id"], row["title"]
    try:
        info = tmdb_details(movie_id)
    except (requests.RequestException, ValueError):
        # Avoid logging the request URL, which may contain the API key.
        log.warning("Using local information for TMDB ID %s.", movie_id)
        info = {}

    path = info.get("poster_path") or row.get("poster_path")
    if isinstance(path, str) and path.startswith("/"):
        poster = "https://image.tmdb.org/t/p/w500" + path
    else:
        poster = fallback_poster(movie_id, title)

    overview = info.get("overview") or row.get("overview")
    rating = info.get("vote_average")
    if rating is None:
        rating = row.get("vote_average", row.get("rating"))
    try:
        rating = float(rating)
        if not 0 <= rating <= 10:
            rating = None
    except (ValueError, TypeError):
        rating = None
    return Movie(movie_id=movie_id, title=title, poster_url=poster,
                 overview=overview if isinstance(overview, str) else None, rating=rating)


# @app.get connects a URL and the GET method to the function below it.
@app.get("/")
def health():
    return {"status": "API is running"}


@app.get("/movies", response_model=list[str])
def list_movies(request: Request):
    return request.app.state.titles


@app.get("/featured-posters", response_model=list[str])
def featured_posters(request: Request):
    state = request.app.state
    featured = ["Interstellar", "The Matrix", "The Martian", "Inception",
                "Guardians of the Galaxy", "The Godfather", "Space Cowboys",
                "Avatar", "Apollo 13", "The Dark Knight", "Silent Running", "Gravity"]
    indices = [state.positions[t.casefold()] for t in featured if t.casefold() in state.positions]
    # Other catalogs may have different films. Fill the remaining slots.
    indices = list(dict.fromkeys(indices + list(state.positions.values())))[:12]
    rows = [state.movies[i] for i in indices]
    urls = [movie.poster_url for movie in state.pool.map(movie_details, rows)]
    return (urls * 2)[:12]


@app.get("/recommend", response_model=Recommendation)
def recommend(request: Request, movie: str = Query(..., min_length=1, max_length=512)):
    # Query(...) makes 'movie' a required URL parameter, e.g. ?movie=Avatar.
    state = request.app.state
    index = state.positions.get(movie.strip().casefold())
    if index is None:
        raise HTTPException(status_code=404, detail="Movie not found. Choose a title from /movies.")

    # Positions already exclude the selected movie. Preserve the notebook order.
    seed = state.movies[index]
    rows = [state.movies[i] for i in seed["picks"]]
    results = list(state.pool.map(movie_details, rows))
    return Recommendation(movie=seed["title"], recommendations=results)
