# CineMatch | Use streamlit_app.py in the repository root to run this project.
#
# HOW TO READ THIS FILE
# Start at STEP 1 below for the page flow. Look up each function as you meet it.
# Search for CHECK to find experiments. The optional st.write lines are commented out.
# Your original recommended('Avatar') is now split across two files.
# This file sends 'Avatar' and shows the results. In backend/main.py, recommend()
# reads the five closest matches exported from your notebook.
"""CineMatch UI. The FastAPI server owns all movie data and ranking."""

# base64 embeds the banner image in the stylesheet. 
# random powers Surprise me. escape keeps a title such as 'A & B' intact in HTML.
# Path locates the banner relative to this file even if the terminal is elsewhere.
import base64
import random
from html import escape
from pathlib import Path
from urllib.parse import urlencode

# requests talks to FastAPI. The alias st is short for streamlit.
# The browser displays the page while this Python script runs on the Streamlit server.
import requests
import streamlit as st

# Wide mode makes room for the five cards. The API variable supplies the common
# part of every URL. rstrip removes a trailing slash to avoid a double slash.

API = CLOUD_API_URL  # supplied by streamlit_app.py


# WHY use one helper for three endpoints?
# Every HTTP call needs the same base address, error check and JSON conversion.
# For get_json("/recommend", movie="Avatar"), Python collects the extra keyword
# argument in **params as {"movie": "Avatar"}. requests sends it as ?movie=Avatar.
def get_json(endpoint, **params):
    """requests encodes spaces, ampersands and other characters for us."""
    # The two timeouts allow 3 seconds to connect and 18 seconds between reads.
    # CHECK — temporarily add the line below to inspect the arguments.
    # st.write(endpoint, params)
    response = requests.get(API + endpoint, params=params, timeout=(3, 18))
    # Raise an HTTPError for a 4xx or 5xx status before treating the body as a result.
    # .json() converts the response into Python data. /movies returns a list.
    # The /recommend response is a dictionary holding a title and a list of movies.
    response.raise_for_status()
    return response.json()


# A decorator changes how a function is called. This one reuses the two lists for
# up to 1,800 seconds (30 minutes). Only catalog() is cached here. Selecting a
# movie does not download the whole catalog again on each Streamlit rerun.
@st.cache_data(ttl=1800, show_spinner=False)
def catalog():
    # Streamlit reruns this script on widget changes. Reuse these two lists.
    return get_json("/movies"), get_json("/featured-posters")


# A connection failure means the server could not be reached. A 404 means the
# server replied but could not find the requested resource. st.error displays
# a message. st.stop below prevents the page from using missing data.
def api_error(error):
    if isinstance(error, requests.exceptions.ConnectionError):
        st.error("The recommendation service is unavailable. Please retry.")
    elif isinstance(error, requests.exceptions.Timeout):
        st.error("FastAPI took too long to respond. Please try again.")
    elif isinstance(error, requests.HTTPError) and error.response.status_code == 404:
        st.error("This title is no longer available. Refresh the catalog and try again.")
    else:
        st.error("Could not read the movie data. Please try again shortly.")
    # Retry clears the cached catalog and any saved input and result.
    # pop(key, None) also works when that key is already absent.
    if st.button("Retry", key="retry"):
        catalog.clear()
        st.session_state.pop("seed", None)
        st.session_state.pop("result", None)
        st.rerun()
    st.stop()


# Streamlit normally displays Markdown. This small wrapper lets our templates
# render HTML and CSS. Use escape() on movie text before adding it to a template.
def html(markup):
    # Only use trusted templates. Escape API text before inserting it into HTML.
    st.markdown(markup, unsafe_allow_html=True)


# The banner is a static decoration. Cache its encoded text to avoid rereading
# the image on every click. A missing hero.webp gives an empty string.
@st.cache_data(show_spinner=False)
def banner_image():
    # This is a decorative UI asset. All movie posters come from the API.
    path = Path(__file__).with_name("hero.webp")
    return base64.b64encode(path.read_bytes()).decode() if path.exists() else ""


# You can skip the CSS while studying the recommendation logic.
# Search within this function for floatPosters (background movement), cardReveal
# (entrance), scale(1.06) (hover), and @media (phone layout and reduced motion).
# The last line replaces HERO_IMAGE with the actual image data.
def style_page():
    css = """
<style>
.stApp {background:#0b0f19; color:#f6f7fb; isolation:isolate}
header[data-testid="stHeader"], #MainMenu, footer {display:none}
[data-testid="stMainBlockContainer"] {
    max-width:1240px; padding:1.7rem 3rem 2rem; margin:auto;
}
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] {gap:0}
.st-key-wall, .st-key-theme {height:0!important; margin:0!important; min-height:0}
/* The wall never catches a click. The vignette softens bright posters. */
.wall {position:fixed; inset:0; pointer-events:none; z-index:0; overflow:hidden}
.wall-grid {position:absolute; inset:-24% -9%; display:grid;
    grid-template-columns:repeat(6,1fr); gap:18px; transform:rotate(-12deg)}
.wall img {display:block; width:100%; height:100%; object-fit:cover;
    opacity:0.18; filter:blur(2px); border-radius:14px;
    animation:floatPosters 28s ease-in-out infinite alternate}
.wall img:nth-child(3n) {animation-duration:36s; animation-direction:alternate-reverse}
.wall:after {content:""; position:absolute; inset:0;
    background:radial-gradient(ellipse at center,rgba(11,15,25,.86) 15%,rgba(11,15,25,.56) 70%,rgba(5,8,16,.76))}
@keyframes floatPosters {
    from {transform:translate3d(-2%,7%,0)} to {transform:translate3d(3%,-9%,0)}
}
.st-key-nav,.st-key-hero,.st-key-results,.st-key-credit {position:relative; z-index:1}
.st-key-nav {margin-bottom:23px}
.brand {display:flex; align-items:center; gap:10px; font-size:27px;
    font-weight:780; letter-spacing:-1px; line-height:1.3}
.brand b,.gold {color:#ffc354}
.st-key-nav button,.st-key-random button {background:transparent; border:0;
    box-shadow:none; color:#d1d6e0; padding:6px 0; min-height:32px}
.st-key-nav button p,.st-key-random button p {font-size:14px; font-weight:500}
.st-key-nav button:hover,.st-key-random button:hover {color:#ffc354;background:transparent}
.st-key-nav [data-testid="stPopover"] button > svg:last-child {display:none}
.st-key-hero {overflow:hidden; border-radius:24px; padding:clamp(28px,3.5vw,49px);
    background:rgba(15, 23, 42, 0.75);
    background-image:linear-gradient(90deg,rgba(7,13,25,.87),rgba(7,13,25,.65) 52%,transparent 73%),
                     url('data:image/webp;base64,HERO_IMAGE');
    background-size:cover; background-position:center 41%; backdrop-filter:blur(12px);
    border:1px solid #ffffff29; box-shadow:0 10px 40px #02071257,0 0 24px #ffbe4509;
    gap:0!important}
.kicker {color:#ffcb6b; font-size:11px; text-transform:uppercase; letter-spacing:2.4px;
    font-weight:700; display:flex; gap:10px; align-items:center; margin-bottom:13px}
.kicker:before {content:""; width:26px; height:2px; background:#ffbe45}
.st-key-hero h1 {font-size:clamp(40px,4.5vw,64px); letter-spacing:-.052em; line-height:1.12;
    font-weight:750; color:#fff; padding:0; margin:0}
.st-key-hero h1 em {font-family:Georgia,serif; font-weight:500; color:#ffca69;
    letter-spacing:-.055em; font-size:1.08em}
.description {color:#d8dce6; font-size:17px; line-height:1.5; margin:11px 0 28px}
.st-key-controls {width:min(100%,615px)!important; max-width:100%}
.st-key-controls [data-testid="stHorizontalBlock"] {gap:12px; align-items:center}
.st-key-controls [data-testid="stSelectbox"] [role="group"] {
    background:rgba(15, 23, 42, 0.75); backdrop-filter:blur(12px);
    border:1px solid #ffffff50; box-shadow:0 0 15px #b0c8ff0d;
    border-radius:12px; height:52px!important; padding:0 6px; color:white}
.st-key-controls [data-testid="stSelectbox"] [role="group"]:focus-within {border-color:#ffc354}
.st-key-controls button[kind="primary"] {min-height:52px; border-radius:12px;
    color:#171107; background:linear-gradient(110deg,#ffcc65,#ffb639);
    border:1px solid #ffd986; box-shadow:0 4px 22px #ffac321e;
    transition:transform .2s, box-shadow .2s; padding:0 12px}
.st-key-controls button[kind="primary"] p {font-size:15px; font-weight:700}
.st-key-controls button[kind="primary"]:hover {transform:translateY(-2px);
    box-shadow:0 6px 24px #ffac3240}
.st-key-results {margin-top:28px; gap:18px!important}
.section-title {display:flex; align-items:center; gap:12px; font-weight:650;
    letter-spacing:-.65px; font-size:clamp(21px,2.1vw,29px); line-height:1.25}
.section-title:before {content:""; display:block; height:24px; width:4px; flex:none;
    background:#ffc354; border-radius:5px}
.st-key-cards [data-testid="stHorizontalBlock"] {display:grid!important;
    grid-template-columns:repeat(5,minmax(0,1fr)); gap:clamp(12px,1.5vw,22px)!important}
.st-key-cards [data-testid="stColumn"] {min-width:0!important; width:100%!important}
.st-key-cards [data-testid="stMarkdownContainer"] p, .st-key-nav p,.st-key-results p {margin:0}
.st-key-controls [data-testid="stSelectbox"] [role="combobox"] {font-size:16px}
.st-key-nav [data-testid="stHorizontalBlock"],.st-key-results > [data-testid="stHorizontalBlock"] {align-items:center}
.st-key-cards [data-testid="stColumn"]:hover {z-index:3}
@keyframes cardReveal {
    from {opacity:0; transform:translateY(23px)} to {opacity:1; transform:translateY(0)}
}
/* Separate wrappers prevent the entrance animation overriding hover scale. */
.reveal {animation:cardReveal .55s ease-out backwards}
a.watch-now {display:inline-flex; align-items:center; justify-content:center; gap:8px;
    color:#ffcf79!important; text-decoration:none!important; font-size:14px;
    font-weight:650; min-height:44px; border-radius:11px; padding:0 12px;
    border:1px solid #ffbf4c54; background:#ffbb4212; transition:background .2s,color .2s}
.reveal a.watch-now {width:100%; margin-top:12px; box-sizing:border-box}
.watch-row {display:flex; align-items:center; flex-wrap:wrap; gap:6px 16px;
    margin-top:16px; color:#d2d8e4; font-size:13px; max-width:615px}
.watch-row span {flex:1 1 240px}
a.watch-now:hover,a.watch-now:focus-visible {background:#ffc354; color:#171107!important}
a.watch-now:focus-visible {outline:2px solid white; outline-offset:3px}
a.movie-card {display:block; border-radius:15px; overflow:hidden;
    background:rgba(15,23,42,.75); border:1px solid #ffffff20; backdrop-filter:blur(12px);
    text-decoration:none!important; color:#f8f9ff!important; box-shadow:0 8px 22px #0003;
    transition:transform .3s ease, box-shadow .3s ease,border-color .3s ease}
a.movie-card:hover,a.movie-card:focus-visible {transform:scale(1.06);
    border-color:#ffc659b5; box-shadow:0 8px 32px #f8a62d38,0 14px 42px #c4293922}
.cover {aspect-ratio:2/3; position:relative; overflow:hidden; background:#161e2e}
.cover img {width:100%; height:100%; object-fit:cover; display:block}
.rating {position:absolute; top:10px; right:10px; padding:4px 9px; font-size:13px;
    border-radius:9px; color:#ffce72; background:#070a13da; font-weight:700}
.caption {display:flex; justify-content:space-between; align-items:center; gap:8px;
    padding:10px 14px; min-height:66px; font-size:16px; line-height:1.35; font-weight:600}
.caption span {display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical;
    overflow:hidden; overflow-wrap:anywhere}
.caption svg {color:#98a1b2; flex:none}
.movie-card:hover .caption svg {color:#ffc354}
.synopsis {position:absolute; bottom:0; left:0; right:0; padding:40px 14px 14px;
    background:linear-gradient(transparent,#070c19ee 28%); opacity:0; transition:opacity .25s}
.synopsis span {font-size:14px; line-height:1.45; display:-webkit-box;
    -webkit-line-clamp:6; -webkit-box-orient:vertical; overflow:hidden}
.movie-card:is(:hover,:focus-visible) .synopsis {opacity:1}
.fineprint {font-size:12px; color:#a6afbe; text-align:center; margin-top:28px}
@media(max-width:950px) {
    [data-testid="stMainBlockContainer"] {padding:20px 22px}
    .st-key-hero {background-position:62% 40%}
    .caption {font-size:14px; padding:8px 10px; gap:4px}
}
@media(max-width:760px) {
    [data-testid="stMainBlockContainer"] {padding:15px 16px 26px}
    .st-key-hero {padding:75px 20px 23px; border-radius:18px; background-position:76% center}
    .st-key-hero:before {content:""; position:absolute; inset:0; z-index:-1;
        background:linear-gradient(transparent,#060a15ba 44%,#060a15f2)}
    .st-key-hero h1 {font-size:clamp(37px,8vw,46px); max-width:400px}
    .description {font-size:15px;margin:8px 0 18px}
    .st-key-nav {margin-bottom:15px}
    .brand {font-size:23px;gap:6px}
    .st-key-results {margin-top:24px;gap:14px!important}
    .st-key-controls [data-testid="stHorizontalBlock"] {flex-direction:column;align-items:stretch}
    .st-key-controls [data-testid="stColumn"] {width:100%!important; flex:1 1 auto!important}
    .st-key-cards [data-testid="stHorizontalBlock"] {grid-template-columns:repeat(2,minmax(0,1fr));row-gap:16px!important}
    .wall-grid {grid-template-columns:repeat(3,1fr)}
    .synopsis span {-webkit-line-clamp:4;font-size:13px}
    .st-key-random button p {font-size:13px}
    .section-title {font-size:20px;gap:8px}
}
@media(prefers-reduced-motion:reduce) {
    .wall img,.reveal {animation:none!important}
    a.movie-card,.st-key-controls button {transform:none!important; transition:none!important}
}
</style>"""
    html(css.replace("HERO_IMAGE", banner_image()))


# Each URL becomes one background image. enumerate gives both its position i
# and its URL. A different animation delay makes posters drift out of sync.
def show_wall(urls):
    images = "".join(f'<img src="{escape(url)}" alt="" style="animation-delay:-{i*3}s">'
                     for i, url in enumerate(urls))
    html(f'<div aria-hidden="true" class="wall"><div class="wall-grid">{images}</div></div>')


# These verified pages save a click for the opening recommendations and
# distinguish films with identical names. Other movies use a title search.
WATCH_PAGES = {
    "Interstellar": "interstellar",
    "Guardians of the Galaxy": "guardians-of-the-galaxy",
    "Silent Running": "silent-running",
    "Space Cowboys": "space-cowboys",
    "The Martian": "the-martian",
    "Apollo 13": "apollo-13",
    "Avatar": "avatar",
    "Batman": "batman",
    "Batman (TMDB 2661)": "batman-1966",
    "The Host": "the-host",
    "The Host (TMDB 1255)": "the-host-2006",
    "Out of the Blue": "out-of-the-blue",
}


def watch_link(title):
    """Build the same Watch Now button for a selection or a recommendation."""
    # We only link to providers. A visitor can check availability without
    # sending any title to an external website until they click the link.
    site = "JustWatch India"
    if title == "Night of the Living Dead":
        site = "Plex"
        url = "https://watch.plex.tv/movie/night-of-the-living-dead-1968"
    elif title in WATCH_PAGES:
        url = "https://www.justwatch.com/in/movie/" + WATCH_PAGES[title]
    else:
        # A TMDB number is an internal ID. Use the year for this remake.
        query = "Out of the Blue 2006" if title == "Out of the Blue (TMDB 10844)" else title
        # urlencode keeps '&', '+' and '#' inside the title instead of
        # letting the browser treat them as part of the URL structure.
        url = "https://www.justwatch.com/in/search?" + urlencode({"q": query})

    # escape protects the HTML markup. The new tab keeps CineMatch open.
    label = escape(f"Watch Now – {title} · Check availability on {site}")
    return f"""<a class="watch-now" href="{escape(url)}" target="_blank"
rel="noopener noreferrer" aria-label="{label}" title="{label}">
<svg width="14" height="14" viewBox="0 0 16 16" aria-hidden="true">
<path fill="currentColor" d="M3 1.8v12.4L14 8z"/></svg>Watch Now</a>"""


# This replaces print(movie.iloc[i[0]].title) in your notebook.
# Here movie is ONE dictionary from FastAPI, unlike the notebook's full DataFrame.
# rank starts at 0 and controls the animation delay. It is not a similarity score.
def show_card(movie, rank):
    title = escape(movie["title"])
    image = escape(movie["poster_url"])
    link = f'https://www.themoviedb.org/movie/{int(movie["movie_id"])}'
    badge = synopsis = ""
    # get() returns None for a missing field. Checking 'is not None' preserves 0.0.
    # The format .1f displays one decimal place. Missing data leaves the badge empty.
    if movie.get("rating") is not None:
        badge = f'<div class="rating">★ {movie["rating"]:.1f}</div>'
    if movie.get("overview"):
        synopsis = f'<div class="synopsis"><span>{escape(movie["overview"])}</span></div>'
    # An f-string fills the template with the variables above. With rank * 95,
    # the five cards start at 0, 95, 190, 285 and 380 milliseconds.
    html(f"""<div class="reveal" style="animation-delay:{rank * 95}ms">
<a class="movie-card" href="{link}" target="_blank" rel="noopener noreferrer"
   aria-label="Open {title} on TMDB" title="{title}">
<div class="cover"><img src="{image}" alt="{title} poster">{badge}{synopsis}</div>
<div class="caption"><span>{title}</span>
<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor"
 stroke-width="2" stroke-linecap="round"><path d="M6 18 18 6M6 6h12v12"/></svg>
</div></a>{watch_link(movie["title"])}</div>""")


# This callback runs when Surprise me is pressed. It excludes the current
# selection and sets the next input before Streamlit draws the selectbox again.
# The random_pick flag tells STEP 4 to request recommendations once.
def surprise(titles):
    # Callbacks run before the selectbox is rendered, so its value can change.
    st.session_state.seed = random.choice([t for t in titles if t != st.session_state.seed])
    st.session_state.random_pick = True


# STEP 1 | Draw the page and its help menu.
# Defining the functions above does not send a recommendation request.
# On a widget interaction, Streamlit runs the script again from the top.
with st.container(key="theme"):
    style_page()

with st.container(key="nav", horizontal=True, horizontal_alignment="distribute",
                  vertical_alignment="center"):
    html("""<div class="brand"><svg width="36" height="36" viewBox="0 0 36 36" fill="none">
<rect x="1" y="3" width="34" height="30" rx="8" fill="#ffc354"/>
<path d="M14 11L25 18L14 25Z" fill="#10141e"/>
<path d="M5 9h3m-3 6h3m-3 6h3m-3 6h3M28 9h3m-3 6h3m-3 6h3m-3 6h3"
 stroke="#10141e" stroke-width="3"/></svg><span>Cine<b>Match</b></span></div>""")
    with st.popover("How it works", icon=":material/info:"):
        st.markdown("**Find a movie in three steps**")
        st.write("1. Type a title in the search box and choose a match.\n"
                 "2. Click **Recommend Movies** to compare its tags with the catalog.\n"
                 "3. Open any poster to see the film on TMDB.")
        st.caption("Cosine similarity compares words from plots, genres, keywords, "
                   "cast and directors. Ratings do not affect the ranking.")

# STEP 2 | Ask for the two lists and unpack the pair returned by catalog().
# titles feeds the dropdown. posters feeds the decorative background.
try:
    titles, posters = catalog()
    # CHECK — the supplied catalog has 4,800 titles and 12 background images.
    # st.write(len(titles), titles[:3], len(posters))
except requests.RequestException as error:
    api_error(error)

with st.container(key="wall"):
    show_wall(posters)

# STEP 3 | Let the viewer choose the argument to recommended(movie_name).
# Your notebook supplied 'Avatar' directly. Here the selectbox supplies selected.
with st.container(key="hero"):
    html(f"""<div class="kicker">{len(titles):,} movies to explore</div>
<h1>Find your next <em>favorite.</em></h1>
<div class="description">Pick a movie you love. Get five more like it.</div>""")
    with st.container(key="controls"):
        # The ratio 1.6 to 1 gives the search box more space than the button.
        # default is a position in the alphabetical dropdown, not a matrix row.
        # key="seed" links this widget to st.session_state.seed.
        search, submit = st.columns([1.6, 1], gap="small")
        default = titles.index("Interstellar") if "Interstellar" in titles else 0
        with search:
            selected = st.selectbox("Search for a movie", titles, index=default, key="seed",
                                    icon=":material/search:", label_visibility="collapsed")
        with submit:
            clicked = st.button("Recommend Movies", type="primary", width="stretch",
                                icon=":material/auto_awesome:")
    # This link follows the dropdown immediately, even before Recommend Movies.
    html(f"""<div class="watch-row">{watch_link(selected)}
<span>Check JustWatch India or Plex for free and ad-supported streams.
Some movies require payment.</span></div>""")

# CHECK — choose Avatar without clicking Recommend Movies. Try uncommenting
# the next line. The new widget value can differ from the last submitted result.
# st.write("Selection", selected, "Button clicked", clicked)
#
# STEP 4 | Decide when to request rankings.
# The first visit has no result, so it shows Interstellar automatically.
# A normal selection reruns the script but keeps the previous cards until a click.
# pop consumes the Surprise me flag so it does not fire on the next rerun.
# Keep the last submitted result while the user browses the selectbox.
# The first visit shows a real example, fetched through the same API.
random_pick = st.session_state.pop("random_pick", False)
if clicked or random_pick or "result" not in st.session_state:
    try:
        with st.spinner("Finding your next watch..."):
            # This is the closest equivalent to your call recommended('Avatar').
            # FastAPI looks up the title and reads five precomputed cosine matches.
            # The spinner just shows that we are waiting. Saving the returned dictionary
            # in session_state keeps it available across reruns within this session.
            st.session_state.result = get_json("/recommend", movie=selected)
    except requests.RequestException as error:
        api_error(error)

# STEP 5 | Use the submitted response for both the heading and the five cards.
result = st.session_state.result
# CHECK — uncomment these lines to inspect the response.
# st.write(result["movie"])
# st.write([film["title"] for film in result["recommendations"]])
# This shows just the titles without printing long poster data URLs.
with st.container(key="results"):
    with st.container(horizontal=True, horizontal_alignment="distribute",
                      vertical_alignment="center"):
        html(f'<div class="section-title"><span>More like <span class="gold">'
             f'{escape(result["movie"])}</span></span></div>')
        st.button("Surprise me", icon=":material/shuffle:", key="random",
                  on_click=surprise, args=(titles,))
    with st.container(key="cards"):
        # st.columns(5) makes five display areas. zip pairs each area with one film.
        # enumerate adds a position. On the first iteration, rank is 0, column is
        # the first display area, and movie holds the first recommended film.
        # 'with column' sends the card into that area.
        for rank, (column, movie) in enumerate(zip(st.columns(5), result["recommendations"])):
            with column:
                show_card(movie, rank)

with st.container(key="credit"):
    html('<div class="fineprint">This product uses the TMDB API but is not endorsed '
         'or certified by TMDB.</div>')
