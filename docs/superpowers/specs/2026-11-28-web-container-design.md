# Activity wheel web app in a container — design

Date: 2026-11-28
Status: draft, awaiting approval

## Intent

Today the activity wheel is made by running `src/generate-wheel.py` on a folder of
GPX files exported by hand from Strava. The owner wants a web page that does the
same job, runs as a single Docker container on a protected home network, and can
also fetch rides straight from Strava by date range. It should be simple, and
visually polished: a calm, tool-like page.

The repository is public, so it must stay generic: nothing specific to the owner
(paths, hostnames, secrets service, tokens) is committed.

## Goals

- A web page that offers everything the command line offers today: GPX input,
  PNG or interactive HTML output, background, transparent theme, map scale, and
  the three train/ferry options (gap minutes, minimum km, between files).
- Strava as a second source, in two steps: choose a from date, a to date and
  whether to include commutes, fetch, then tick off the rides to use and make
  the wheel. Only rides are fetched, of every cycling type.
- A built-in Strava connect flow, so the user never fetches tokens by hand.
- Progress shown for long steps, and clear feedback on success and failure.
- Publishing the interactive pages on GitHub Pages keeps working as today, both
  from the CLI and from pages downloaded in the web app.
- Runs as one container, built and started with one shell script.
- The command line keeps working exactly as today, inside or outside a container.
- A design profile, "Route Tools", made before any UI
  code, and sketches of the page discussed with the owner.
- A `CLAUDE.md` with project conventions and the four Karpathy-inspired rules.

## Non-goals

- No user accounts, no login to the app itself (single user, trusted network).
- Nothing written to disk beyond the temporary folder of a single generation: no
  database, no stored uploads, no token file, no log files. Tokens, fetched
  rides and the latest result live in memory only.
- No docker-compose.
- No rewrite of the wheel's drawing or the two generated HTML pages.
- No changes to `src/generate-wheel.py` or `src/templates/`.
- No zip upload or FIT files (same as the CLI: `.gpx` only).

## Anti-goals (failure even if it works)

- Anything personal to the owner ends up in the repo.
- The CLI or the existing tests change behaviour.
- The page feels like a raw form dump rather than a calm, tool-like page.
- Tokens or uploaded rides survive a container restart.
- Route Tools breaks other apps that share the same Strava API application.

## Constraints

- Single user; one background job (fetch or generation) at a time.
- Outbound internet: the container needs OpenStreetMap tiles (PNG) and the
  Strava API; the browser needs unpkg (Leaflet) and OpenStreetMap tiles when
  showing the interactive pages.
- Strava allows one API application per account. Route Tools shares client ID
  and secret with the owner's other apps, and therefore shares their tokens and
  their rate limit. Default read limit: 100 requests per 15 minutes, 1,000 per
  day; windows reset at :00, :15, :30, :45 and at midnight UTC.
- A Strava app has one Authorization Callback Domain (plus `localhost` and
  `127.0.0.1`, always allowed), set at strava.com/settings/api. The OAuth
  redirect only works if the host the user opens Route Tools on matches it (for
  example `myserver` for `http://myserver:8006/`). It only matters for new
  authorizations; other apps refreshing their existing tokens are unaffected.
- The generator only reads files matching `*.gpx` (case-sensitive on Linux),
  uses the file name as fallback track name and date, and dates a ride by the
  start time as written in the GPX file.
- Tests use `unittest` and load the script via `importlib` (see
  `tests/test_interactive_wheel.py`). Run with `python -m unittest`.
- Docker is not installed on the development machine; the image is built and
  run on the owner's host.

## Approaches considered

1. **Thin web layer around the existing script (chosen).** The web app loads
   `generate-wheel.py` with `importlib`, as the tests do. Uploaded GPX files, and
   Strava activities converted to GPX, go into a temporary folder; the app calls
   `create_activity_wheel` or `create_interactive_wheel` with an output path in
   that folder, reads the results into memory and deletes the folder. The
   generator is not touched, so the CLI and tests are safe. Cost: a detour via
   files, unnoticeable in practice.
2. **Move the logic into an importable module, script becomes a wrapper.**
   Cleaner imports and Strava data could skip GPX, but rewrites 800 working,
   tested lines. Rejected: against "surgical changes".
3. **Rebuild the wheel natively in the web page.** Best visual fit, but the
   drawing logic would exist twice. Rejected.

## Decisions made by the owner

- Web page with htmx for a smooth, mostly server-rendered experience.
- One container, no compose. `DOCKERFILE` and `create-container-route-tools.sh`
  with uv, `uvicorn_log_config.ini` and a `HEALTHCHECK`.
- Logging to the console only; read with `docker logs`. No file handler, no mount.
- Nothing persisted. The latest result lives in memory until the next generation
  or a restart.
- `.env` holds `STRAVA_CLIENT_ID` and `STRAVA_CLIENT_SECRET`, the same as
  the owner's other Strava apps, and optionally the container's time zone `TZ`
  (changed by the owner after review, so the script needs no local edits). After each restart the user presses "Connect to
  Strava" once; access and refresh token live in memory for the container's life
  and are refreshed when expired.
- Strava in two steps (fetch, then choose rides); rides of every cycling type
  only; "Include commutes" checkbox, off by default.
- At most 85 rides per Strava fetch (tours can have up to 80 stages; 90 would not fit in the free quarter-hour quota once the ride list has used a request).
- Progress bars or equivalent for long steps, and clear feedback throughout.
- GitHub Pages publishing must keep working; README gets a Docker section and is
  adjusted where our changes affect it. The demo link to thomiz.github.io stays.
- Design profile "Route Tools"; the green/amber/red rule
  applies to the UI only, not to the wheel's day colours or gradient scale.
- `CLAUDE.md` gets the four Karpathy-inspired rules in our own words, linking to
  https://github.com/multica-ai/andrej-karpathy-skills/blob/main/CLAUDE.md.

## Design

### Order of work

1. **Design profile.** Create the "Route Tools" design system (Design System
   artifact type): Inter, the single blue accent, radii,
   spacing, Lucide icons, notification rules, "Quiet" direction, light UI. Add,
   as wheel tokens: the seven day colours (`DAY_COLORS` are matplotlib names; as
   hex: red `#ff0000`, orange `#ffa500`, yellow `#ffff00`, green `#008000`, blue
   `#0000ff`, indigo `#4b0082`, violet `#ee82ee`), the seven `GRADIENT_BANDS`, and
   the wheel theme colours from `theme_colors()` (dark `#121417`, white, and the
   light and dark label sets used on a transparent background).
   Claude makes it as an artifact; the owner reviews and comments there.
2. **Sketches.** Page sketches (Design artifact type) using that profile, made by
   Claude and discussed with the owner: Strava connection state, source choice,
   options, ride list, progress, result view, toast and banner.
3. **Profile into the repo.** Once approved, the profile's `README.md` and
   `tokens.json` are exported to `design/route-tools/`, so others can use and
   change it. The app's CSS custom properties are written from these tokens.
4. **Implementation plan**, written after the sketches are approved, so UI tasks
   can point to them.
5. **Code**, following the plan.

### Repository layout (new files)

```
CLAUDE.md
design/route-tools/README.md   design profile, exported from the artifact
design/route-tools/tokens.json
DOCKERFILE
create-container-route-tools.sh
pyproject.toml, uv.lock
.env.example
src/web/main.py                FastAPI routes, job state, in-memory result
src/web/strava.py              OAuth, token refresh, activity list, rate limit, streams → GPX
src/web/wheel.py               loads generate-wheel.py, runs it in a temp folder
src/web/healthcheck.py         calls /health
src/web/uvicorn_log_config.ini console handler only
src/web/templates/             Jinja2 page and htmx fragments
src/web/static/                CSS from the design profile, vendored htmx, icons
tests/test_web_*.py            unittest
```

`.gitignore` gains `.env` and `__pycache__/` for the new folders.

### Page and request flow

- `GET /` renders the page: Strava connection state, source (GPX upload or
  Strava), output type (PNG or interactive) and options. Options not valid for
  the chosen output are hidden, mirroring the CLI: map scale only for PNG;
  transparent theme only with a transparent background. Buttons are disabled
  while a job runs.
- `POST /strava/fetch` starts the fetch job (see Strava) and returns a status
  fragment. When the job is done the fragment is replaced by the ride list:
  date, name, distance, type and a commute marker, all usable rides ticked.
- `POST /generate` validates input (below), writes the GPX files to a
  `tempfile.TemporaryDirectory`, starts the generation job and returns a status
  fragment. The job calls the generator, reads the output files into memory as
  the latest result, and the temporary folder is deleted.
- Jobs run in a background thread, one at a time. The status fragment polls
  `GET /status` with htmx (`hx-trigger="every 1s"`) until the job finishes, then
  swaps in the result, the ride list or an error banner.
  - Fetch: a determinate bar, "Fetching ride 23 of 87".
  - Generation: stage text ("Preparing rides", "Making wheel"; for PNG "Making
    wheel and downloading map tiles") with an indeterminate bar, since the
    generator is not changed to report progress.
- `GET /result/activity_wheel.png`, `/result/activity_wheel.html` and
  `/result/activity_wheel_day.html` serve the latest result; the two HTML pages
  keep their relative link to each other. `?download=1` adds
  `Content-Disposition: attachment` with the same file name.
- The result shows the PNG as an image, or the interactive wheel in an iframe,
  with download buttons (one for PNG; two for the interactive pages).
- Totals above the result: distance, elevation gain, number of rides, elapsed
  time, and train or ferry distance when there is any. The generation job gets
  them from the generator's own `parse_gpx_folder` and `summarize` on the same
  temporary folder (read-only use; the generator is not changed), so they match
  the wheel's summary sector.

### GPX upload

- Several `.gpx` files in one upload. Each is saved in the temporary folder
  under its own base name (directory parts stripped, unsafe characters
  replaced, extension forced to lowercase `.gpx`, a number added on a clash),
  so the generator's file-name fallbacks for name and date keep working.
- Files that are not `.gpx` are refused with an inline message.

### Strava

- Registering the API app and its Authorization Callback Domain is described in
  the README; the owner's existing app and its client ID and secret are reused.
- `GET /strava/connect` redirects to Strava's authorize URL with scope
  `activity:read_all`, a random `state` kept in memory, and a redirect URI built
  from the request base URL (`/strava/callback`), so no setting is needed in
  `.env`: the user only sets the callback domain in Strava's settings. The callback checks `state`,
  exchanges the code with `requests` and keeps access token, refresh token and
  expiry in memory. A refused or failed authorization shows an error banner.
- Before each Strava call, an expired access token is refreshed; a new refresh
  token, if returned, replaces the old one in memory. A failed refresh, or a
  `401`, clears the tokens and shows "Connect to Strava" again.
- Fetch job:
  1. `GET /athlete/activities?after=…&before=…&per_page=200`, paged; `after` is
     the start of the from date and `before` the end of the to date, in the
     container's time zone (`TZ`).
  2. Keep activities whose `sport_type` is a cycling type (`Ride`, `GravelRide`,
     `MountainBikeRide`, `EBikeRide`, `EMountainBikeRide`, `VirtualRide`,
     `Velomobile`, `Handcycle`). With "Include commutes" off, drop those with
     `commute: true`.
  3. Rides with no GPS track (empty `map.summary_polyline`, typical for virtual
     rides) are listed as unusable and cost no further request.
  4. More than 85 usable rides: stop and ask the user to narrow the dates.
  5. Read `X-ReadRateLimit-Usage` and `X-ReadRateLimit-Limit` from the last list
     response. If the 15-minute or daily window lacks room for all streams plus a
     reserve of 10 requests for the other apps, stop with a banner naming when to
     try again (next quarter hour, or midnight UTC for the daily limit). A `429`
     at any point gives the same banner.
  6. For each usable ride, `GET /activities/{id}/streams?keys=latlng,altitude,time&key_by_type=true`,
     updating the progress count. Streams are kept in memory with the list.
- On generation, each ticked ride is written as a GPX file with gpxpy: track name
  = activity name; one segment; point time = `start_date` + time offset, written
  with the ride's local UTC offset (`start_date_local` − `start_date`), so the
  wheel dates rides by local date (checked: gpxpy keeps the offset and the
  generator's date then matches the local date). Pauses stay as time gaps, so
  train/ferry detection works as for exported GPX. Missing altitude is left out.
- Fetched rides stay in memory until the next fetch or a restart; changing dates
  means a new fetch.

### Validation and feedback

- Inline messages before anything runs (per the design profile): no files or wrong file
  type; from date after to date; no rides ticked; map scale outside 100–400;
  train/ferry gap not above 0; minimum km below 0.
- Success toast: "Fetched 87 rides", "Wheel ready".
- Error banner, saying what went wrong, what it means and how to try again:
  Strava not connected, authorization refused, token refresh failed, rate limit,
  more than 85 rides, no valid GPX tracks (the generator writes no file), a GPX
  file that cannot be read, map tiles unavailable, any other generator error.
  Unexpected errors are logged with traceback.

### Container

- `DOCKERFILE`: `python:3.12-slim`, uv, `uv sync --locked --no-dev`,
  `src/` copied to `/app/src`, `WORKDIR /app/src`,
  `uvicorn web.main:app --host 0.0.0.0 --port 8000 --log-config web/uvicorn_log_config.ini`,
  `HEALTHCHECK` every 600 s running `web/healthcheck.py` against `/health`.
- `create-container-route-tools.sh`: stop and remove the old container and image, rebuild, then
  `docker run -d --name=route-tools --env-file .env --restart unless-stopped -p <host port>:8000`.
  Host port (default 8006, chosen by the owner) is a variable at the top; the
  time zone comes from `TZ` in `.env`; no personal paths, no mounts.
- `.env.example` lists the two Strava variables with empty values and a
  commented-out `TZ` example.

### Dependencies

`pyproject.toml` with the generator's libraries (gpxpy, matplotlib, numpy,
requests, pillow) plus fastapi, uvicorn, jinja2, python-multipart; `uv.lock`
committed. No dev dependencies (`unittest` is in the standard library). The
README's pip line for the CLI stays valid.

### Docs

- README: new sections "Web app" (what it does, running it locally with
  `uv sync` and `uvicorn`), "Strava API app" (reusing or creating the app,
  callback domain, `.env`) and "Docker" (building and running with
  `create-container-route-tools.sh`, `docker logs`). Existing sections stay true:
  CLI commands and options unchanged; "Publish on GitHub Pages" adds that pages
  downloaded from the web app go into `docs/` under their original names; "How
  to use with Strava Data" points to the web app as the alternative to exporting
  GPX by hand.
- GitHub Pages: `docs/` and the two generated pages stay where they are. This
  spec under `docs/superpowers/specs/` is published too, as plain Markdown, and
  does not affect the wheel pages.
- `CLAUDE.md` (English): overview, layout, commands (CLI, `uvicorn`, tests,
  container script), conventions (generator untouched unless asked, tests in
  `tests/` with unittest, nothing personal in the repo, nothing persisted),
  short communication rules, and the four rules in our own
  words with the source link.

## Success criteria

- `git diff` shows no change to `src/generate-wheel.py` or `src/templates/`.
- `python -m unittest` passes: all existing tests, plus new tests (Strava mocked)
  for validation, upload file naming, totals, the Strava filters, the 85-ride cap, the
  rate-limit decision, token refresh, and streams → GPX (including local date).
- The CLI command from the README still produces the PNG and the HTML pages.
- On the owner's host: the container builds and starts, `/health` answers and
  `docker inspect` reports healthy; GPX upload gives PNG and interactive results;
  Strava connect, fetch with progress, untick, generate and download work; the
  downloaded HTML pages work when put in `docs/`; other apps sharing the Strava API
  application still sync afterwards.

## Calls made by Claude (check these)

- UI language is English, like the repo.
- Plain CSS from the design profile tokens, no Bootstrap.
- htmx vendored as a pinned file in `static/`.
- OAuth with plain `requests`, not `requests-oauthlib`.
- Strava scope `activity:read_all`, so private rides are included.
- One source per wheel: either GPX upload or Strava, not both mixed.
- Output type chosen like the CLI (PNG or interactive), not both at once.
- Strava rides dated by local date, while GPX exported from Strava (UTC) keeps
  the CLI's current behaviour.
- Streams for all usable listed rides are fetched in step one, so step two needs
  no Strava calls.
- Progress by htmx polling of a background job rather than server-sent events.
- Host port 8006 by default (changed from 8001 by the owner).
- Spec written in English, in `docs/superpowers/specs/`.

## Left to the builder

- Exact markup and CSS, within the approved profile and sketches.
- Names of internal functions and fragments.
- Structure of job state and the in-memory result.
- Test design within the success criteria.
