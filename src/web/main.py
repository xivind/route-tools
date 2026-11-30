"""The web app: a small, single-user UI over the activity-wheel generator."""
import io
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import gpxpy.gpx
import requests
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from PIL import Image

from . import formatting
from .jobs import JobRunner
from .strava import StravaAuth, StravaClient
from .wheel import (DAY_NAME, DEFAULT_OPTIONS, HTML_NAME, PNG_NAME, NoTracksError,
                    describe_options, is_gpx_name, load_generator, make_wheel,
                    parse_options, safe_gpx_name)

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
templates.env.globals["PNG_NAME"] = PNG_NAME
templates.env.globals["HTML_NAME"] = HTML_NAME
templates.env.globals["DAY_NAME"] = DAY_NAME

FRAME_CLASS = {"dark": "dark", "white": "white", "transparent": "checker"}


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


# --- rendering helpers -----------------------------------------------------

def render(name: str, **context) -> str:
    context.setdefault("state", state)
    return templates.get_template(name).render(**context)


def side_html(busy: bool | None = None, errors: dict | None = None, oob: bool = False) -> str:
    return render("_side.html", busy=state.jobs.busy() if busy is None else busy,
                  errors=errors or {}, oob=oob)


def _result_context() -> dict:
    result = state.result
    background = state.options.background
    if result.kind == "png":
        width, height = Image.open(io.BytesIO(result.files[PNG_NAME])).size
        summary = f"PNG image, {background}, {width:,} \N{MULTIPLICATION SIGN} {height:,} px"
    else:
        summary = f"Interactive pages, {background}"
    return {
        "result": result,
        "summary": summary,
        "frame": FRAME_CLASS[background],
        "distance": f"{result.totals.distance_km:,.1f}",
        "elevation": f"{result.totals.elev_gain_m:,.0f}",
        "transit": f"{result.totals.transit_km:,.1f}",
    }


def view_html() -> str:
    if state.view == "result" and state.result is not None:
        return render("_result.html", **_result_context())
    return render("_empty.html")


def main_html() -> str:
    """The inner HTML of `#main`: a running job, a pending banner, or the view."""
    if state.jobs.busy():
        return render("_status.html", status=state.jobs.status)
    banner, state.banner = state.banner, None
    parts = []
    if banner is not None:
        parts.append(render("_banner.html", banner=banner))
    parts.append(view_html())
    return "".join(parts)


def banner_for(error: BaseException, kind: str = "wheel") -> dict:
    if isinstance(error, NoTracksError):
        return {"title": "No rides to draw",
                "text": "The GPX files held no rides.", "retry": None}
    if isinstance(error, requests.RequestException):
        return {"title": "Could not download the map",
                "text": "OpenStreetMap did not answer, so the PNG could not be made. "
                        "Check the server's internet connection and try again.",
                "retry": kind}
    if isinstance(error, (gpxpy.gpx.GPXException, UnicodeDecodeError)):
        return {"title": "A GPX file could not be read",
                "text": "The generator could not read one of the GPX files. "
                        "Remove it and try again.",
                "retry": None}
    if isinstance(error, (ValueError, load_generator().WheelSaveError)):
        return {"title": "The wheel could not be made", "text": str(error), "retry": None}
    return {"title": "Something went wrong", "text": "Try again.", "retry": None}


def _wheel_work(uploads: dict, options):
    def work(progress):
        progress(0, None, "Preparing rides")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            for name, data in uploads.items():
                (path / name).write_bytes(data)
            progress(0, None, "Making wheel and downloading map tiles"
                     if options.output == "png" else "Making wheel")
            return make_wheel(path, options)
    return work


def _apply(job) -> None:
    if job.error is not None:
        state.banner = banner_for(job.error, job.kind)
        return
    if job.kind == "wheel":
        state.result = job.result
        state.result_version += 1
        state.view = "result"


# --- routes ----------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
def page(request: Request):
    toast, state.toast = state.toast, None
    return templates.TemplateResponse(request, "index.html", {
        "state": state,
        "busy": state.jobs.busy(),
        "main": main_html(),
        "toast": toast,
    })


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
        "errors": {},
    })


@app.post("/gpx", response_class=HTMLResponse)
def upload_gpx(files: list[UploadFile] = File(default=[])):
    if not files:
        return HTMLResponse(render("_source_gpx.html"))
    for upload in files:
        if not is_gpx_name(upload.filename):
            state.upload_errors = {"files": f"Only .gpx files can be added: {upload.filename}"}
            return HTMLResponse(render("_source_gpx.html"))
    taken = set()
    uploads = {}
    for upload in files:
        uploads[safe_gpx_name(upload.filename, taken)] = upload.file.read()
    state.uploads = uploads
    state.upload_errors = {}
    return HTMLResponse(render("_source_gpx.html"))


@app.post("/gpx/clear", response_class=HTMLResponse)
def clear_gpx():
    state.uploads = {}
    state.upload_errors = {}
    return HTMLResponse(render("_source_gpx.html"))


@app.post("/generate", response_class=HTMLResponse)
async def generate(request: Request):
    options, errors = parse_options(await request.form())
    if options is None:
        return HTMLResponse(side_html(errors=errors),
                            headers={"HX-Retarget": "#side", "HX-Reswap": "outerHTML"})
    if state.source == "gpx" and not state.uploads:
        return HTMLResponse(side_html(errors={"files": "Add at least one GPX file."}),
                            headers={"HX-Retarget": "#side", "HX-Reswap": "outerHTML"})
    if state.jobs.busy():
        banner = {"title": "Another job is running",
                  "text": "Wait until it is done, then try again.", "retry": None}
        return HTMLResponse(render("_banner.html", banner=banner)
                            + render("_status.html", status=state.jobs.status))
    state.options = options
    state.jobs.start("wheel", "Making wheel", _wheel_work(dict(state.uploads), options))
    return HTMLResponse(render("_status.html", status=state.jobs.status)
                        + side_html(busy=True, oob=True))


@app.get("/status", response_class=HTMLResponse)
def status(request: Request):
    finished = state.jobs.take_finished()
    if finished is None:
        return HTMLResponse(main_html())
    _apply(finished)
    body = main_html() + side_html(oob=True)
    if finished.error is None and finished.kind == "wheel":
        body += ('<div hx-swap-oob="beforeend:#toasts">'
                 + render("_toast.html", toast="Wheel ready") + "</div>")
    return HTMLResponse(body)


@app.get("/result/{name}")
def result_file(name: str, download: int = 0):
    if state.result is None or name not in state.result.files:
        raise HTTPException(status_code=404)
    headers = {"Content-Disposition": f'attachment; filename="{name}"'} if download else {}
    media_type = "image/png" if name.endswith(".png") else "text/html; charset=utf-8"
    return Response(state.result.files[name], media_type=media_type, headers=headers)
