"""Single entry point for local use and Streamlit Community Cloud."""
from pathlib import Path
import os
import runpy
import socket
import threading
import time

import streamlit as st
import uvicorn

st.set_page_config(page_title="CineMatch • Movie recommendations", page_icon="🎬",
                   layout="wide", initial_sidebar_state="collapsed")
ROOT = Path(__file__).resolve().parent


@st.cache_resource
def start_api():
    """One internal FastAPI instance shared by all visitors and Streamlit reruns."""
    from backend.main import app

    # Only this server can access the API. Let the OS choose an available port.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_config=None,
                            access_log=False, loop="asyncio", ws="none")
    server = uvicorn.Server(config)
    worker = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    worker.start()
    deadline = time.monotonic() + 15
    while not server.started:
        if not worker.is_alive() or time.monotonic() > deadline:
            server.should_exit = True
            sock.close()
            raise RuntimeError("FastAPI failed to start. Check backend/catalog.json.")
        time.sleep(0.05)
    return f"http://127.0.0.1:{port}", worker


# An external backend is optional. By default you only need Streamlit.
url = os.environ.get("CINEMATCH_API", "").strip().rstrip("/")
if not url:
    url, worker = start_api()
    if not worker.is_alive():
        start_api.clear()
        url, worker = start_api()

# Execute the UI on every rerun. It requests all movie information through FastAPI.
runpy.run_path(str(ROOT / "frontend" / "app.py"), init_globals={"CLOUD_API_URL": url})
