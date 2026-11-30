# Activity Wheel Web App — progress log

Handover log for the plan `2026-11-28-web-container.md`. Updated after every task. Sections at the top are running: **Blocked** (open questions) and **Not verified** (checks that could not be run here).

## Blocked

- None.

## Not verified

- Docker is not installed on this machine, so the image build, `HEALTHCHECK` and container run (Task 12) cannot be checked here; the same files were checked without Docker instead (uvicorn with the log config, `web/healthcheck.py` against the running server, `generate-wheel.py --help`).
- A real Strava login, a live ride fetch and live rate-limit behaviour cannot be checked here; all Strava tests mock `requests`.
- No browser binary was found on this machine, so the page cannot be compared by eye with the sketches (`design/route-tools/sketches/`) here, and the ride-list JavaScript (day colours, the chosen count, `Choose all`/`Choose none`, the Make-wheel label) is only exercised by reading the rendered HTML, not in a browser.

## Task 1: Project setup
- Status: done
- Commit: `ef698e4 Add project dependencies and web package skeleton`.
- Files: created `pyproject.toml`, `uv.lock`, `.env.example`, `src/web/__init__.py`, this log; changed `.gitignore`.
- Tests: `uv run python -m unittest discover -s tests -v` → 21 tests, OK.
- Decisions: the per-task log format asks for the task's own commit hash, which cannot be inside the commit that creates the log without rewriting history; recorded the subject here and the hash is filled in at the next update. Left uv's resolved lower bounds (for example `numpy>=2.4.6`) rather than pinning exact versions; `uv.lock` is the source of truth.
- Deviations: none from the plan's files or commands.
- Open: none.

## Task 2: Formatting helpers
- Status: done
- Commit: `Add UI formatting helpers`.
- Files: created `src/web/formatting.py`, `tests/test_web_formatting.py`.
- Tests: `uv run python -m unittest discover -s tests -v` → 26 tests, OK.
- Decisions: fixed English weekday/month tuples instead of `strftime`, so output is locale-independent; `file_size` rounds KB (minimum 1) and shows MB with one decimal.
- Deviations: none.
- Open: none.

## Task 3: Wheel options and safe GPX names
- Status: done
- Commit: `Add wheel options and safe GPX file names`.
- Files: created `src/web/wheel.py`, `tests/test_web_wheel.py`.
- Tests: `uv run python -m unittest discover -s tests -v` → 35 tests, OK.
- Decisions: `transparent_theme` is only read (and validated) when the background is transparent, otherwise ignored; `map_scale` is only validated for PNG output; `parse_options` collects every error instead of stopping at the first.
- Deviations: none.
- Open: none.

## Task 4: Running the generator and reading totals
- Status: done
- Commit: `Run the generator from the web layer and read totals`.
- Files: changed `src/web/wheel.py`, `tests/test_web_wheel.py`.
- Tests: `uv run python -m unittest discover -s tests -v` → 39 tests, OK.
- Decisions: `make_wheel` writes into `<gpx_dir>/out` and reads the bytes back, so callers never handle file paths; `load_generator` is cached and calls `matplotlib.use("Agg")` once; totals reuse the generator's own `summarize` so the elapsed string matches the wheel; a missing output file means no tracks and raises `NoTracksError`.
- Deviations: the test file adds the `tests/` directory to `sys.path` so `from test_transit import point, write_gpx, white_tiles` also works when running `tests.test_web_wheel` alone (the plan only shows the `discover -s tests` command).
- Open: none.

## Task 5: Strava sign-in and tokens
- Status: done
- Commit: `Add Strava sign-in with tokens kept in memory`.
- Files: created `src/web/strava.py`, `tests/test_web_strava.py`.
- Tests: `uv run python -m unittest discover -s tests -v` → 44 tests OK.
- Decisions: the `state` is cleared before the token exchange and on a mismatch, so a stale callback cannot be replayed; a failed refresh clears the tokens, forcing a fresh connect; every POST uses `timeout=15`.
- Deviations: none.
- Open: a real Strava app and login are still needed to exercise the redirect end to end.

## Task 6: Strava ride list and request quota
- Status: done
- Commit: `Add Strava ride list, filters and request quota check`.
- Files: changed `src/web/strava.py`, `tests/test_web_strava.py`.
- Tests: `uv run python -m unittest discover -s tests -v` → 54 tests OK.
- Decisions: `start_date_local` arrives with a `Z` but is local wall time, so its tzinfo is stripped before the offset is computed; the `time` name from `datetime` was dropped (it clashed with the `time` module) in favour of `datetime.min.time()`; the quota is taken from the last page's headers; a 401 disconnects, a 429 raises `RateLimitError` for the next quarter hour.
- Deviations: none.
- Open: none.

## Task 7: Strava fetch job and streams to GPX
- Status: done
- Commit: `Fetch Strava streams with progress and write them as GPX`.
- Files: changed `src/web/strava.py`, `tests/test_web_strava.py`.
- Tests: `uv run python -m unittest discover -s tests -v` → 59 tests OK.
- Decisions: `fetch_rides` refuses more than 85 usable rides before any stream call, then checks quota for the exact usable count; the ride's own UTC offset is written into the GPX timestamps, so the generator dates an after-midnight ride by its local day.
- Deviations: none.
- Open: a live Strava fetch is still needed to confirm the stream keys and offsets against the real API.

## Task 8: One background job at a time
- Status: done
- Commit: `Add a one-at-a-time background job runner`.
- Files: created `src/web/jobs.py`, `tests/test_web_jobs.py`.
- Tests: `uv run python -m unittest discover -s tests -v` → 62 tests OK.
- Decisions: `finished` is set last inside a `finally`, so a reader never sees a finished job without its result or error; `take_finished` clears the runner and the thread reference under the same lock, which is what frees it for the next job.
- Deviations: none.
- Open: none.

## Task 9: App shell, page layout and static files
- Status: done
- Commit: `Add web app shell, layout and static files`.
- Files: created `src/web/main.py`, `src/web/templates/` (base, index, `_icons`, `_header`, `_side`, `_source_gpx`, `_source_strava`, `_options`, `_empty`), `src/web/static/` (tokens.css, app.css, main.js, htmx.min.js), `tests/test_web_app.py`.
- Tests: `uv run python -m unittest discover -s tests -v` → 68 tests OK.
- Decisions: `tokens.css` is a byte-for-byte copy of the design profile, and the test compares the bytes; `describe_options` is registered as a Jinja global so the options card can show it while busy; the show/hide of "Labels" and "Map scale" is pure CSS `:has()`; the Strava connect button is a placeholder anchor to `/strava/connect` (the route arrives in Task 11).
- Deviations: Jinja has no `%g` filter, so the options card uses `"%g"|format(...)` where the plan's wording implied `:g` formatting.
- Open: the page has not been compared by eye with `design/route-tools/sketches/1-gpx-ready.html` (no browser binary on this machine); see Not verified.

## Task 10: GPX upload, generation, progress and result
- Status: done
- Commit: `Add GPX upload, wheel generation, progress and result views`.
- Files: changed `src/web/main.py`, `src/web/templates/_source_gpx.html`, `_options.html`, `_side.html`, `index.html`, `src/web/static/main.js`; created `src/web/templates/_status.html`, `_result.html`, `_banner.html`, `_toast.html`; added `GpxFlowTests` to `tests/test_web_app.py`.
- Tests: `uv run python -m unittest discover -s tests -v` → 76 tests OK.
- Decisions: the result view's "Rides" summary lives in `_side.html`'s `#source-panel` (the sketches put it in the side card), so "Change files" can swap it back for the drop zone; `file_size` is fed `data|length` because the template holds bytes, not sizes; the upload error and the "Add at least one GPX file." error both render from one merged value so either path shows it.
- Deviations: the CSS the plan lists for Task 10 (`app.css`) was already added with the Task 9 copy (sliding bar, checkerboard frame, toast countdown, `#toasts` container); no further `app.css` change was needed. `test_web_app.py` now inserts the `tests/` folder on `sys.path` to reuse `point`/`white_tiles` from `tests/test_transit.py`, as `tests/test_web_wheel.py` does.
- Open: none.

## Task 11: Strava connect, fetch and choose rides
- Status: done
- Commit: `Add Strava connect, ride fetch with progress and ride selection`.
- Files: changed `src/web/main.py`, `src/web/templates/_header.html`, `_source_strava.html`, `_banner.html`, `_side.html`, `_options.html`, `src/web/static/main.js`, `tests/test_web_app.py`; created `src/web/templates/_rides.html` and `src/web/static/strava/` (`connect-with-strava-orange@2x.png`, `powered-by-strava-orange.svg`, the official artwork from Strava's brand downloads).
- Tests: `uv run python -m unittest tests.test_web_app -v` → 26 tests OK; `uv run python -m unittest discover -s tests -v` → 88 tests OK.
- Decisions: every `/strava/...` route answers 404 while `state.auth is None`, so an unconfigured app looks like it has no Strava at all; the callback's `state` query parameter and the fetch form's `from` field are bound with `Query(alias="state")` and `Form(alias="from")` because `state` is a module global and `from` is a Python keyword; the fetch form and the ride list are separate elements, and each ride checkbox carries `form="wheel-form"` so one form post carries both the rides and the options (htmx's `new FormData(form)` and `form.elements` both follow the `form` attribute); a failed fetch is retried through `hx-post="/strava/fetch" hx-include="#fetch-form"` so the dates are not retyped; `day_swatches` (a Jinja global) assigns the seven wheel colours to ticked rides by first sight of their date, and `main.js` repeats the same rule in the browser.
- Deviations: the plan's file list names `_result.html` and `_status.html` for this task, but neither needed a change — the "Rides" card the plan describes lives in `_side.html` (as in the sketches), and `_status.html` from Task 10 already renders the fetch bar and labels; the plan's button text `Make wheel from {n} rides` is rendered plural-aware (`1 ride`, `2 rides`) to avoid "1 rides"; the Task 9 test `test_strava_tab_with_credentials_shows_fetch_form` asserted the fetch form on an unconnected app, which this task's behaviour replaces, so it now connects first, and a new `test_strava_tab_without_connection_offers_connect` covers the connect button; `_rides.html` uses `(ride.distance_m / 1000)|km` because the `km` filter formats a value that is already in kilometres.
- Open: none.

## Task 12: Container
- Status: done
- Commit: `Add Dockerfile, container script, health check and log config`.
- Files: created `DOCKERFILE`, `create-container-route-tools.sh` (executable), `src/web/healthcheck.py`, `src/web/uvicorn_log_config.ini`, `tests/test_web_container.py`.
- Tests: `uv run python -m unittest tests.test_web_container -v` → 4 tests OK; `uv run python -m unittest discover -s tests -v` → 92 tests OK.
- Decisions: the log config has one `consoleHandler` on `root` at `INFO` and no file handler, so container logs go to `docker logs`; `healthcheck.py` uses only `urllib.request` from the standard library, so the `HEALTHCHECK` runs even if the virtual environment is broken; the health check's 4 s timeout is under the `HEALTHCHECK --timeout=5s`; `DOCKERFILE` installs `tzdata` because the slim image leaves it out and `TZ` would otherwise be ignored.
- Deviations: none from the plan's file contents. Docker is not installed here, so the plan's Step 4 checks that need a container were run without Docker where possible: `uv run uvicorn web.main:app --log-config web/uvicorn_log_config.ini` started with the log config and logged to the console in the configured format, `HEALTH_URL=http://127.0.0.1:8123/health python web/healthcheck.py` printed `{"status": "ok"}` and exited 0, `curl /health` returned `{"status":"ok"}` and `/` served `<title>Activity wheel</title>`, and `uv run python generate-wheel.py --help` still prints its usage. The image build, the container run, `docker exec route-tools date` and the CLI inside the container remain unchecked (see Not verified); no `.env` was created or left behind.
- Open: the image build and container run still need a machine with Docker.

## Task 13: README
- Status: done
- Commit: `Document the web app, Strava setup and Docker in the README`.
- Files: changed `README.md`, `tests/test_web_container.py` (one test added).
- Tests: `uv run python -m unittest tests.test_web_container -v` → 5 tests OK; `uv run python -m unittest discover -s tests -v` → 93 tests OK.
- Decisions: the three new sections (`## Web app`, `## Strava API app`, `## Docker`) sit after `### Publish on GitHub Pages` and before `## How to use with Strava Data`, so the command-line instructions stay together and the web app follows them; the local run command is written without `--reload` (that flag is only for development); the README keeps its existing `~~~` fences and `powershell` examples, and the new examples use `~~~bash` like the existing pip block.
- Deviations: none.
- Open: none.
