# Activity Wheel Web App Implementation Plan

> **For the agent carrying out this plan (any LLM):** Work through the tasks in order, one at a time, ticking the `- [ ]` boxes as you go. You do not need any special skills or plugins; everything you need is in this repository. Before starting, read the "How to work" section below completely. Claude (Anthropic) reviews the finished work at the end, so document everything in the progress log as you go.

**Goal:** A single-user web app, run as one Docker container, that does everything `src/generate-wheel.py` does today from GPX uploads, and can also fetch rides from Strava by date range.

**Architecture:** A thin FastAPI + Jinja2 + htmx layer in `src/web/` loads the unchanged generator with `importlib` (as the tests already do), writes uploaded or Strava-converted GPX files to a temporary folder, calls `create_activity_wheel` or `create_interactive_wheel`, and keeps only the latest result in memory. Long steps (Strava fetch, generation) run as one background job at a time; the page polls a status fragment.

**Tech stack:** Python 3.11+ (3.12 in the container), FastAPI, Uvicorn, Jinja2, python-multipart, requests, gpxpy, htmx 2.0.4 (vendored), uv, Docker. Tests: `unittest`, FastAPI `TestClient` (needs `httpx`, dev only).

**Spec:** `docs/superpowers/specs/2026-11-28-web-container-design.md`. Read it before Task 1. Where this plan and the spec disagree, the plan wins (it is newer); note the disagreement in the progress log.

**Design:** `design/route-tools/README.md` (rules, colours, copy), `design/route-tools/tokens.css`, and the approved sketches in `design/route-tools/sketches/` (open the `.html` files in a browser; `sketches/README.md` lists them). The UI must look like the sketches.

---

## How to work

### Before you start

1. Read, in this order: `CLAUDE.md`, the spec, this whole plan, `design/route-tools/README.md`, `design/route-tools/sketches/README.md`, then open each sketch.
2. Read `src/generate-wheel.py` (about 800 lines) and `tests/test_transit.py` to see how the generator is loaded and how tests mock map tiles (`patch.object(wheel.requests, "get", ...)`).
3. Check out the branch: `git checkout web-container`. All work happens on this branch. Never push, never merge, never rewrite history.
4. Run the existing tests once (after Task 1 step 3 they run through uv) and note the result in the progress log.

### Rules

- Follow `CLAUDE.md`. Above all: do not change `src/generate-wheel.py`, `src/templates/` or the three existing test files.
- One task at a time, in order. Each task ends with its tests passing and one commit (the commit command is in the task). Commit messages end with a blank line and `Co-Authored-By:` naming your own model, if your tool adds one; otherwise leave it out.
- Test first: write the test, run it and see it fail, then write the code, then run it and see it pass.
- Run the whole suite (`uv run python -m unittest discover -s tests -v`) before every commit. All tests must pass.
- When this plan gives exact text (UI copy, error messages, file contents), use it exactly. When it gives only a signature and tests, write the body yourself in the simplest way that passes.
- If the plan is wrong, contradicts itself or the code, or leaves open something that changes what the user sees: stop that task, write the question in the progress log under **Blocked**, and continue with the next task that does not depend on it. Small choices that change nothing visible: decide, and log them under **Decisions**.
- No network calls in tests. Mock `requests` for Strava and map tiles.
- Never write real Strava credentials anywhere. Tests use made-up values such as `client_id="123"`.

### Progress log (the handover)

Keep `docs/superpowers/plans/2026-11-28-web-container-progress.md` up to date. Task 1 creates it. After each task, append a section, at most 15 lines:

```markdown
## Task N: <name>
- Status: done | blocked | partly done
- Commit: <short hash>
- Files: <created and changed files>
- Tests: <command> → <N tests, OK | failures>
- Decisions: <choices you made that the plan left open, and why>
- Deviations: <anything done differently from the plan, and why>
- Open: <questions or known gaps>
```

Keep two running sections at the top of the file: **Blocked** (open questions for the owner or Claude) and **Not verified** (checks you could not run, such as Docker or a real Strava login).

### Final review

When Task 14 is done, stop. Claude reviews the whole branch against the spec, this plan and the progress log before anything is merged. Make the review easy: small commits, one per task, an honest log, and nothing left undocumented.

---

## Global constraints

- Generator untouched: `git diff main -- src/generate-wheel.py src/templates tests/test_interactive_wheel.py tests/test_transit.py tests/test_wheel_layout.py` must be empty at the end.
- Python `requires-python = ">=3.11"`; container image `python:3.12-slim`.
- Nothing persisted to disk except the temporary folder of one generation (`tempfile.TemporaryDirectory`), deleted when the generation ends.
- Secrets only from environment variables `STRAVA_CLIENT_ID` and `STRAVA_CLIENT_SECRET`. `.env` is git-ignored.
- Strava scope `activity:read_all`. Cycling `sport_type`s: `Ride`, `GravelRide`, `MountainBikeRide`, `EBikeRide`, `EMountainBikeRide`, `VirtualRide`, `Velomobile`, `Handcycle`.
- At most 85 usable rides per Strava fetch (the ride list itself uses at least one request, so 90 would never fit in the 90 free requests of a quarter hour). Keep 10 Strava read requests free for other apps that share the Strava API application.
- One background job (fetch or generation) at a time.
- Container listens on port 8000; the create script maps host port 8001 by default.
- UI copy in English, sentence case, as in the sketches and `design/route-tools/README.md`. Dates: `Sun 15 Jun 2026`. Distances `52.3 km`, elevation `1,140 m`.
- No mention of the owner's other projects anywhere in code, docs or commits.

## Review focus

Inputs the spec implies that are most likely to bite a real user. Each has a test in the task named.

1. A GPX file named `Tur.GPX`, `../evil.gpx`, or two files with the same name: all saved safely and all read by the generator (Task 3, `test_safe_gpx_name_*`).
2. A Strava ride starting at 00:30 local time: dated by its local date in the wheel, not the UTC date (Task 7, `test_gpx_uses_local_date_after_midnight`).
3. A Strava date range with exactly 200 activities on the first page: the next page is fetched (Task 6, `test_list_rides_fetches_next_page_when_page_is_full`).
4. An uploaded file that is not valid GPX: an error banner, the app keeps working, and the next generation can start (Task 10, `test_broken_gpx_shows_banner_and_frees_job`).
5. Pressing "Make wheel" while a fetch or generation runs: refused without starting a second job (Task 8, `test_second_job_is_refused`; Task 10, `test_generate_while_busy_is_refused`).

---

## File structure

```
CLAUDE.md                                  exists; read it
pyproject.toml, uv.lock                    Task 1
.env.example, .gitignore                   Task 1
docs/superpowers/plans/2026-11-28-web-container-progress.md   Task 1, updated every task
src/web/__init__.py                        Task 1 (empty)
src/web/formatting.py                      Task 2: numbers and dates for the UI
src/web/wheel.py                           Tasks 3-4: options, file names, running the generator, totals
src/web/strava.py                          Tasks 5-7: OAuth, ride list, quota, streams to GPX
src/web/jobs.py                            Task 8: one background job at a time
src/web/main.py                            Tasks 9-11: FastAPI app, routes, in-memory state
src/web/templates/                         Tasks 9-11: Jinja2 page and fragments
src/web/static/tokens.css, app.css, main.js, htmx.min.js, strava/   Task 9 (and 10-11)
src/web/healthcheck.py, src/web/uvicorn_log_config.ini            Task 12
DOCKERFILE, create-container-route-tools.sh                        Task 12
README.md                                  Task 13
tests/test_web_*.py                        one file per module
```

Every new test file starts with these lines so `import web...` works:

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
```

---

### Task 1: Project setup

**Files:**
- Create: `pyproject.toml`, `uv.lock` (generated), `.env.example`, `src/web/__init__.py` (empty), `docs/superpowers/plans/2026-11-28-web-container-progress.md`
- Modify: `.gitignore`

**Interfaces:**
- Produces: `uv sync` and `uv run python -m unittest discover -s tests -v` work from the repo root.

- [ ] **Step 1: Create `pyproject.toml`**

```toml
[project]
name = "route-tools"
version = "0.1.0"
description = "Activity wheel from GPX files and Strava rides"
requires-python = ">=3.11"
dependencies = []

[dependency-groups]
dev = []
```

- [ ] **Step 2: Add dependencies with uv** (this fills `pyproject.toml` and creates `uv.lock`)

Run: `uv add gpxpy matplotlib numpy requests pillow fastapi uvicorn jinja2 python-multipart` then `uv add --dev httpx`
Expected: both commands succeed; `uv.lock` exists.

- [ ] **Step 3: Run the existing tests through uv**

Run: `uv run python -m unittest discover -s tests -v`
Expected: all existing tests pass (note the count in the log).

- [ ] **Step 4: `.gitignore` and `.env.example`**

Append to `.gitignore` (keep the existing lines):

```
.env
.venv/
__pycache__/
```

`.env.example`:

```
# Strava API application: https://www.strava.com/settings/api
STRAVA_CLIENT_ID=
STRAVA_CLIENT_SECRET=
```

- [ ] **Step 5: Create the progress log** with a title, the empty **Blocked** and **Not verified** sections, and the Task 1 entry (including the test count from step 3).

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml uv.lock .gitignore .env.example src/web/__init__.py docs/superpowers/plans/2026-11-28-web-container-progress.md
git commit -m "Add project dependencies and web package skeleton"
```

---

### Task 2: Formatting helpers

**Files:**
- Create: `src/web/formatting.py`
- Test: `tests/test_web_formatting.py`

**Interfaces:**
- Produces (all pure functions, English month and day names regardless of locale):
  - `km(value: float) -> str`
  - `metres(value: float) -> str`
  - `ride_date(day: datetime.date) -> str`
  - `date_range(first: datetime.date, last: datetime.date) -> str`
  - `file_size(size: int) -> str`

- [ ] **Step 1: Write the failing tests**

```python
class FormattingTests(unittest.TestCase):
    def test_km(self):
        self.assertEqual(formatting.km(52.34), "52.3 km")
        self.assertEqual(formatting.km(1284.0), "1,284.0 km")

    def test_metres(self):
        self.assertEqual(formatting.metres(1140.4), "1,140 m")

    def test_ride_date_has_weekday_and_year(self):
        self.assertEqual(formatting.ride_date(date(2026, 6, 30)), "Tue 30 Jun 2026")
        self.assertEqual(formatting.ride_date(date(2026, 7, 6)), "Mon 6 Jul 2026")

    def test_date_range(self):
        self.assertEqual(formatting.date_range(date(2026, 6, 30), date(2026, 7, 6)),
                         "Tue 30 Jun to Mon 6 Jul 2026")
        self.assertEqual(formatting.date_range(date(2025, 12, 30), date(2026, 1, 2)),
                         "Tue 30 Dec 2025 to Fri 2 Jan 2026")
        self.assertEqual(formatting.date_range(date(2026, 7, 6), date(2026, 7, 6)), "Mon 6 Jul 2026")

    def test_file_size(self):
        self.assertEqual(formatting.file_size(1_900_000), "1.9 MB")
        self.assertEqual(formatting.file_size(820_400), "820 KB")
        self.assertEqual(formatting.file_size(300), "1 KB")
```

- [ ] **Step 2: Run and see it fail**

Run: `uv run python -m unittest tests.test_web_formatting -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'web.formatting'`)

- [ ] **Step 3: Implement the five functions in `src/web/formatting.py`.** Use fixed English name tuples for weekdays and months instead of `strftime("%a")`, so the output does not depend on the locale. `file_size`: below 1,000,000 bytes show whole KB (at least 1), otherwise MB with one decimal; 1 KB = 1,000 bytes.

- [ ] **Step 4: Run and see it pass**

Run: `uv run python -m unittest tests.test_web_formatting -v`
Expected: 5 tests OK.

- [ ] **Step 5: Commit**

```bash
git add src/web/formatting.py tests/test_web_formatting.py
git commit -m "Add UI formatting helpers"
```

---

### Task 3: Wheel options and safe file names

**Files:**
- Create: `src/web/wheel.py`
- Test: `tests/test_web_wheel.py`

**Interfaces:**
- Produces:
  - `@dataclass(frozen=True) class WheelOptions` with fields `output: str` (`"png"` or `"html"`), `background: str` (`"dark"`, `"white"`, `"transparent"`), `transparent_theme: str | None` (`"light"`/`"dark"` only when background is transparent, else `None`), `map_scale: float`, `transit_gap_min: float`, `transit_min_km: float`, `transit_between_files: bool`.
  - `DEFAULT_OPTIONS = WheelOptions("png", "dark", None, 100.0, 10.0, 1.0, False)`
  - `parse_options(form: Mapping[str, str]) -> tuple[WheelOptions | None, dict[str, str]]`: returns options and an empty dict, or `None` and errors keyed by form field name.
  - `describe_options(options: WheelOptions) -> str`: the one-line summary shown while a job runs.
  - `is_gpx_name(filename: str) -> bool`
  - `safe_gpx_name(filename: str, taken: set[str]) -> str`: adds the result to `taken`.

Form field names (used by the templates in Tasks 9-11): `output`, `background`, `transparent_theme`, `map_scale`, `transit_gap_min`, `transit_min_km`, `transit_between_files` (checkbox, present as `"on"` when ticked). Missing fields take the default.

Error messages (exact):
- `map_scale` not a number or outside 100-400: `"Map scale must be between 100 and 400 %."`
- `transit_gap_min` not a number or not above 0: `"Pause must be more than 0 minutes."`
- `transit_min_km` not a number or below 0: `"Distance cannot be negative."`
- `output`, `background` or `transparent_theme` not one of the allowed values: `"Choose one of the options."`

- [ ] **Step 1: Write the failing tests**

```python
class OptionsTests(unittest.TestCase):
    def test_defaults(self):
        options, errors = wheel.parse_options({})
        self.assertEqual(errors, {})
        self.assertEqual(options, wheel.DEFAULT_OPTIONS)

    def test_transparent_theme_only_with_transparent_background(self):
        options, _ = wheel.parse_options({"background": "white", "transparent_theme": "dark"})
        self.assertIsNone(options.transparent_theme)
        options, _ = wheel.parse_options({"background": "transparent", "transparent_theme": "dark"})
        self.assertEqual(options.transparent_theme, "dark")
        options, _ = wheel.parse_options({"background": "transparent"})
        self.assertEqual(options.transparent_theme, "light")

    def test_rejects_bad_values_with_messages(self):
        options, errors = wheel.parse_options(
            {"map_scale": "450", "transit_gap_min": "0", "transit_min_km": "-1", "output": "gif"})
        self.assertIsNone(options)
        self.assertEqual(errors, {
            "map_scale": "Map scale must be between 100 and 400 %.",
            "transit_gap_min": "Pause must be more than 0 minutes.",
            "transit_min_km": "Distance cannot be negative.",
            "output": "Choose one of the options.",
        })

    def test_map_scale_ignored_for_interactive_output(self):
        options, errors = wheel.parse_options({"output": "html", "map_scale": "999"})
        self.assertEqual(errors, {})
        self.assertEqual(options.map_scale, 100.0)

    def test_describe_options(self):
        self.assertEqual(wheel.describe_options(wheel.DEFAULT_OPTIONS),
                         "PNG image · Dark · Map scale 100 % · Train or ferry 10 min, 1 km")
        options, _ = wheel.parse_options({"output": "html", "background": "transparent",
                                          "transparent_theme": "dark", "transit_between_files": "on",
                                          "transit_gap_min": "15", "transit_min_km": "2.5"})
        self.assertEqual(wheel.describe_options(options),
                         "Interactive pages · Transparent, for dark backgrounds · "
                         "Train or ferry 15 min, 2.5 km, also between rides")


class GpxNameTests(unittest.TestCase):
    def test_is_gpx_name(self):
        self.assertTrue(wheel.is_gpx_name("Tur.GPX"))
        self.assertFalse(wheel.is_gpx_name("notes.txt"))
        self.assertFalse(wheel.is_gpx_name("ride.fit.gz"))

    def test_safe_gpx_name_lowercases_extension_and_strips_folders(self):
        taken = set()
        self.assertEqual(wheel.safe_gpx_name("Tur.GPX", taken), "Tur.gpx")
        self.assertEqual(wheel.safe_gpx_name("../evil.gpx", taken), "evil.gpx")
        self.assertEqual(wheel.safe_gpx_name("C:\\rides\\day 1.gpx", taken), "day 1.gpx")
        self.assertEqual(wheel.safe_gpx_name(".hidden.gpx", taken), "hidden.gpx")

    def test_safe_gpx_name_replaces_unsafe_characters(self):
        self.assertEqual(wheel.safe_gpx_name("Tobermory: 🌨.gpx", set()), "Tobermory_ _.gpx")

    def test_safe_gpx_name_numbers_duplicates(self):
        taken = set()
        names = [wheel.safe_gpx_name("day.gpx", taken) for _ in range(3)]
        self.assertEqual(names, ["day.gpx", "day-2.gpx", "day-3.gpx"])
        self.assertEqual(wheel.safe_gpx_name(".gpx", taken), "ride.gpx")
```

- [ ] **Step 2: Run and see it fail**

Run: `uv run python -m unittest tests.test_web_wheel -v`
Expected: FAIL (no module `web.wheel`).

- [ ] **Step 3: Implement in `src/web/wheel.py`.** `safe_gpx_name`: take the part after the last `/` or `\`, drop a final `.gpx` (any case), replace every character outside `A-Z a-z 0-9 . _ -` and space with `_`, strip leading dots and spaces (the generator's `glob("*.gpx")` skips names starting with a dot), use `ride` if nothing is left, add `-2`, `-3` … before `.gpx` until the name is not in `taken`. Numbers in `describe_options` use the `:g` format (`100`, `2.5`). Background words: `Dark`, `White`, `Transparent, for light backgrounds`, `Transparent, for dark backgrounds`. The map-scale part appears only for PNG.

- [ ] **Step 4: Run and see it pass**

Run: `uv run python -m unittest tests.test_web_wheel -v`
Expected: 9 tests OK.

- [ ] **Step 5: Commit**

```bash
git add src/web/wheel.py tests/test_web_wheel.py
git commit -m "Add wheel options parsing and safe GPX names"
```

---

### Task 4: Running the generator and reading totals

**Files:**
- Modify: `src/web/wheel.py`
- Test: `tests/test_web_wheel.py` (add a class)

**Interfaces:**
- Consumes: `WheelOptions` (Task 3).
- Produces:
  - `GENERATOR_PATH = Path(__file__).resolve().parents[1] / "generate-wheel.py"`
  - `load_generator() -> types.ModuleType`: loads the script once with `importlib.util.spec_from_file_location("generate_wheel", GENERATOR_PATH)` and caches it. Call `matplotlib.use("Agg")` before loading.
  - `class NoTracksError(Exception)`
  - `@dataclass(frozen=True) class Totals`: `distance_km: float`, `elev_gain_m: float`, `rides: int`, `elapsed: str`, `transit_km: float`
  - `@dataclass(frozen=True) class WheelResult`: `kind: str` (`"png"`/`"html"`), `files: dict[str, bytes]`, `totals: Totals`, `first_date: date | None`, `last_date: date | None`
  - `PNG_NAME = "activity_wheel.png"`, `HTML_NAME = "activity_wheel.html"`, `DAY_NAME = "activity_wheel_day.html"`
  - `make_wheel(gpx_dir: Path, options: WheelOptions) -> WheelResult`

Behaviour of `make_wheel`:
- Transit keyword arguments: `transit_gap_s=options.transit_gap_min * 60`, `transit_min_m=options.transit_min_km * 1000`, `transit_between_files=options.transit_between_files`.
- Output goes to `gpx_dir / "out"` (create it). PNG: `create_activity_wheel(str(gpx_dir), str(out / PNG_NAME), options.background, options.transparent_theme, map_scale=options.map_scale, **transit)`. HTML: `create_interactive_wheel(str(gpx_dir), str(out / HTML_NAME), options.background, options.transparent_theme, **transit)` (it writes `DAY_NAME` beside it).
- If the expected file(s) do not exist afterwards (the generator printed "No valid GPX tracks found."), raise `NoTracksError`.
- Totals: `activities, _, _ = gen.parse_gpx_folder(str(gpx_dir), **transit)`, then `gen.summarize(activities)`; `rides=len(activities)`; `elapsed` is the generator's own string (for example `"47h 42m 41s"`), shown unchanged so it matches the wheel.
- `first_date`/`last_date`: min and max of `date.fromisoformat(act["date"])`, skipping values that do not parse (the generator falls back to file names); `None` if none parse.
- Exceptions from the generator (`ValueError`, `WheelSaveError`, `requests.RequestException`, gpxpy errors) are not caught here; Task 10 turns them into banners.

- [ ] **Step 1: Write the failing tests** (`from test_transit import point, write_gpx, white_tiles`: import only these functions, never a `TestCase` class, or its tests run twice. `setUp` creates `self.folder` in a `tempfile.TemporaryDirectory` with two files, `write_gpx(folder / "a.gpx", [[point(60 + i * 0.001, i * 60, 10 + i) for i in range(11)]])` and the same with `date="2026-05-02"` as `b.gpx`; `tearDown` removes it. Wrap the PNG test in `patch.object(wheel.load_generator().requests, "get", return_value=white_tiles())`.)

```python
class MakeWheelTests(unittest.TestCase):
    def test_png_result_has_file_totals_and_dates(self):
        result = wheel.make_wheel(self.folder, wheel.DEFAULT_OPTIONS)
        self.assertEqual(result.kind, "png")
        self.assertEqual(list(result.files), ["activity_wheel.png"])
        self.assertTrue(result.files["activity_wheel.png"].startswith(b"\x89PNG"))
        self.assertEqual(result.totals.rides, 2)
        self.assertGreater(result.totals.distance_km, 0)
        self.assertEqual((result.first_date, result.last_date), (date(2026, 5, 1), date(2026, 5, 2)))

    def test_html_result_has_both_pages(self):
        options, _ = wheel.parse_options({"output": "html"})
        result = wheel.make_wheel(self.folder, options)
        self.assertEqual(sorted(result.files), ["activity_wheel.html", "activity_wheel_day.html"])
        self.assertIn(b"activity_wheel_day.html", result.files["activity_wheel.html"])

    def test_folder_without_tracks_raises(self):
        with tempfile.TemporaryDirectory() as empty:
            with self.assertRaises(wheel.NoTracksError):
                wheel.make_wheel(Path(empty), wheel.DEFAULT_OPTIONS)

    def test_generator_file_is_untouched_by_loading(self):
        self.assertIs(wheel.load_generator(), wheel.load_generator())
```

- [ ] **Step 2: Run and see it fail**

Run: `uv run python -m unittest tests.test_web_wheel -v`
Expected: the new tests FAIL (`make_wheel` not defined).

- [ ] **Step 3: Implement `load_generator`, the dataclasses and `make_wheel` in `src/web/wheel.py`.**

- [ ] **Step 4: Run the whole suite**

Run: `uv run python -m unittest discover -s tests -v`
Expected: all tests OK.

- [ ] **Step 5: Commit**

```bash
git add src/web/wheel.py tests/test_web_wheel.py
git commit -m "Run the generator from the web layer and read totals"
```

---

### Task 5: Strava sign-in and tokens

**Files:**
- Create: `src/web/strava.py`
- Test: `tests/test_web_strava.py`

**Interfaces:**
- Produces:
  - Constants: `AUTHORIZE_URL = "https://www.strava.com/oauth/authorize"`, `TOKEN_URL = "https://www.strava.com/oauth/token"`, `API_URL = "https://www.strava.com/api/v3"`, `SCOPE = "activity:read_all"`
  - `class StravaError(Exception)`: its message is shown to the user.
  - `class NotConnectedError(StravaError)`
  - `@dataclass class Tokens`: `access_token: str`, `refresh_token: str`, `expires_at: int`
  - `class StravaAuth` with `__init__(self, client_id: str, client_secret: str, session=requests)` (kept as `self.session`), attributes `state: str | None` and `tokens: Tokens | None`, and:
    - `authorize_url(self, redirect_uri: str) -> str`: sets a new `state` (`secrets.token_urlsafe(16)`) and returns the authorize URL with `client_id`, `response_type=code`, `redirect_uri`, `approval_prompt=auto`, `scope`, `state` (use `urllib.parse.urlencode`).
    - `complete(self, code: str, state: str) -> None`: raises `StravaError("Strava sign-in could not be checked. Connect again.")` if `state` is not the stored one; otherwise POSTs to `TOKEN_URL` (`client_id`, `client_secret`, `code`, `grant_type=authorization_code`) and stores `Tokens`. A failed request or a non-200 answer raises `StravaError("Strava sign-in failed. Connect again.")`. The stored `state` is cleared either way.
    - `connected` property: `tokens is not None`.
    - `access_token(self, now: float | None = None) -> str`: raises `NotConnectedError("Not connected to Strava.")` without tokens. If `expires_at - 60 <= now`, POSTs `grant_type=refresh_token`; stores the new access token, expiry and refresh token (Strava may return a new one). If the refresh fails, clears the tokens and raises `NotConnectedError("Strava did not accept the renewed sign-in.")`.
    - `disconnect(self) -> None`: clears the tokens.

The tokens live only in this object, in memory. The `session` argument is anything with `post` and `get` methods like `requests`; tests pass a `unittest.mock.Mock`.

- [ ] **Step 1: Write the failing tests**

```python
def token_response(access="a1", refresh="r1", expires_at=2_000_000_000, status=200):
    response = Mock(status_code=status)
    response.json.return_value = {"access_token": access, "refresh_token": refresh, "expires_at": expires_at}
    return response

class AuthTests(unittest.TestCase):
    def setUp(self):
        self.session = Mock()
        self.auth = strava.StravaAuth("123", "secret", session=self.session)

    def test_authorize_url_has_scope_redirect_and_state(self):
        url = self.auth.authorize_url("http://myserver:8001/strava/callback")
        query = parse_qs(urlsplit(url).query)
        self.assertEqual(query["scope"], ["activity:read_all"])
        self.assertEqual(query["redirect_uri"], ["http://myserver:8001/strava/callback"])
        self.assertEqual(query["state"], [self.auth.state])

    def test_complete_rejects_wrong_state(self):
        self.auth.authorize_url("http://x/strava/callback")
        with self.assertRaises(strava.StravaError):
            self.auth.complete("code", "wrong")
        self.session.post.assert_not_called()
        self.assertFalse(self.auth.connected)

    def test_complete_stores_tokens(self):
        self.auth.authorize_url("http://x/strava/callback")
        self.session.post.return_value = token_response()
        self.auth.complete("code", self.auth.state)
        self.assertTrue(self.auth.connected)
        self.assertEqual(self.auth.access_token(now=1_000), "a1")

    def test_expired_token_is_refreshed_and_new_refresh_token_kept(self):
        self.auth.tokens = strava.Tokens("old", "r1", expires_at=1_000)
        self.session.post.return_value = token_response("a2", "r2", 9_000)
        self.assertEqual(self.auth.access_token(now=1_000), "a2")
        self.assertEqual(self.auth.tokens.refresh_token, "r2")
        self.assertEqual(self.session.post.call_args.kwargs["data"]["grant_type"], "refresh_token")

    def test_failed_refresh_disconnects(self):
        self.auth.tokens = strava.Tokens("old", "r1", expires_at=1_000)
        self.session.post.return_value = token_response(status=400)
        with self.assertRaises(strava.NotConnectedError):
            self.auth.access_token(now=1_000)
        self.assertFalse(self.auth.connected)
```

- [ ] **Step 2: Run and see it fail**

Run: `uv run python -m unittest tests.test_web_strava -v`
Expected: FAIL (no module `web.strava`).

- [ ] **Step 3: Implement the constants, exceptions, `Tokens` and `StravaAuth`.** POST with `data=` (form encoded), `timeout=15`.

- [ ] **Step 4: Run and see it pass**

Run: `uv run python -m unittest tests.test_web_strava -v`
Expected: 5 tests OK.

- [ ] **Step 5: Commit**

```bash
git add src/web/strava.py tests/test_web_strava.py
git commit -m "Add Strava sign-in with tokens kept in memory"
```

---

### Task 6: Strava ride list and request quota

**Files:**
- Modify: `src/web/strava.py`
- Test: `tests/test_web_strava.py` (add classes)

**Interfaces:**
- Consumes: `StravaAuth`, `StravaError`, `NotConnectedError` (Task 5).
- Produces:
  - `CYCLING_TYPES = frozenset({"Ride", "GravelRide", "MountainBikeRide", "EBikeRide", "EMountainBikeRide", "VirtualRide", "Velomobile", "Handcycle"})`, `MAX_RIDES = 85`, `QUOTA_RESERVE = 10`, `PAGE_SIZE = 200`
  - `class RateLimitError(StravaError)`: `__init__(self, message: str, retry_at: datetime, needed: int | None = None)`; attributes `retry_at` (aware, local time zone) and `needed`
  - `class TooManyRidesError(StravaError)`: `__init__(self, message: str, count: int)`; attribute `count`
  - `@dataclass(frozen=True) class Ride`: `id: int`, `name: str`, `sport_type: str`, `commute: bool`, `start: datetime` (aware, UTC), `utc_offset: timedelta`, `distance_m: float`, `elevation_m: float`, `has_gps: bool`; property `local_date -> date` = `(start + utc_offset).date()`
  - `ride_from_summary(item: dict) -> Ride`: from a Strava activity summary. `start` from `start_date` (`"2026-06-30T07:12:00Z"`); `utc_offset` = naive `start_date_local` minus naive `start_date`; `distance_m` from `distance`; `elevation_m` from `total_elevation_gain`; `has_gps` = non-empty `map.summary_polyline`.
  - `period_bounds(first: date, last: date) -> tuple[int, int]`: epoch seconds of local midnight at the start of `first` and of the day after `last`, in the process's local time zone (the container's `TZ`). Use `datetime.combine(day, time()).astimezone().timestamp()`.
  - `@dataclass(frozen=True) class Quota`: `short_usage: int`, `short_limit: int`, `daily_usage: int`, `daily_limit: int`
  - `parse_quota(headers: Mapping[str, str]) -> Quota | None`: from `X-ReadRateLimit-Usage` and `X-ReadRateLimit-Limit` (each `"15min,daily"`, for example `"31,450"` and `"100,1000"`); `None` if either is missing or malformed.
  - `next_quarter_hour(now: datetime) -> datetime` (the next :00, :15, :30 or :45, seconds zeroed; at exactly :15:00 the answer is :30) and `next_utc_midnight(now: datetime) -> datetime` (returned in `now`'s time zone).
  - `check_quota(quota: Quota | None, needed: int, now: datetime) -> None`: does nothing if `quota` is `None`. Free = limit − usage − `QUOTA_RESERVE` for each window. Daily free below `needed` → `RateLimitError(retry_at=next_utc_midnight(now), needed=needed)`; else 15-minute free below `needed` → `RateLimitError(retry_at=next_quarter_hour(now), needed=needed)`.
  - `class StravaClient` with `__init__(self, auth: StravaAuth, session=requests)` (kept as `self.auth` and `self.session`) and:
    - `list_rides(self, first: date, last: date, include_commutes: bool) -> tuple[list[Ride], Quota | None]`: GET `f"{API_URL}/athlete/activities"` with `after`, `before` from `period_bounds`, `page` (from 1), `per_page=PAGE_SIZE`; keep fetching while a page has `PAGE_SIZE` items. Keep only `sport_type` in `CYCLING_TYPES`; drop `commute` rides unless `include_commutes`. Sort by `start`. The quota is parsed from the last response.
    - `fetch_streams(self, activity_id: int) -> dict`: GET `f"{API_URL}/activities/{activity_id}/streams"` with `keys="latlng,altitude,time"`, `key_by_type="true"`; returns the JSON.
    - Every GET sends `Authorization: Bearer <auth.access_token()>`, `timeout=30`. Answers: 401 → `auth.disconnect()` and `NotConnectedError("Strava did not accept the sign-in.")`; 429 → `RateLimitError(retry_at=next_quarter_hour(now), needed=None)`; other status ≥ 400 → `StravaError(f"Strava answered with an error (HTTP {status}). Try again later.")`; `requests.RequestException` → `StravaError("Strava could not be reached. Check the server's internet connection and try again.")`.

- [ ] **Step 1: Write the failing tests** (build activity dicts with a module-level helper `summary(id, sport_type="Ride", commute=False, start="2026-06-30T07:00:00Z", local="2026-06-30T09:00:00Z", polyline="abc")` returning `{"id": id, "name": f"Ride {id}", "sport_type": sport_type, "commute": commute, "start_date": start, "start_date_local": local, "distance": 52300.0, "total_elevation_gain": 640.0, "map": {"summary_polyline": polyline}}`; responses are `Mock(status_code=200, headers={...})` with `.json.return_value`)

```python
class RideTests(unittest.TestCase):
    def test_ride_from_summary_reads_offset_and_gps(self):
        ride = strava.ride_from_summary(summary(1, start="2026-06-30T22:30:00Z", local="2026-07-01T00:30:00Z"))
        self.assertEqual(ride.utc_offset, timedelta(hours=2))
        self.assertEqual(ride.local_date, date(2026, 7, 1))
        self.assertTrue(ride.has_gps)
        self.assertFalse(strava.ride_from_summary(summary(2, polyline="")).has_gps)

class ListRidesTests(unittest.TestCase):
    def test_keeps_only_cycling_and_drops_commutes_by_default(self):
        page = [summary(1), summary(2, sport_type="Run"), summary(3, commute=True), summary(4, sport_type="GravelRide")]
        rides, _ = self.client_with_pages([page]).list_rides(date(2026, 6, 28), date(2026, 7, 6), False)
        self.assertEqual([r.id for r in rides], [1, 4])

    def test_includes_commutes_when_asked(self):
        rides, _ = self.client_with_pages([[summary(1), summary(3, commute=True)]]).list_rides(
            date(2026, 6, 28), date(2026, 7, 6), True)
        self.assertEqual([r.id for r in rides], [1, 3])

    def test_list_rides_fetches_next_page_when_page_is_full(self):
        full = [summary(i) for i in range(200)]
        client = self.client_with_pages([full, [summary(500)]])
        rides, _ = client.list_rides(date(2026, 1, 1), date(2026, 12, 31), False)
        self.assertEqual(len(rides), 201)
        self.assertEqual(self.session.get.call_count, 2)

    def test_401_disconnects(self):
        self.session.get.return_value = Mock(status_code=401, headers={})
        with self.assertRaises(strava.NotConnectedError):
            self.client.list_rides(date(2026, 6, 28), date(2026, 7, 6), False)
        self.assertFalse(self.auth.connected)

class QuotaTests(unittest.TestCase):
    NOW = datetime(2026, 7, 6, 14, 7, tzinfo=timezone(timedelta(hours=2)))

    def test_parse_quota(self):
        self.assertEqual(strava.parse_quota({"X-ReadRateLimit-Usage": "31,450", "X-ReadRateLimit-Limit": "100,1000"}),
                         strava.Quota(31, 100, 450, 1000))
        self.assertIsNone(strava.parse_quota({}))

    def test_enough_quota_passes(self):
        strava.check_quota(strava.Quota(0, 100, 0, 1000), 85, self.NOW)

    def test_reserve_is_kept_for_other_apps(self):
        with self.assertRaises(strava.RateLimitError) as caught:
            strava.check_quota(strava.Quota(6, 100, 0, 1000), 85, self.NOW)
        self.assertEqual(caught.exception.retry_at, self.NOW.replace(minute=15))
        self.assertEqual(caught.exception.needed, 85)

    def test_daily_limit_waits_for_utc_midnight(self):
        with self.assertRaises(strava.RateLimitError) as caught:
            strava.check_quota(strava.Quota(0, 100, 950, 1000), 50, self.NOW)
        self.assertEqual(caught.exception.retry_at, datetime(2026, 7, 7, 2, 0, tzinfo=self.NOW.tzinfo))

    def test_next_quarter_hour_on_the_mark(self):
        self.assertEqual(strava.next_quarter_hour(self.NOW.replace(minute=15, second=0)), self.NOW.replace(minute=30))
```

(`setUp` creates `self.session = Mock()`, `self.auth = StravaAuth("123", "secret", session=self.session)` with valid tokens and a far-future `expires_at`, and `self.client = StravaClient(self.auth, session=self.session)`; `client_with_pages` sets `self.session.get.side_effect` to one 200 response per page and returns `self.client`.)

- [ ] **Step 2: Run and see it fail**

Run: `uv run python -m unittest tests.test_web_strava -v`
Expected: the new tests FAIL.

- [ ] **Step 3: Implement everything listed under Produces.**

- [ ] **Step 4: Run and see it pass**

Run: `uv run python -m unittest tests.test_web_strava -v`
Expected: all OK.

- [ ] **Step 5: Commit**

```bash
git add src/web/strava.py tests/test_web_strava.py
git commit -m "Add Strava ride list, filters and request quota check"
```

---

### Task 7: Strava fetch job and streams to GPX

**Files:**
- Modify: `src/web/strava.py`
- Test: `tests/test_web_strava.py` (add classes)

**Interfaces:**
- Consumes: `StravaClient`, `Ride`, `check_quota`, `MAX_RIDES`, `TooManyRidesError` (Task 6).
- Produces:
  - `@dataclass class FetchResult`: `rides: list[Ride]` (all listed rides, usable or not), `streams: dict[int, dict]` (by ride id, usable rides only)
  - `fetch_rides(client: StravaClient, first: date, last: date, include_commutes: bool, progress: Callable[[int, int | None, str], None], now: Callable[[], datetime] = lambda: datetime.now().astimezone()) -> FetchResult`
  - `streams_to_gpx(ride: Ride, streams: dict) -> str`
  - `gpx_file_name(ride: Ride) -> str`: `f"{ride.local_date.isoformat()}_{ride.id}.gpx"`

Behaviour of `fetch_rides`:
1. `progress(0, None, "Finding rides")`, then `client.list_rides(...)`.
2. `usable = [r for r in rides if r.has_gps]`. If `len(usable) > MAX_RIDES`, raise `TooManyRidesError(f"{len(usable)} rides found. At most 85 can be fetched at a time. Choose a shorter period.")` with `count=len(usable)`.
3. `check_quota(quota, len(usable), now())`.
4. For each usable ride, numbered from 1: `progress(i, len(usable), ride.name)`, then `client.fetch_streams(ride.id)`.

Behaviour of `streams_to_gpx` (gpxpy objects, `gpx.to_xml()`):
- One track named `ride.name`, one segment.
- Point `i`: latitude/longitude from `streams["latlng"]["data"][i]`, time = `ride.start.astimezone(timezone(ride.utc_offset)) + timedelta(seconds=streams["time"]["data"][i])`, elevation from `streams["altitude"]["data"][i]` when the `altitude` stream exists, else no elevation.
- The time zone offset is written into the GPX, so the generator dates the ride by its local date (checked during design: gpxpy writes `+02:00` and reads it back).

- [ ] **Step 1: Write the failing tests**

```python
class StreamsToGpxTests(unittest.TestCase):
    def test_gpx_uses_local_date_after_midnight(self):
        ride = strava.ride_from_summary(summary(7, start="2026-06-30T22:30:00Z", local="2026-07-01T00:30:00Z"))
        streams = {"latlng": {"data": [[60.0, 10.0], [60.01, 10.0]]}, "time": {"data": [0, 600]},
                   "altitude": {"data": [100.0, 110.0]}}
        parsed = gpxpy.parse(strava.streams_to_gpx(ride, streams))
        self.assertEqual(parsed.tracks[0].name, ride.name)
        self.assertEqual(parsed.get_time_bounds().start_time.strftime("%Y-%m-%d"), "2026-07-01")
        self.assertEqual(parsed.get_duration(), 600)

    def test_missing_altitude_gives_points_without_elevation(self):
        ride = strava.ride_from_summary(summary(8))
        streams = {"latlng": {"data": [[60.0, 10.0]]}, "time": {"data": [0]}}
        point = gpxpy.parse(strava.streams_to_gpx(ride, streams)).tracks[0].segments[0].points[0]
        self.assertIsNone(point.elevation)

    def test_gpx_file_name(self):
        ride = strava.ride_from_summary(summary(8))
        self.assertEqual(strava.gpx_file_name(ride), "2026-06-30_8.gpx")

class FetchRidesTests(unittest.TestCase):
    def test_fetches_streams_for_usable_rides_and_reports_progress(self):
        client = Mock()
        rides = [strava.ride_from_summary(summary(1)), strava.ride_from_summary(summary(2, polyline=""))]
        client.list_rides.return_value = (rides, strava.Quota(0, 100, 0, 1000))
        client.fetch_streams.return_value = {"latlng": {"data": []}, "time": {"data": []}}
        calls = []
        result = strava.fetch_rides(client, date(2026, 6, 28), date(2026, 7, 6), False,
                                    lambda *a: calls.append(a), now=lambda: QuotaTests.NOW)
        self.assertEqual(calls, [(0, None, "Finding rides"), (1, 1, rides[0].name)])
        self.assertEqual(list(result.streams), [1])
        self.assertEqual(len(result.rides), 2)

    def test_more_than_85_usable_rides_is_refused_before_streams(self):
        client = Mock()
        client.list_rides.return_value = ([strava.ride_from_summary(summary(i)) for i in range(86)], None)
        with self.assertRaises(strava.TooManyRidesError) as caught:
            strava.fetch_rides(client, date(2026, 1, 1), date(2026, 12, 31), False, lambda *a: None)
        self.assertEqual(caught.exception.count, 86)
        client.fetch_streams.assert_not_called()
```

- [ ] **Step 2: Run and see it fail**

Run: `uv run python -m unittest tests.test_web_strava -v`
Expected: the new tests FAIL.

- [ ] **Step 3: Implement `FetchResult`, `fetch_rides`, `streams_to_gpx`, `gpx_file_name`.**

- [ ] **Step 4: Run and see it pass**

Run: `uv run python -m unittest tests.test_web_strava -v`
Expected: all OK.

- [ ] **Step 5: Commit**

```bash
git add src/web/strava.py tests/test_web_strava.py
git commit -m "Fetch Strava streams with progress and write them as GPX"
```

---

### Task 8: One background job at a time

**Files:**
- Create: `src/web/jobs.py`
- Test: `tests/test_web_jobs.py`

**Interfaces:**
- Produces:
  - `@dataclass class JobStatus`: `kind: str` (`"fetch"` or `"wheel"`), `stage: str`, `done: int = 0`, `total: int | None = None`, `label: str = ""`, `finished: bool = False`, `error: BaseException | None = None`, `result: object = None`
  - `class JobRunner` with:
    - `status: JobStatus | None`
    - `busy(self) -> bool`: a job exists and is not finished.
    - `start(self, kind: str, stage: str, work: Callable[[Callable[[int, int | None, str], None]], object]) -> bool`: returns `False` without doing anything if busy. Otherwise creates a new `JobStatus`, runs `work(progress)` in a daemon `threading.Thread`, where `progress(done, total, label)` updates the status. On return, stores `result`; on an exception, stores `error` and logs it with `logging.exception`. Sets `finished=True` last.
    - `take_finished(self) -> JobStatus | None`: if the job is finished, returns its status and clears it (so the runner is free); otherwise `None`.
    - `join(self, timeout: float = 10) -> None`: waits for the current thread, if any (used by tests).
  - Guard `status` changes with a `threading.Lock`.

- [ ] **Step 1: Write the failing tests**

```python
class JobRunnerTests(unittest.TestCase):
    def test_runs_work_and_reports_progress_and_result(self):
        runner = jobs.JobRunner()
        def work(progress):
            progress(1, 2, "first")
            return "done"
        self.assertTrue(runner.start("fetch", "Fetching from Strava", work))
        runner.join()
        status = runner.take_finished()
        self.assertEqual((status.done, status.total, status.label, status.result), (1, 2, "first", "done"))
        self.assertIsNone(runner.status)

    def test_second_job_is_refused(self):
        runner = jobs.JobRunner()
        gate = threading.Event()
        runner.start("wheel", "Making wheel", lambda progress: gate.wait(5))
        self.assertTrue(runner.busy())
        self.assertFalse(runner.start("fetch", "Fetching from Strava", lambda progress: None))
        gate.set()
        runner.join()
        self.assertFalse(runner.busy())

    def test_error_is_kept_and_frees_the_runner(self):
        runner = jobs.JobRunner()
        def work(progress):
            raise ValueError("boom")
        with self.assertLogs(level="ERROR"):
            runner.start("wheel", "Making wheel", work)
            runner.join()
        status = runner.take_finished()
        self.assertIsInstance(status.error, ValueError)
        self.assertTrue(runner.start("wheel", "Making wheel", lambda progress: None))
```

- [ ] **Step 2: Run and see it fail**

Run: `uv run python -m unittest tests.test_web_jobs -v`
Expected: FAIL (no module).

- [ ] **Step 3: Implement `JobStatus` and `JobRunner` in `src/web/jobs.py`.**

- [ ] **Step 4: Run and see it pass**

Run: `uv run python -m unittest tests.test_web_jobs -v`
Expected: 3 tests OK.

- [ ] **Step 5: Commit**

```bash
git add src/web/jobs.py tests/test_web_jobs.py
git commit -m "Add a one-at-a-time background job runner"
```

---

### Task 9: App shell, page layout and static files

**Files:**
- Create: `src/web/main.py`, `src/web/templates/base.html`, `src/web/templates/index.html`, `src/web/templates/_icons.html`, `src/web/templates/_header.html`, `src/web/templates/_side.html`, `src/web/templates/_source_gpx.html`, `src/web/templates/_source_strava.html`, `src/web/templates/_options.html`, `src/web/templates/_empty.html`, `src/web/static/tokens.css`, `src/web/static/app.css`, `src/web/static/main.js`, `src/web/static/htmx.min.js`
- Test: `tests/test_web_app.py`

**Interfaces:**
- Consumes: `WheelOptions`, `DEFAULT_OPTIONS`, `describe_options` (Task 3); `StravaAuth`, `StravaClient` (Tasks 5-6); `JobRunner` (Task 8); `formatting` (Task 2).
- Produces:
  - In `src/web/main.py`: `app = FastAPI()`, `templates = Jinja2Templates(directory=<this folder>/"templates")` with the `formatting` functions registered as Jinja filters (`km`, `metres`, `ride_date`, `date_range`, `file_size`), static files mounted at `/static`.
  - `@dataclass class AppState`: `auth: StravaAuth | None` (`None` when `STRAVA_CLIENT_ID` or `STRAVA_CLIENT_SECRET` is empty), `client: StravaClient | None` (`StravaClient(auth)` when `auth` exists), `source: str = "gpx"`, `uploads: dict[str, bytes]` (safe name → bytes, in upload order), `upload_errors: dict[str, str]`, `fetch: FetchResult | None`, `options: WheelOptions = DEFAULT_OPTIONS`, `result: WheelResult | None`, `result_version: int = 0`, `view: str = "empty"` (what `#main` shows when no job runs: `"empty"`, `"rides"` or `"result"`), `chosen: set[int] | None` (ride ids ticked for the last Strava wheel), `jobs: JobRunner`, `banner: dict | None`, `toast: str | None`.
  - `state: AppState` (module global) and `reset_state() -> None`, which rebuilds it from the environment (tests call it in `setUp`).
  - `render_page(request) -> HTMLResponse` builds `index.html` from `state`.
  - Routes: `GET /` (page), `GET /health` (`{"status": "ok"}`), `GET /source/{name}` (`name` is `gpx` or `strava`; sets `state.source`; returns `_side.html`; 404 otherwise).
  - Element ids the later tasks target: `#conn` (Strava state in the header), `#side` (left column, one element), `#source-panel` (inside `#side`), `#main` (right column), `#toasts` (fixed container for toasts).
  - Jinja macro `icon(name, size=18)` in `_icons.html`, returning the inline Lucide SVG for these names (copy the paths from the sketches): `chart-pie`, `upload`, `file`, `route`, `refresh-cw`, `briefcase`, `map-pin-off`, `train-front`, `sliders-horizontal`, `download`, `circle-check`, `unplug`, `clock`, `triangle-alert`, `octagon-alert`, `x`. Every icon has `aria-hidden="true"`.

Layout and look come from the sketches (`1-gpx-ready.html` is the reference for this task). Concretely:
- `base.html`: `<html lang="en">`, title `Activity wheel`, the Inter link from Google Fonts as in the sketches, `/static/tokens.css`, `/static/app.css`, `/static/htmx.min.js`, `/static/main.js` (defer). Header (`_header.html`) as in the sketches: `chart-pie` icon and "Activity wheel" on the left; on the right `#conn`: "Connected to Strava" (success badge) or "Strava not connected" (neutral badge) plus the connect button (Task 11 fills in the button); nothing on the right if Strava is not set up.
- `index.html`: `<main class="wrap">` with `#side` (`_side.html`) and `#main` (`_empty.html` for now), and an empty `#toasts`.
- `_side.html`: the "Rides" card with the two source tabs (buttons with `hx-get="/source/gpx"` and `/source/strava`, `hx-target="#side"`, `hx-swap="outerHTML"`), then `#source-panel` (`_source_gpx.html` or `_source_strava.html`), then the "Wheel options" card (`_options.html`). Takes a `busy` flag; when busy, the tabs are disabled, the options card shows only `describe_options(state.options)` and a disabled "Make wheel" button with the note "Available again when this wheel is ready."
- `_options.html`: one `<form id="wheel-form">` (Task 10 adds its `hx-post`) with: "Output" segmented radios (`PNG image` / `Interactive pages`), "Background" (`Dark` / `White` / `Transparent`), "Labels" shown only for a transparent background (`For light backgrounds` / `For dark backgrounds`, field `transparent_theme`), "Map scale" range 100-400 step 25 with its value shown as `100 %` and the help text `Larger means bigger place names and less map detail. PNG only.`, and a `<details>` "Train or ferry" with `Pause (min)` (`transit_gap_min`), `Distance (km)` (`transit_min_km`), help text `A pause at least this long, across at least this distance, counts as a train or ferry ride.`, checkbox `Also between rides on the same day` (`transit_between_files`); the summary line shows the current values (`10 min, 1 km`). Then the primary button `Make wheel`. Field values come from `state.options`; each field shows its inline error from an `errors` dict when given (message in `.err` with the `octagon-alert` icon, input gets `aria-invalid="true"`).
- Show/hide without JavaScript, using `:has()` in `app.css`: map scale only when `output=png` is checked; "Labels" only when `background=transparent` is checked.
- `_source_gpx.html`: the drop zone (the file input covers the whole zone so files can be dropped on it; label `Drop GPX files here`, button-styled label `Choose files`, `accept=".gpx"`, `multiple`) and the file list (`N files`, each with `file` icon, name and `file_size`). Task 10 wires the upload.
- `_source_strava.html`: if Strava is not set up: the text `Strava is not set up. Add STRAVA_CLIENT_ID and STRAVA_CLIENT_SECRET to .env and restart.`; otherwise the fetch form (Task 11 fills it in; for now the From/To date fields, the `Include commutes` checkbox, the help text `Only rides are fetched, of every type. At most 85 at a time.` and the `Fetch rides` button).
- `_empty.html`: the empty state from the sketch (`Your wheel appears here` / `Add GPX files or fetch rides from Strava, choose the options, then make the wheel.`).
- `static/tokens.css`: a byte-for-byte copy of `design/route-tools/tokens.css` (add nothing; when the profile changes, copy it again).
- `static/app.css`: start from `design/route-tools/sketches/app.css` and add: the `:has()` show/hide rules; a visible focus ring (`outline: 2px solid var(--accent); outline-offset: 2px` on `:focus-visible`); the sliding progress segment as a CSS animation, still under `@media (prefers-reduced-motion: reduce)`; the toast countdown bar as a 6 s CSS animation; the checkerboard frame for transparent PNGs (`surface` and `surface-raised` squares of 16 px).
- `static/htmx.min.js`: download `https://unpkg.com/htmx.org@2.0.4/dist/htmx.min.js` and commit it.
- `static/main.js`: empty for now except a `DOMContentLoaded`/`htmx:load` hook that updates the map-scale value text when the range moves (`100 %`). Tasks 10-11 add more.

- [ ] **Step 1: Write the failing tests** (`setUp`: remove `STRAVA_CLIENT_ID` and `STRAVA_CLIENT_SECRET` from the environment for the test with `patch.dict(os.environ)` started in `setUp` and stopped with `addCleanup`, so a developer's own variables do not leak in; call `main.reset_state()`; create `self.client = TestClient(main.app)`. Tests look for exact attribute strings, so write attributes in the order the tests show: `name`, `value`, then `form`, then `checked`.)

```python
class ShellTests(unittest.TestCase):
    def test_health(self):
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})

    def test_page_has_layout_and_defaults(self):
        html = self.client.get("/").text
        for needle in ['id="side"', 'id="main"', 'id="toasts"', "Activity wheel", "Drop GPX files here",
                       "Your wheel appears here", 'name="output" value="png" checked',
                       'name="background" value="dark" checked', "Make wheel", "/static/htmx.min.js"]:
            self.assertIn(needle, html)

    def test_strava_not_set_up_message(self):
        html = self.client.get("/source/strava").text
        self.assertIn("Strava is not set up.", html)

    def test_strava_tab_with_credentials_shows_fetch_form(self):
        with patch.dict(os.environ, {"STRAVA_CLIENT_ID": "123", "STRAVA_CLIENT_SECRET": "s"}):
            main.reset_state()
            html = TestClient(main.app).get("/source/strava").text
        self.assertIn("Include commutes", html)
        self.assertIn("Fetch rides", html)

    def test_unknown_source_is_404(self):
        self.assertEqual(self.client.get("/source/ftp").status_code, 404)

    def test_tokens_css_is_the_design_profile_copy(self):
        repo = Path(__file__).resolve().parents[1]
        self.assertEqual((repo / "src/web/static/tokens.css").read_bytes(),
                         (repo / "design/route-tools/tokens.css").read_bytes())
```

- [ ] **Step 2: Run and see it fail**

Run: `uv run python -m unittest tests.test_web_app -v`
Expected: FAIL (no module `web.main`).

- [ ] **Step 3: Implement `main.py`, the templates and the static files listed above.**

- [ ] **Step 4: Run the tests and look at the page**

Run: `uv run python -m unittest tests.test_web_app -v` → all OK.
Then run the app (`cp .env.example .env` once if there is no `.env`; empty values are fine without Strava. Then `cd src && uv run --env-file ../.env uvicorn web.main:app --reload --log-config web/uvicorn_log_config.ini` once Task 12 exists; until then without `--log-config`) and compare http://localhost:8000 with `design/route-tools/sketches/1-gpx-ready.html` in a browser, at desktop width and at about 400 px. If you cannot open a browser, write that under **Not verified**.

- [ ] **Step 5: Commit**

```bash
git add src/web tests/test_web_app.py
git commit -m "Add web app shell, layout and static files"
```

---

### Task 10: GPX upload, generation, progress and result

**Files:**
- Modify: `src/web/main.py`, `src/web/templates/_source_gpx.html`, `src/web/templates/_options.html`, `src/web/templates/_side.html`, `src/web/static/main.js`, `src/web/static/app.css`
- Create: `src/web/templates/_status.html`, `src/web/templates/_result.html`, `src/web/templates/_banner.html`, `src/web/templates/_toast.html`
- Test: `tests/test_web_app.py` (add a class)

**Interfaces:**
- Consumes: `parse_options`, `safe_gpx_name`, `is_gpx_name`, `make_wheel`, `NoTracksError`, `WheelResult`, `PNG_NAME`, `HTML_NAME`, `DAY_NAME` (Tasks 3-4); `JobRunner` (Task 8).
- Produces:
  - `POST /gpx` (multipart, field `files`, several files): replaces `state.uploads` with the new files under `safe_gpx_name`s. A non-GPX name rejects the whole upload with `state.upload_errors["files"] = f"Only .gpx files can be added: {name}"` and keeps the old uploads. Returns `_source_gpx.html`.
  - `POST /gpx/clear`: empties `state.uploads`, returns `_source_gpx.html` (the "Change files" button in the result view posts here).
  - `POST /generate` (form `wheel-form`): (1) `parse_options`; on errors respond with `_side.html` showing the errors and headers `HX-Retarget: #side`, `HX-Reswap: outerHTML`. (2) With source `gpx` and no uploads: same, with the error `Add at least one GPX file.` under the file list. (3) If a job is running, respond with status 200 (htmx 2 does not swap 4xx answers by default), a banner `Another job is running` / `Wait until it is done, then try again.` and, below it, `_status.html` for the running job, so the page keeps following it; no second job is started. (4) Otherwise store `state.options`, start the job `("wheel", "Making wheel", work)` and respond with `_status.html` for `#main` plus `_side.html` with `busy=True` as an out-of-band swap (`hx-swap-oob="true"`).
  - The `work` function: copy its inputs (`dict(state.uploads)`, the options) before starting the job, so later requests cannot change them. In a `tempfile.TemporaryDirectory()`: `progress(0, None, "Preparing rides")`, write each upload as `<name>` (Task 11 adds the Strava source), `progress(0, None, "Making wheel and downloading map tiles")` for PNG or `"Making wheel"` for HTML, then `return make_wheel(Path(tmp), options)`.
  - **Main content** (one helper, used by `/status`, `/` and later routes): while a job runs, `_status.html`. Otherwise a pending `state.banner` (rendered once, then set to `None`) followed by the content for `state.view`: `"result"` → `_result.html`, `"rides"` → `_rides.html` (Task 11), `"empty"` → `_empty.html`. A banner therefore sits above the view it belongs to, and the page shows at most one banner.
  - `GET /status`: if a job is running → `_status.html` (polling continues). If it finished → stores the outcome (`state.result`, `state.result_version += 1` and `state.view = "result"` on success; on an error `state.banner = banner_for(error, status.kind)` and the view stays as it was), and returns the main content plus `_side.html` (not busy) out-of-band and, on success, the toast `Wheel ready` out-of-band. With no job → the main content.
  - Toasts out-of-band: htmx strips the element that carries `hx-swap-oob="beforeend:#toasts"` and inserts only its children, so wrap the toast: `<div hx-swap-oob="beforeend:#toasts"><div class="toast" role="status">…</div></div>`.
  - `GET /` shows the main content and `_side.html` with `busy` while a job runs; a pending `state.toast` is rendered inside `#toasts` and then set to `None`.
  - `GET /result/{name}`: serves `state.result.files[name]` (`image/png` for `.png`, `text/html; charset=utf-8` for `.html`), 404 if no result or no such file; `?download=1` adds `Content-Disposition: attachment; filename="<name>"`.
  - `banner_for(error: BaseException, kind: str = "wheel") -> dict` with keys `title`, `text`, and `retry`: `None`, or the job kind to repeat (`"wheel"` or `"fetch"`) for rows marked (retry). The first matching row wins, so keep the rows in this order. Exact copy:

| Error | title | text |
|---|---|---|
| `NoTracksError` | `No rides to draw` | `None of the rides had a usable GPS track. Check that the files are GPX files with track points.` |
| `requests.RequestException` | `Could not download the map` | `OpenStreetMap did not answer, so the PNG could not be made. Check the server's internet connection and try again.` (retry) |
| `gpxpy.gpx.GPXException` (broken XML raises its subclass `GPXXMLSyntaxException`; checked) or `UnicodeDecodeError` (the generator reads files as UTF-8; must come before the `ValueError` row) | `A GPX file could not be read` | `One of the files is not valid GPX. Remove it and try again.` |
| `ValueError` or the generator's `WheelSaveError` | `The wheel could not be made` | `str(error)` |
| anything else | `Something went wrong` | `The wheel could not be made. The details are in the log (docker logs route-tools).` |

  (Task 11 adds the Strava rows.)

Templates and behaviour (match `2-making-wheel.html`, `3-result.html`, `6-errors.html`):
- `_source_gpx.html`: wrap the drop zone in `<form hx-post="/gpx" hx-encoding="multipart/form-data" hx-trigger="change" hx-target="#source-panel" hx-swap="outerHTML">`; show `upload_errors["files"]` inline.
- `_options.html`: `wheel-form` gets `hx-post="/generate" hx-target="#main" hx-swap="innerHTML"`.
- `_source_gpx.html` file list: `1 file` / `N files` (singular for one); the result view's Rides card likewise `1 GPX file` / `N GPX files`.
- `_status.html`: a card with `aria-live="polite"`, the stage as `label`, the bar (determinate width `done/total` when `total` is set, else the sliding segment), the progress label line, and for a PNG generation the line `A PNG usually takes 10 to 40 seconds.` The element polls: `hx-get="/status" hx-trigger="every 1s" hx-swap="outerHTML"`.
- `_result.html`: heading `date_range(first, last)` (omit if no dates), the line `PNG image, <background>, <width> × <height> px` (read the size with Pillow; numbers with thousands separators, `2,432 × 2,334 px`; `<background>` is the lowercase background word from `describe_options`) or `Interactive pages, <background>`, the download button(s) (`Download PNG`; or `Download wheel page` and `Download day page`, both with `download` icon, as links to `/result/<name>?download=1`), the totals row (`Distance` km, `Elevation gain` metres, `Rides`, `Elapsed time` as the generator's string, `Train or ferry` `≈ N km` only when `transit_km > 0`), then the frame: PNG as `<img src="/result/activity_wheel.png?v={version}" alt="Activity wheel">`; HTML as `<iframe src="/result/activity_wheel.html?v={version}" title="Interactive activity wheel">` at 760 px height. Frame ground: `wheel-dark-ground` for dark, `wheel-white-ground` with a `line` border for white, the checkerboard for transparent. Below the downloads for HTML, the small text `Put both files in the docs folder to publish them on GitHub Pages.`
- In the result view the "Rides" card shows `N GPX files` / `<first name> and N-1 more` and a `Change files` button (`hx-post="/gpx/clear"`, target `#source-panel`), as in `3-result.html`.
- `_banner.html`: as in `6-errors.html`; when `retry` is `"wheel"`, a `Try again` button that resubmits the options (`hx-post="/generate" hx-include="#wheel-form" hx-target="#main" hx-swap="innerHTML"`; Task 11 adds `"fetch"`); a close button that removes the banner.
- `_toast.html`: as in the sketches; `role="status"`.
- `main.js`: toasts close after 6 seconds; the timer pauses while the toast is hovered or focused; the close button removes it at once. Start the timer for toasts present at page load and for toasts htmx inserts later (`htmx:load`).

- [ ] **Step 1: Write the failing tests** (`GPX_DAY1`/`GPX_DAY2` are small GPX documents as bytes on 1 and 2 May 2026, built like the helpers in `tests/test_transit.py`; `self.tiles()` returns `patch.object(wheel.load_generator().requests, "get", return_value=white_tiles())`; after a POST that starts a job call `main.state.jobs.join()`, then `GET /status`)

```python
class GpxFlowTests(unittest.TestCase):
    def upload(self, *files):
        return self.client.post("/gpx", files=[("files", (name, data, "application/gpx+xml")) for name, data in files])

    def test_upload_lists_files_with_safe_names(self):
        html = self.upload(("Day 1.GPX", GPX_DAY1), ("Day 1.gpx", GPX_DAY2)).text
        self.assertIn("2 files", html)
        self.assertEqual(list(main.state.uploads), ["Day 1.gpx", "Day 1-2.gpx"])

    def test_non_gpx_upload_is_refused(self):
        html = self.upload(("notes.txt", b"hi")).text
        self.assertIn("Only .gpx files can be added: notes.txt", html)
        self.assertEqual(main.state.uploads, {})

    def test_generate_without_files_shows_inline_error(self):
        response = self.client.post("/generate", data={})
        self.assertEqual(response.headers["HX-Retarget"], "#side")
        self.assertIn("Add at least one GPX file.", response.text)

    def test_generate_png_end_to_end(self):
        self.upload(("a.gpx", GPX_DAY1), ("b.gpx", GPX_DAY2))
        with self.tiles():
            started = self.client.post("/generate", data={"output": "png"})
            self.assertIn('hx-get="/status"', started.text)
            self.assertIn('hx-swap-oob="true"', started.text)
            main.state.jobs.join()
        finished = self.client.get("/status").text
        self.assertIn("Wheel ready", finished)
        self.assertIn("Download PNG", finished)
        self.assertIn("Distance", finished)
        png = self.client.get("/result/activity_wheel.png?download=1")
        self.assertEqual(png.headers["content-type"], "image/png")
        self.assertIn('attachment; filename="activity_wheel.png"', png.headers["content-disposition"])

    def test_generate_html_serves_both_pages(self):
        self.upload(("a.gpx", GPX_DAY1))
        self.client.post("/generate", data={"output": "html"})
        main.state.jobs.join()
        self.client.get("/status")
        self.assertEqual(self.client.get("/result/activity_wheel_day.html").status_code, 200)
        self.assertEqual(self.client.get("/result/nope.html").status_code, 404)

    def test_broken_gpx_shows_banner_and_frees_job(self):
        self.upload(("broken.gpx", b"<gpx><trk>"))
        self.client.post("/generate", data={"output": "html"})
        main.state.jobs.join()
        html = self.client.get("/status").text
        self.assertIn("A GPX file could not be read", html)
        self.assertFalse(main.state.jobs.busy())

    def test_generate_while_busy_is_refused(self):
        self.upload(("a.gpx", GPX_DAY1))
        gate = threading.Event()
        main.state.jobs.start("fetch", "Fetching from Strava", lambda progress: gate.wait(5))
        response = self.client.post("/generate", data={})
        self.assertEqual(main.state.jobs.status.kind, "fetch")
        gate.set()
        main.state.jobs.join()
        self.assertEqual(response.status_code, 200)
        self.assertIn("Another job is running", response.text)
        self.assertIn('hx-get="/status"', response.text)

    def test_failed_map_download_keeps_view_and_offers_retry(self):
        self.upload(("a.gpx", GPX_DAY1))
        with patch.object(wheel.load_generator().requests, "get", side_effect=requests.ConnectionError()):
            self.client.post("/generate", data={"output": "png"})
            main.state.jobs.join()
        html = self.client.get("/status").text
        self.assertIn("Could not download the map", html)
        self.assertIn("Try again", html)
        self.assertIn("Your wheel appears here", html)
        self.assertNotIn("Could not download the map", self.client.get("/").text)

    def test_options_errors_are_shown_inline(self):
        self.upload(("a.gpx", GPX_DAY1))
        response = self.client.post("/generate", data={"map_scale": "50"})
        self.assertIn("Map scale must be between 100 and 400 %.", response.text)
```

- [ ] **Step 2: Run and see it fail**

Run: `uv run python -m unittest tests.test_web_app -v`
Expected: the new tests FAIL.

- [ ] **Step 3: Implement the routes, `banner_for`, the templates and `main.js` additions listed above.**

- [ ] **Step 4: Run the whole suite, then try it by hand**

Run: `uv run python -m unittest discover -s tests -v` → all OK.
Then run the app and make a PNG and an interactive wheel from your own small GPX files (or files written by the test helpers). Compare with `2-making-wheel.html` and `3-result.html`. Note anything you could not check under **Not verified**.

- [ ] **Step 5: Commit**

```bash
git add src/web tests/test_web_app.py
git commit -m "Add GPX upload, wheel generation with progress, result and downloads"
```

---

### Task 11: Strava connect, fetch and choose rides

**Files:**
- Modify: `src/web/main.py`, `src/web/templates/_header.html`, `src/web/templates/_source_strava.html`, `src/web/templates/_status.html`, `src/web/templates/_banner.html`, `src/web/templates/_result.html`, `src/web/static/main.js`
- Create: `src/web/templates/_rides.html`, `src/web/static/strava/` (Strava's official artwork)
- Test: `tests/test_web_app.py` (add a class)

**Interfaces:**
- Consumes: `StravaAuth`, `StravaClient`, `fetch_rides`, `FetchResult`, `streams_to_gpx`, `gpx_file_name`, `StravaError`, `NotConnectedError`, `RateLimitError`, `TooManyRidesError` (Tasks 5-7); everything from Task 10.
- Produces:
  - Pitfall: `main.py` has a module global named `state`, the callback has a query parameter named `state`, and the fetch form has a field named `from` (a Python keyword). Name the Python parameters differently and map them with aliases, for example `oauth_state: str = Query("", alias="state")` and `first: str = Form("", alias="from")`.
  - All `/strava/...` routes answer 404 when Strava is not set up (`state.auth is None`).
  - `GET /strava/connect`: 303 redirect to `state.auth.authorize_url(str(request.url_for("strava_callback")))`.
  - `GET /strava/callback` (name `strava_callback`; query `code`, `state`, `scope`, `error`): on `error` (for example `access_denied`), or when `scope` does not contain `activity:read` (the user unticked activity access on Strava's page), set the banner `Strava access was not given` / `No rides can be fetched until you connect and allow access to your activities.`; else `state.auth.complete(code, oauth_state)` and set the toast `Connected to Strava`, or on `StravaError` the banner `Could not connect to Strava` / `str(error)`. Always 303 redirect to `/`, with `state.source = "strava"`.
  - `POST /strava/fetch` (form `from`, `to` as `YYYY-MM-DD`, `include_commutes`): sets `state.source = "strava"`; inline errors (exact): `Choose a from date.`, `Choose a to date.`, `From date is after to date.`, returned like Task 10's inline errors (`#side` retarget). Not connected → `#main` gets the `NotConnectedError` banner. Busy → as in Task 10. Otherwise start `("fetch", "Fetching from Strava", lambda progress: fetch_rides(state.client, first, last, include, progress))` and respond like `/generate`.
  - On a finished fetch, `GET /status` stores `state.fetch`, sets `state.chosen = None` and `state.view = "rides"`, returns the main content (the ride list), the side (not busy) out-of-band, and the toast `Fetched {len(rides)} rides`.
  - `POST /generate` with `state.source == "strava"`: reads the ticked ride ids from the repeated form field `ride`; none ticked → inline error `Choose at least one ride.` shown above the ride list (respond with `_rides.html` and the headers `HX-Retarget: #main`, `HX-Reswap: innerHTML`); otherwise store `state.chosen`, and the work function writes `streams_to_gpx(ride, streams[ride.id])` to `gpx_file_name(ride)` for each ticked usable ride (copy the rides and streams before starting), then proceeds as in Task 10.
  - `_rides.html` ticks the rides in `state.chosen` when it is set, otherwise every usable ride.
  - Which view `#main` shows when the source changes (`GET /source/{name}` returns `_side.html` and, when the view changes, the main content out-of-band as `<div id="main" hx-swap-oob="innerHTML">…</div>`): `/source/gpx` while `view == "rides"` → `"result"` if a result exists, else `"empty"`. `/source/strava` while `view == "empty"` and a fetch exists → `"rides"`. Otherwise the view is unchanged.
  - In the result view, when `state.source == "strava"`, the "Rides" card shows `{n} rides from Strava` / `{date_range}` and a `Change rides` button (`hx-get="/rides" hx-target="#main" hx-swap="innerHTML"`). `GET /rides` sets `state.view = "rides"` and returns the ride list (404 without a fetch).
  - `banner_for` gains (before the generic rows):

| Error | title | text |
|---|---|---|
| `RateLimitError` with `needed` | `Not enough Strava requests left for {needed} rides` | `Strava allows a limited number of requests per quarter hour and per day, shared with other apps that use the same Strava API application. 10 are kept free for those apps. Try again at {HH:MM}, or choose a shorter period.` |
| `RateLimitError` without `needed` | `Strava's request limit is reached` | `Strava allows a limited number of requests per quarter hour and per day, shared with other apps that use the same Strava API application. Try again at {HH:MM}.` |
| `TooManyRidesError` | `Too many rides` | `str(error)` |
| `NotConnectedError` | `Not connected to Strava` | `{str(error)} Connect again to continue; your dates and options are kept.` (shows the connect button) |
| `StravaError` | `Strava could not be reached` | `str(error)` (retry) |

Templates and behaviour (match `4-strava-fetching.html`, `5-strava-choose-rides.html`, `6-errors.html`):
- Strava artwork: download the official "Connect with Strava" button (orange, `@2x` PNG or SVG) and the "Powered by Strava" logo from https://developers.strava.com/guidelines/ into `src/web/static/strava/`, unchanged. Use the button as the link to `/strava/connect` (alt text `Connect with Strava`) in `#conn` and in the "not connected" banner, and show "Powered by Strava" under the fetch form. If the download is not possible, use a plain link with the text `Connect with Strava`, keep the dashed placeholder style from the sketches for "Powered by Strava", and record it under **Blocked**.
- `_header.html` `#conn`: success badge `Connected to Strava` when connected; otherwise the neutral badge `Strava not connected` and the connect button.
- `_source_strava.html`: when not connected, the text `Connect to Strava to fetch your rides.` and the connect button; when connected, the fetch form (`<form id="fetch-form" hx-post="/strava/fetch" hx-target="#main" hx-swap="innerHTML">`), with the button label `Fetch again` once `state.fetch` exists. The dates last used stay filled in.
- `_banner.html`: when `retry` is `"fetch"`, the `Try again` button resends the fetch form (`hx-post="/strava/fetch" hx-include="#fetch-form" hx-target="#main" hx-swap="innerHTML"`). The `StravaError` row's retry repeats the fetch, since only the fetch job talks to Strava.
- `_status.html` for a fetch: determinate bar with `Fetching ride {done} of {total}` and the ride name on the right; while `total` is `None`, the sliding segment and `Finding rides`.
- `_rides.html`: heading `Rides from Strava` with `route` icon and the count text `{chosen} of {listed} chosen · {km(chosen distance)}`; a grey strip with `Choose all` and `Choose none`; one row per listed ride (sorted by start): checkbox `name="ride" value="{id}" form="wheel-form"`, ticked when usable, disabled when not; a 12 px day swatch; name; `ride_date(local_date)`; a neutral `Commute` badge (`briefcase`) for commutes; for rides without GPS a neutral badge with the sport type shortened (`VirtualRide` → `Virtual`) and `No GPS track` (`map-pin-off`), row muted; on the right `km · metres`. Under the list the small text `The coloured dot is the ride's colour in the wheel. Rides without a GPS track cannot be drawn.` Each row carries `data-date="{local_date}"` and `data-km="{distance}"`.
- The "Make wheel" button label in the options card is `Make wheel from {n} rides` while the Strava ride list is shown.
- `main.js`: when a ride checkbox changes or `Choose all`/`Choose none` is pressed, recompute: the count text, the button label, and the day swatches (walk the ticked rows in order, give each new `data-date` the next of the seven colours `var(--wheel-day-1)` … `var(--wheel-day-7)`, starting again after seven; unticked rows get no colour). Do the same once when the list is inserted. The colours match the generator, which assigns them by date in the same order.

- [ ] **Step 1: Write the failing tests** (import the functions `summary` and `token_response` from `test_web_strava`, never its `TestCase` classes; `setUp` sets the two env variables, calls `reset_state()`, creates `self.session = Mock()` and sets it as `main.state.auth.session` and `main.state.client.session`)

```python
class StravaFlowTests(unittest.TestCase):
    def test_connect_redirects_to_strava_with_callback(self):
        response = self.client.get("/strava/connect", follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        self.assertIn("redirect_uri=http%3A%2F%2Ftestserver%2Fstrava%2Fcallback", response.headers["location"])

    def test_callback_connects_and_shows_toast(self):
        self.client.get("/strava/connect", follow_redirects=False)
        self.session.post.return_value = token_response()
        page = self.client.get(
            f"/strava/callback?code=abc&scope=read,activity:read_all&state={main.state.auth.state}").text
        self.assertIn("Connected to Strava", page)
        self.assertTrue(main.state.auth.connected)

    def test_denied_callback_shows_banner(self):
        page = self.client.get("/strava/callback?error=access_denied&state=x").text
        self.assertIn("Strava access was not given", page)

    def test_callback_without_activity_scope_shows_banner(self):
        self.client.get("/strava/connect", follow_redirects=False)
        self.session.post.return_value = token_response()
        page = self.client.get(f"/strava/callback?code=abc&scope=read&state={main.state.auth.state}").text
        self.assertIn("Strava access was not given", page)
        self.assertFalse(main.state.auth.connected)

    def test_fetch_validates_dates(self):
        self.connect()
        response = self.client.post("/strava/fetch", data={"from": "2026-07-06", "to": "2026-06-28"})
        self.assertIn("From date is after to date.", response.text)

    def test_fetch_lists_rides_then_generates_from_chosen(self):
        self.connect()
        self.session.get.side_effect = [list_page([summary(1, local="2026-06-30T09:00:00Z"),
                                                   summary(2, polyline="", sport_type="VirtualRide")]),
                                        streams_response()]
        self.client.post("/strava/fetch", data={"from": "2026-06-28", "to": "2026-07-06"})
        main.state.jobs.join()
        html = self.client.get("/status").text
        self.assertIn("Fetched 2 rides", html)
        self.assertIn('name="ride" value="1" form="wheel-form" checked', html)
        self.assertIn("No GPS track", html)
        self.client.post("/generate", data={"output": "html", "ride": ["1"]})
        main.state.jobs.join()
        finished = self.client.get("/status").text
        self.assertIn("Wheel ready", finished)
        self.assertIn("Change rides", finished)
        self.assertEqual(main.state.chosen, {1})
        self.assertIn('name="ride" value="1" form="wheel-form" checked', self.client.get("/rides").text)
        self.client.get("/source/gpx")
        self.assertEqual(main.state.view, "result")

    def test_gpx_tab_hides_ride_list(self):
        self.connect()
        main.state.fetch = strava.FetchResult(rides=[strava.ride_from_summary(summary(1))], streams={})
        main.state.view = "rides"
        html = self.client.get("/source/gpx").text
        self.assertIn('hx-swap-oob="innerHTML"', html)
        self.assertIn("Your wheel appears here", html)
        self.assertEqual(main.state.view, "empty")

    def test_generate_without_chosen_rides(self):
        self.connect()
        main.state.source = "strava"
        main.state.fetch = strava.FetchResult(rides=[], streams={})
        response = self.client.post("/generate", data={})
        self.assertIn("Choose at least one ride.", response.text)

    def test_rate_limit_banner_names_the_time(self):
        error = strava.RateLimitError("limit", retry_at=datetime(2026, 7, 6, 14, 15).astimezone(), needed=64)
        banner = main.banner_for(error)
        self.assertEqual(banner["title"], "Not enough Strava requests left for 64 rides")
        self.assertIn("Try again at 14:15", banner["text"])
```

(`connect()` gives `main.state.auth` valid tokens; `list_page` returns a 200 `Mock` with the given JSON and quota headers `"0,0"`/`"100,1000"`; `streams_response` returns a 200 `Mock` with a two-point `latlng`/`time`/`altitude` stream.)

- [ ] **Step 2: Run and see it fail**

Run: `uv run python -m unittest tests.test_web_app -v`
Expected: the new tests FAIL.

- [ ] **Step 3: Implement the routes, `banner_for` rows, templates, artwork and `main.js` additions listed above.**

- [ ] **Step 4: Run the whole suite**

Run: `uv run python -m unittest discover -s tests -v`
Expected: all OK. A real Strava login cannot be tested here: write it under **Not verified**.

- [ ] **Step 5: Commit**

```bash
git add src/web tests/test_web_app.py
git commit -m "Add Strava connect, ride fetch with progress and ride selection"
```

---

### Task 12: Container

**Files:**
- Create: `DOCKERFILE`, `create-container-route-tools.sh` (executable), `src/web/healthcheck.py`, `src/web/uvicorn_log_config.ini`
- Test: `tests/test_web_container.py`

**Interfaces:**
- Consumes: `GET /health` (Task 9).

- [ ] **Step 1: Write the failing tests**

```python
class ContainerFilesTests(unittest.TestCase):
    def test_log_config_is_console_only(self):
        config = configparser.ConfigParser()
        config.read(REPO / "src/web/uvicorn_log_config.ini")
        self.assertEqual(config["handlers"]["keys"], "consoleHandler")

    def test_dockerfile_runs_app_with_healthcheck(self):
        text = (REPO / "DOCKERFILE").read_text()
        for needle in ["FROM python:3.12-slim", "uv sync --locked --no-dev", "web.main:app",
                       "HEALTHCHECK", "web/healthcheck.py", "EXPOSE 8000"]:
            self.assertIn(needle, text)

    def test_create_script_has_no_personal_paths_and_uses_env_file(self):
        text = (REPO / "create-container-route-tools.sh").read_text()
        self.assertIn("--env-file", text)
        self.assertIn("HOST_PORT=8001", text)
        self.assertNotIn("/home/", text)
        self.assertTrue(os.access(REPO / "create-container-route-tools.sh", os.X_OK))

    def test_healthcheck_reports_unreachable_server(self):
        result = subprocess.run([sys.executable, str(REPO / "src/web/healthcheck.py")],
                                capture_output=True, text=True, env={**os.environ, "HEALTH_URL": "http://127.0.0.1:9/health"})
        self.assertEqual(result.returncode, 1)
```

- [ ] **Step 2: Run and see it fail**

Run: `uv run python -m unittest tests.test_web_container -v`
Expected: FAIL (files missing).

- [ ] **Step 3: Write the files**

`src/web/uvicorn_log_config.ini`: loggers `root` at `INFO`, one `consoleHandler` (`StreamHandler`, `sys.stdout`), formatter `%(asctime)s - %(levelname)s - %(message)s` with `datefmt=%Y-%m-%d %H:%M:%S`. No file handler.

`src/web/healthcheck.py`: reads `HEALTH_URL` from the environment (default `http://127.0.0.1:8000/health`), GETs it with `urllib.request` and a 4 s timeout, prints the response and exits 0; on any error prints `Health endpoint not reachable: <error>` and exits 1. Module docstring: health check run by Docker; exit code 0 is healthy, 1 unhealthy.

`DOCKERFILE`:

```dockerfile
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.12.5 /uv /usr/local/bin/uv

# Newer slim images leave out tzdata; without it TZ is ignored and the clock stays UTC.
RUN apt-get update && apt-get install -y --no-install-recommends tzdata && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache
ENV PATH="/app/.venv/bin:$PATH" \
    MPLBACKEND=Agg \
    MPLCONFIGDIR=/tmp/matplotlib

COPY src /app/src
WORKDIR /app/src

EXPOSE 8000
CMD ["uvicorn", "web.main:app", "--host", "0.0.0.0", "--port", "8000", "--log-config", "web/uvicorn_log_config.ini"]
HEALTHCHECK --interval=600s --timeout=5s --retries=3 CMD ["python", "web/healthcheck.py"]
```

`create-container-route-tools.sh`:

```bash
#!/bin/bash
# Builds the image and (re)starts the Route Tools container. Needs a .env file next to this script.
set -o xtrace

HOST_PORT=8001
TIMEZONE=UTC
NAME=route-tools

cd "$(dirname "$0")"
docker container stop "$NAME"
docker container rm "$NAME"
docker image rm "$NAME"

docker build -t "$NAME" -f DOCKERFILE .

docker run -d \
  --name="$NAME" \
  --env-file .env \
  -e TZ="$TIMEZONE" \
  --restart unless-stopped \
  -p "$HOST_PORT":8000 \
  "$NAME"
```

Make it executable: `chmod +x create-container-route-tools.sh` (and `git update-index --chmod=+x` if needed).

- [ ] **Step 4: Run the tests; build the image if Docker exists**

Run: `uv run python -m unittest discover -s tests -v` → all OK.
If `docker` is available: copy `.env.example` to `.env` (empty values are fine), run `./create-container-route-tools.sh`, then check `curl http://localhost:8001/health` → `{"status":"ok"}`, `docker exec route-tools date` shows the configured time zone, and the CLI works inside: `docker exec route-tools python generate-wheel.py --help`. Delete `.env` afterwards if you created it. If Docker is not available, write the whole step under **Not verified**.

- [ ] **Step 5: Commit**

```bash
git add DOCKERFILE create-container-route-tools.sh src/web/healthcheck.py src/web/uvicorn_log_config.ini tests/test_web_container.py
git commit -m "Add Dockerfile, container script, health check and log config"
```

---

### Task 13: README

**Files:**
- Modify: `README.md`
- Test: `tests/test_web_container.py` (add one test)

Keep every existing section and its text. Add and adjust only this:

1. Under the title, one sentence that the wheel can be made from the command line or from a small web app that runs in Docker and can fetch rides from Strava.
2. **Prerequisites:** keep the pip line for the CLI; add that with uv, `uv sync` installs everything, including the web app.
3. New section **Web app** (after "Run script" and its subsections): what it does (GPX upload or Strava, every CLI option, PNG or interactive pages, totals, downloads; nothing is stored, everything is gone after a restart); running it locally (`uv sync`; `cp .env.example .env` once, empty values are fine without Strava; then `cd src && uv run --env-file ../.env uvicorn web.main:app --log-config web/uvicorn_log_config.ini`, open http://localhost:8000).
4. New section **Strava API app**: create or reuse an API application at https://www.strava.com/settings/api; set "Authorization Callback Domain" to the host name you open the app on (for example `localhost`, or your server's name if you open `http://myserver:8001`); `localhost` always works; put Client ID and Client Secret in `.env` (copy `.env.example`); after each restart press "Connect with Strava" once; tokens stay in memory only. Several apps can share one Strava API application, and then they share its request limit (by default 100 read requests per 15 minutes and 1,000 per day); the web app keeps 10 requests free and fetches at most 85 rides at a time. Only rides are fetched, of every cycling type; commutes only when "Include commutes" is ticked.
5. New section **Docker**: copy `.env.example` to `.env` and fill it in; adjust `HOST_PORT` and `TIMEZONE` at the top of `create-container-route-tools.sh` (set `TIMEZONE` to your own, for example `Europe/Oslo`, so the from and to dates match your local days); run it; open `http://<host>:8001`; logs with `docker logs route-tools`; the CLI inside the container with `docker exec route-tools python generate-wheel.py ...` (GPX files must be inside the container, for example with `docker cp`).
6. **Publish on GitHub Pages:** add that interactive pages downloaded from the web app keep their names (`activity_wheel.html`, `activity_wheel_day.html`) and go into `docs/` the same way.
7. **How to use with Strava Data:** add a first line that the web app can fetch rides directly (see "Strava API app"); the export steps stay as the alternative.

- [ ] **Step 1: Write the failing test**

```python
    def test_readme_documents_web_app_strava_and_docker(self):
        text = (REPO / "README.md").read_text()
        for heading in ["## Web app", "## Strava API app", "## Docker"]:
            self.assertIn(heading, text)
        self.assertIn("create-container-route-tools.sh", text)
        self.assertIn("Authorization Callback Domain", text)
        self.assertIn("python src\\generate-wheel.py", text)
```

- [ ] **Step 2: Run and see it fail**

Run: `uv run python -m unittest tests.test_web_container -v`
Expected: the new test FAILS.

- [ ] **Step 3: Edit `README.md` as listed.** Keep the existing style (headings, `~~~` code fences).

- [ ] **Step 4: Run and see it pass**

Run: `uv run python -m unittest discover -s tests -v`
Expected: all OK.

- [ ] **Step 5: Commit**

```bash
git add README.md tests/test_web_container.py
git commit -m "Document the web app, Strava setup and Docker in the README"
```

---

### Task 14: Final checks and handover for review

**Files:**
- Modify: `docs/superpowers/plans/2026-11-28-web-container-progress.md`

- [ ] **Step 1: Run every check and record the output in the log**

```bash
uv run python -m unittest discover -s tests -v
git diff main --stat -- src/generate-wheel.py src/templates tests/test_interactive_wheel.py tests/test_transit.py tests/test_wheel_layout.py
git grep -nE "STRAVA_CLIENT_SECRET=.+|client_secret\": \"[^\"]{8,}"
git grep -n "/home/" -- ':!docs/superpowers' ':!tests/test_web_container.py'
uv run python src/generate-wheel.py --help
```

Expected: all tests OK; the diff prints nothing; both greps print nothing (test values such as `"secret"` are fine; the excluded files mention `/home/` only as a pattern); `--help` prints the CLI usage unchanged.

- [ ] **Step 2: Walk through the app by hand** (if you can run a browser): GPX upload → PNG; same files → interactive pages with white and transparent backgrounds; an invalid option; a non-GPX file; the page at about 400 px width. Compare each screen with its sketch. Record what you checked and what differs.

- [ ] **Step 3: Complete the log**: a final section **Ready for review** with: the commit list (`git log --oneline main..web-container`), the test count, every item under **Not verified** (at least: a real Strava login, fetch and rate-limit behaviour; Docker build and health check on the owner's host; that other apps sharing the Strava API application still sync afterwards), every **Blocked** question, and every deviation from the plan.

- [ ] **Step 4: Commit and stop**

```bash
git add docs/superpowers/plans/2026-11-28-web-container-progress.md
git commit -m "Progress log: ready for review"
```

Do not push or merge. Claude reviews the branch next.
