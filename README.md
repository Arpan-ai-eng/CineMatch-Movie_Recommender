# CineMatch

Select a film to discover five similar movies from a catalog of 4,800. The Streamlit app starts its own FastAPI backend automatically. The browser only connects to Streamlit.

## Deploy on Streamlit Community Cloud

1. Create a repository at [GitHub](https://github.com/new) named `cinematch-streamlit`. Choose **Private** to start with restricted access. For a public portfolio, choose visibility deliberately.
2. Extract the deployment ZIP. In GitHub, select **uploading an existing file** (or **Add file → Upload files**). Drag the contents of the extracted folder into the upload page and commit to `main`. The repository home page should show `streamlit_app.py`, `requirements.txt`, `backend/`, `frontend/` and `.streamlit/`. Keep the images inside their folders. The app uses `.streamlit/config.toml` for its dark theme.
3. Sign in at [Streamlit Community Cloud](https://share.streamlit.io/). Connect your GitHub account. For a private repository, grant access to the repository when prompted.
4. Choose **Create app → Yup, I have an app**. Select your repository, branch `main` and file `streamlit_app.py`. Under **Advanced settings**, select Python 3.12. Click **Deploy**.
5. Once the site loads, select **Avatar**, click **Recommend Movies** and check that the list starts with **Aliens vs Predator: Requiem** and **Aliens**. The first page opens on **Interstellar**.

The app needs no separate backend host, pickle files or notebook. It also works without a TMDB key. If you use the GitHub uploader and skip hidden files, add the theme with **Add file → Create new file** using the name `.streamlit/config.toml` and copy its contents from the ZIP.

## Optional TMDB posters

To get live poster links, ratings and overviews, add one line in **Advanced settings → Secrets** or the deployed app’s **Settings → Secrets**. Replace the example with your own [TMDB API read access token](https://www.themoviedb.org/settings/api).

```toml
TMDB_READ_TOKEN = "your_read_access_token"
```

Alternatively, set `TMDB_API_KEY` to your API key. Keep keys out of GitHub and the Python files. Reboot the app after changing credentials. Without a credential, the app uses local alternate artwork and title cards.

## Run locally

From this folder in Python 3.12, run these commands.

```bash
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

Streamlit starts the API on an available internal loopback port. The cached server is shared by visitors. Each visitor has their own selected film and recommendations. Only set `CINEMATCH_API` if you deliberately want to connect a separate CineMatch FastAPI service.

## How the recommendations work

The original notebook combines plots, genres, keywords, cast and directors into stemmed tags. CountVectorizer creates up to 5,000 features. Cosine similarity ranks the movies. Each row in `backend/catalog.json` contains the title, TMDB ID and the positions of the five best matches. This lets the app serve 24,000 precomputed recommendations from a small file. Ratings do not affect ranking.

To refresh the rankings after changing the model, use your **original notebook environment** with pandas and NumPy installed. Run `python export_matches.py PATH_TO_REBUILT_FOLDER` from this project. That folder must contain your own matching `movies.pkl` and `similarity.pkl`. Commit the updated JSON and reboot the app. Only load trusted pickle files.

[Streamlit deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) · [Streamlit secrets guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management)

This product uses the TMDB API but is not endorsed or certified by TMDB.
