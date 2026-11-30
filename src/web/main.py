"""The web app: a small, single-user UI over the activity-wheel generator."""
import os
from dataclasses import dataclass, field
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import formatting
from .jobs import JobRunner
from .strava import StravaAuth, StravaClient
from .wheel import DEFAULT_OPTIONS, describe_options

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="Activity wheel")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
templates.env.filters["km"] = formatting.km
templates.env.filters["metres"] = formatting.metres
templates.env.filters["ride_date"] = formatting.ride_date
templates.env.filters["date_range"] = formatting.date_range
templates.env.filters["file_size"] = formatting.file_size
templates.env.globals["describe_options"] = describe_options


@dataclass
class AppState:
    auth: object | None = None
    client: object | None = None
    source: str = "gpx"
    uploads: dict = field(default_factory=dict)
    upload_errors: dict = field(default_factory=dict)
    fetch: object | None = None
    options: object = DEFAULT_OPTIONS
    result: object | None = None
    result_version: int = 0
    view: str = "empty"
    chosen: set | None = None
    jobs: JobRunner = field(default_factory=JobRunner)
    banner: dict | None = None
    toast: str | None = None


state = AppState()


def reset_state() -> None:
    """Rebuild the app state from the environment (tests call this in setUp)."""
    global state
    client_id = os.environ.get("STRAVA_CLIENT_ID", "")
    client_secret = os.environ.get("STRAVA_CLIENT_SECRET", "")
    auth = StravaAuth(client_id, client_secret) if client_id and client_secret else None
    state = AppState(auth=auth, client=StravaClient(auth) if auth is not None else None)


reset_state()


def render_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "index.html", {
        "state": state,
        "busy": state.jobs.busy(),
    })


@app.get("/", response_class=HTMLResponse)
def page(request: Request):
    return render_page(request)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/source/{name}", response_class=HTMLResponse)
def source(request: Request, name: str):
    if name not in ("gpx", "strava"):
        raise HTTPException(status_code=404)
    state.source = name
    return templates.TemplateResponse(request, "_side.html", {
        "state": state,
        "busy": state.jobs.busy(),
    })
