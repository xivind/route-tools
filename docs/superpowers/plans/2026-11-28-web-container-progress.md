# Activity Wheel Web App — progress log

Handover log for the plan `2026-11-28-web-container.md`. Updated after every task. Sections at the top are running: **Blocked** (open questions) and **Not verified** (checks that could not be run here).

## Blocked

- None.

## Not verified

- Docker is not installed on this machine, so the image build, `HEALTHCHECK` and container run (Task 12) cannot be checked here.
- A real Strava login, a live ride fetch and live rate-limit behaviour cannot be checked here; all Strava tests mock `requests`.
- No browser binary was found on this machine, so the page cannot be compared by eye with the sketches (`design/route-tools/sketches/`) here.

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
