"""Optional offline step. Run with the Python environment of the full project."""
import json
import pickle
import sys
from pathlib import Path


def export(folder):
    # Only open your own trusted notebook outputs. This script is never run by the app.
    import numpy as np
    import pandas as pd

    movie = pd.read_pickle(folder / "movies.pkl").reset_index(drop=True)
    with (folder / "similarity.pkl").open("rb") as f:
        scores = np.asarray(pickle.load(f))
    if scores.shape != (len(movie), len(movie)) or not np.isfinite(scores).all():
        raise ValueError("Expected matching movies and similarity files.")
    titles = movie.title.str.strip().tolist()
    if len(titles) < 6 or len(set(t.casefold() for t in titles)) != len(titles):
        raise ValueError("Provide at least six movies with distinct display names.")
    catalog = []
    for i, title in enumerate(titles):
        # This is the notebook's descending ranking, with equal scores in row order.
        ranking = np.argsort(-scores[i], kind="stable")
        top_five = ranking[ranking != i][:5].tolist()
        catalog.append(dict(title=title, movie_id=int(movie.iloc[i].movie_id), picks=top_five))
    path = Path(__file__).parent / "backend" / "catalog.json"
    path.write_text(json.dumps(catalog, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("Exported", len(catalog), "films to", path)


if __name__ == "__main__":
    export(Path(sys.argv[1]))
