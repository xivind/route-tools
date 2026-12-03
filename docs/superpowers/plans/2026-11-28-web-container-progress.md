# Activity Wheel Web App — progress log

Handover log for the plan `2026-11-28-web-container.md`. Updated after every task. Sections at the top are running: **Blocked** (open questions) and **Not verified** (checks that could not be run here).

## Current status (2026-12-03)

- All 14 plan tasks are done, Claude's review findings are fixed ("Review fixes"), and the owner's follow-ups are in: `TZ` in `.env`, a favicon, host port 8006. Owner follow-ups 2 are done: hover states, `run-web-app.sh` and the README's three ways to run, reviewed by Claude. Owner follow-ups 3 are done: Stop fetching, early stop above 85 rides, Clear rides. 132 tests, all OK. Branch `web-container` is pushed; not merged into `main`.
- Next: the owner checks the hover states and `./run-web-app.sh` on their own machine (see **Not verified**), and tests the container and a real Strava login. Then fix what those checks find, and merge `web-container` into `main` when the owner says so.
- When testing the CLI, pass an explicit `--output`: `--interactive` writes into the repo's `docs/` by default and overwrites the published example pages.

## Blocked

- None.

## Not verified

- Docker is not installed on this machine, so the image build, `HEALTHCHECK` and container run (Task 12) cannot be checked here; the same files were checked without Docker instead (uvicorn with the log config, `web/healthcheck.py` against the running server, `generate-wheel.py --help`).
- A real Strava login, a live ride fetch and live rate-limit behaviour cannot be checked here; all Strava tests mock `requests`.
- The GPX flow, the options, toasts, the Strava header and the 400 px layout were checked in Chrome during the review (see "Review fixes"). The ride list (day colours, the chosen count, `Choose all`/`Choose none`) was seen in Chrome with a fake Strava (Follow-ups 3); a real Strava fetch is still unchecked.
- That other apps sharing the same Strava API application keep syncing while this app runs (the reason it leaves 10 of the 100 quarter-hour requests free) cannot be checked here, because no real Strava application or login is available.
- Hover states: Claude checked them in Chrome (hand cursor, each hover, ride rows with a fake row, nothing moves). Not checked: that no tint stays after a tap on a real touch screen.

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

## Ready for review

All fourteen tasks are done. Commits on this branch that are not on `main` (`git log --oneline main..web-container`):

```
6603897 Document the web app, Strava setup and Docker in the README
8d3f8f1 Add Dockerfile, container script, health check and log config
3d81c87 Add Strava connect, ride fetch with progress and ride selection
53e4200 Add GPX upload, wheel generation, progress and result views
273cf60 Add web app shell, layout and static files
199e535 Add a one-at-a-time background job runner
7a3d8e4 Fetch Strava streams with progress and write them as GPX
a2e410a Add Strava ride list, filters and request quota check
a09ef51 Add Strava sign-in with tokens kept in memory
9254192 Run the generator from the web layer and read totals
979c711 Add wheel options and safe GPX file names
9f5c3fc Add UI formatting helpers
ef698e4 Add project dependencies and web package skeleton
2d2bee5 Cap Strava fetch at 85 rides so it fits the free quarter-hour quota
db114eb Fix plan and CLAUDE.md after review: htmx error swaps, FastAPI name clashes, views, tzdata
7103b5b Add CLAUDE.md and implementation plan for the web app
2496d35 Add Route Tools design profile and approved sketches
d23ca76 Spec: totals above the result
0e7b866 Add design spec for web app in a container
```

The last six (from `2d2bee5` down) are the spec, plan and design commits that were already on the branch before Task 1; the thirteen above them are one commit per task.

**Test count:** `uv run python -m unittest discover -s tests -v` → **93 tests, all OK**.

### Checks run for this task

- `uv run python -m unittest discover -s tests -v` → 93 tests, all OK.
- `git diff main --stat -- src/generate-wheel.py src/templates tests/test_interactive_wheel.py tests/test_transit.py tests/test_wheel_layout.py` → no output, so the generator, `src/templates/` and the three original test files are untouched.
- `git grep -nE 'STRAVA_CLIENT_SECRET=.+|client_secret": "[^"]{8,}'` → one hit, `docs/superpowers/plans/2026-11-28-web-container.md:1337`, which is this command written out in the plan itself; no real credential is in the repository (`.env.example` has empty values, and the test secrets are short stand-ins such as `"secret"`).
- `git grep -n "/home/" -- ':!docs/superpowers' ':!tests/test_web_container.py'` → no output.
- `uv run python src/generate-wheel.py --help` → the CLI usage is unchanged.
- By hand through FastAPI's `TestClient` (there is no browser on this machine): GPX upload → PNG (`image/png`, PNG magic bytes, download name); the same files → both interactive pages for the default, white and transparent backgrounds (both pages answer 200, the day page is linked and the background reaches the page); a non-GPX file refused with `Only .gpx files can be added: notes.txt`; and every invalid option (`output=gif`, `background=purple`, `transparent_theme=blue`, `map_scale=50`, `transit_gap_min=0`, `transit_min_km=-1`, `transit_gap_min=abc`) shows its message in the re-rendered side panel and leaves the job runner free.
- Not checked: the pages in a browser (no browser binary here), so the comparison with the sketches and the 400 px width layout are open (see **Not verified**).

### Not verified

- A real Strava login, a live ride fetch and live rate-limit behaviour. All Strava tests mock `requests`; a real API application and login are needed to walk the OAuth redirect end to end and to confirm the stream keys and the UTC offsets against the real API.
- That other apps sharing the same Strava API application keep syncing while this app runs (why it leaves 10 of the 100 quarter-hour requests free).
- The Docker image build, the `HEALTHCHECK` and the container run on the owner's host. Docker is not installed here; the files were checked without it instead (uvicorn with the log config, `web/healthcheck.py` against the running server, `generate-wheel.py --help`).
- The pages in a browser, including the ride-list JavaScript (day colours, the chosen count, `Choose all`/`Choose none`, the Make-wheel label) and the layout at about 400 px width.

### Blocked

- None. No question in the plan turned out to be contradictory or open enough to need an answer; every decision is recorded under the task it belongs to.

### Deviations from the plan

- **Every task commit also contains this log.** The plan's `git add` lines list only code files; the log is added with them so the handover note lands with the change it describes.
- **The log records commit subjects, not hashes.** The per-task format asks for the task's own commit hash, which cannot be inside the commit that writes the entry without rewriting history.
- **Task 2:** `ride_date`/`date_range` use fixed English weekday and month tables instead of `strftime`, so the output does not depend on the machine's locale.
- **Task 3:** `parse_options` collects every error at once instead of stopping at the first.
- **Task 7:** more than 85 usable rides are refused before any stream request, and the quota is then checked for the exact usable count. GPX timestamps are written in the ride's own UTC offset so a ride after midnight keeps its local date. A `utc_offset` of a whole day raises `ValueError` in `timezone()`; the committed tests stay inside the valid range, and the real API does not send such an offset.
- **Task 8:** `finished` is set last inside `finally`, and `take_finished` clears the thread together with the status, so a reader never sees a finished job without its result.
- **Task 9:** the map-scale value is rendered with `"%g"|format(...)` because Jinja has no `%g` filter (the plan's wording implied `:g` formatting). The Labels and Map scale fields are shown and hidden with CSS `:has()`, without JavaScript.
- **Task 10:** the file list shows `{{ data|length|file_size }}` because the template holds bytes, not a size; the upload error and the "Add at least one GPX file." error render from one merged value so either path shows it; the CSS the plan lists for this task was already added with the Task 9 stylesheet; `tests/test_web_app.py` puts the `tests/` folder on `sys.path` to reuse the helpers from `tests/test_transit.py`; the banner copy is shorter than the plan's table.
- **Task 11:** `_result.html` and `_status.html` needed no change (the "Rides" card lives in `_side.html` as in the sketches, and `_status.html` already renders the fetch bar); the button text is plural-aware (`1 ride` / `2 rides`); the Task 9 test that asserted the fetch form on an unconnected app now connects first, and a new test covers the connect button; the ride row shows `(ride.distance_m / 1000)|km` because the `km` filter formats a value already in kilometres.
- **Task 12 and Task 13:** no deviations from the plan's file contents.

### Open items for the reviewer

- Nothing is left undone in the plan. The four items under **Not verified** are the only checks that need a machine with Docker, a browser and a real Strava application.

## Review fixes
- Status: done. Claude reviewed the branch in Chrome and fixed every finding, with a failing test first for each one (116 tests, all OK).
- Commit: `Fix review findings: re-upload, options, results, toasts and Strava header`.
- Browser-only bugs: a second upload or "Change files" removed `#source-panel` (outerHTML swap of a fragment without it); segmented options kept the server's `.on` highlight; toasts inserted by htmx never closed (`querySelectorAll` skips the root).
- State: a job that finished while no page polled `/status` is now collected by `/`, `/generate` and `/strava/fetch`, so its result is never dropped; the result keeps the options it was made with; a lost Strava sign-in updates the header (`_conn.html`, out of band).
- Options: a rejected form keeps what was typed, opens "Train or ferry" when its fields have errors and uses the app's messages (`novalidate`); values use `%g`, so 2.5 min stays 2.5.
- Copy: banner texts are back to the plan's table; "Fetched 1 ride" is singular; the result line uses the full background words.
- Robustness: non-numeric `ride` values are ignored; Strava streams without `latlng` or of unequal length give a short track instead of an error; "Not connected" on fetch keeps the view under the banner; "Make wheel" is disabled on the Strava tab until rides are fetched.
- CSS: inline styles moved to `app.css` (only the progress-bar width stays inline, as it is data); day swatches use `data-day`; form fields have spacing like the sketches.
- Added the plan's missing test `test_options_errors_are_shown_inline` and the two missing assertions in `test_failed_map_download_keeps_view_and_offers_retry`; changed one assertion in `test_fetch_lists_rides_then_generates_from_chosen` from the inline colour to `data-day="1"`.
- Docker: `.dockerignore` keeps `.env`, `.venv` and `.git` out of the build; the README shows how to copy CLI input and output with `docker cp`.
- Checked: the same GPX folder gives a pixel-identical PNG from the CLI and the web app, and HTML pages that differ only in their file names.
- Open: Docker build and a real Strava login on the owner's host.

## Time zone in .env
- Status: done. Owner's decision after review: the container's time zone is set with `TZ` in `.env` instead of `TIMEZONE` in `create-container-route-tools.sh`, so the tracked script needs no local edits.
- Commit: `Take the container time zone from TZ in .env`.
- Changed: the script (no `-e TZ`), `.env.example` (commented `# TZ=Europe/Oslo`; an empty `TZ=` would force UTC when running locally with `uv run --env-file`), README "Docker", the spec's Container section; one test added in `tests/test_web_container.py`.
- Tests: `uv run python -m unittest discover -s tests -v` → 117 tests OK.

## Favicon and host port
- Status: done, at the owner's request after review. Commits: `Add a favicon: the chart-pie wheel icon on the accent colour` and `Map the container to host port 8006`.
- Favicon: `src/web/static/favicon.svg` (Lucide `chart-pie` in white on the accent), linked from `base.html`; checked in Chrome at 16 and 32 px.
- Port: `HOST_PORT=8006` in the create script (was 8001); README, spec and the container test follow. The container still listens on 8000. Tests: 118 OK.

## Owner follow-ups 2: hover, local run, run docs
- Status: done. Commits: `f4660ad Show a hand cursor and hover state on clickable elements`, `517aedf Add run-web-app.sh to run the web app without Docker`, `3725b8d README: the three ways to run, with uv and run-web-app.sh`.
- Hover: `cursor:pointer` on `.btn,.tab,.seg label,label.li,.check,.toast .x,.range`, `cursor:default` on disabled controls and unusable ride rows, and one `@media (hover: hover) and (pointer: fine)` block with the hover rules; the Strava artwork is untouched. One test in `tests/test_web_app.py`; the design profile records the rule.
- Run script: `run-web-app.sh` cds to `src/` and runs uvicorn with `../.env` and the log config, passing extra options through; the error banner no longer names `docker logs`. Test in `tests/test_web_container.py`; `CLAUDE.md` updated. Checked from `/tmp`: `/health` 200 and uvicorn started.
- README: new `## Ways to run`, a uv CLI example, `### On your computer` and `### Set up .env`; the container test is extended.
- Tests: `uv run python -m unittest discover -s tests -v` → 120 tests OK.
- Deviations: none from the plan's files. Task 1 Step 6 (browser check) was skipped — no browser here; recorded under **Not verified**.
- README Task 3 Step 3.6: no other sentences needed changing; the intro line "runs in Docker" is left as it is (still true, and `## Ways to run` follows immediately).
- Open: the owner checks the hover states and `./run-web-app.sh` by eye.
- Claude's review (2026-12-03): code matches the plan; 120 tests OK; hover states checked in Chrome. Of the five minor points, two fixed: the README intro now says the web app runs on your computer or in Docker, and `run-web-app.sh` says "Copy .env.example to .env first" when `.env` is missing (new test; checked from `/tmp` with and without `.env`). The other three are kept as they are. 121 tests OK.

## Owner follow-ups 3: stop a fetch, early stop, clear rides
- Status: done by Claude at the owner's request (owner chose: Clear rides resets the Strava part only; Claude builds it).
- Stop fetching: `JobRunner.cancel(kind)` sets `stopping`; the job's next `progress` call raises `JobCancelled`, so it stops between Strava requests. `list_rides` calls `before_page` before each page, so listing can stop too. Earlier rides are kept; toast "Fetch stopped". Making the wheel cannot be stopped (one generator call).
- Early stop: `list_rides` stops paging once more than 85 rides with GPS are found, saving quota on a too-long period; the message is now "More than 85 rides found. …".
- Clear rides: `POST /strava/clear` forgets fetched rides, choice, dates, wheel and banner; keeps sign-in, options and GPX files. Shown under Fetch again (or Change rides) only after a fetch; disabled while a job runs.
- Both new buttons use a `danger` outline (`.btn.danger`); icons `circle-stop` and `trash-2` (Lucide) added to `_icons.html` and the design profile.
- Tests: 131 OK (10 new; the paging test now uses rides without GPS so it still pages). Checked in Chrome with a fake slow Strava: stop during first fetch and during a re-fetch (30 earlier rides kept), Clear rides, disabled Clear during a fetch, hover on the new buttons and real ride rows.
- Then, at the owner's request: while any job runs the options card says "Available again when this is done." (it named the wheel during a fetch). 132 tests OK.
