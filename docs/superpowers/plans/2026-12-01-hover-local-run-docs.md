# Hover states, local run script and run docs — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans (or superpowers:subagent-driven-development) to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Three follow-ups from the owner's test of the web app: a hand cursor and hover state on everything clickable (mouse only), a script that runs the web app without Docker, and a README that covers all three ways to run.

**Architecture:** CSS only for the hover work (`src/web/static/app.css`), one new shell script at the repo root next to `create-container-route-tools.sh`, one error text in `src/web/main.py`, and doc changes in `README.md`, `CLAUDE.md` and `design/route-tools/README.md`. No new Python modules, no new dependencies.

**Tech Stack:** FastAPI, Jinja2, htmx, plain CSS, bash, uv, `unittest`.

**Spec:** this plan; the owner's requests and decisions are under "Owner's decisions" below. Background: `docs/superpowers/specs/2026-11-28-web-container-design.md`.

## Owner's decisions

1. Hand cursor (`cursor:pointer`) plus a hover effect on every clickable element. Desktop only: touch screens must not get a hover state that sticks after a tap. Do not change the buttons' normal look (size, colour, border, radius); only add the hover state.
2. Add `run-web-app.sh` to run the web app with uv, reading the `.env` that already sits in the repo root (git-ignored).
3. README: keep the existing pip and PowerShell examples for the command-line tool; add a short uv variant next to them. Make the three ways to run clear: command line, web app on your computer, web app in Docker.

## Global Constraints

- Read `CLAUDE.md` first; its rules apply to every task.
- Do not change `src/generate-wheel.py`, `src/templates/`, `tests/test_interactive_wheel.py`, `tests/test_transit.py`, `tests/test_wheel_layout.py`.
- Do not change `src/web/static/tokens.css` or `design/route-tools/tokens.css` (a test checks they are identical). Use existing tokens only: `--accent`, `--accent-tint`, `--ink`, `--surface`, `--surface-raised`.
- All app CSS goes in `src/web/static/app.css`. Match its style: one rule per line, no spaces after `:` or `,` in rules, the media-block format of the existing `@media (prefers-reduced-motion: reduce){ … }`.
- Never commit secrets, `.env`, personal paths (`/home/...`), host names or names of the owner's other projects.
- The Strava artwork (`.strava-connect`, `.powered-logo`) is never changed, including on hover.
- Tests: `uv run python -m unittest discover -s tests -v`. Currently 118 tests, all OK; every task ends with all tests OK.
- When running the CLI to check anything, pass `--output` to a temp path; the default writes into `docs/` and overwrites the published examples.
- Commit after each task on branch `web-container`. Do not push or merge.

## Review Focus

1. Tap on a phone (or Chrome DevTools device mode with touch): no tint or colour change stays on a tab, option, button or ride row after the tap. Covered by Task 1's test that every new `:hover` sits inside `@media (hover: hover) and (pointer: fine)`.
2. While a job runs, disabled buttons and tabs show no hand cursor and no hover change. Covered by Task 1's `cursor:default` assertions and the `:not([disabled])` selectors.
3. Ride rows without a GPS track (`label.li.off`, input disabled) are not clickable and must not look clickable. Covered by Task 1.
4. `run-web-app.sh` started from another folder (`~/code/route-tools/run-web-app.sh`) still finds `src/` and `.env`. Covered by `cd "$(dirname "$0")/src"` and Task 2's test.
5. A user running the app outside Docker hits an error: the banner must not send them to `docker logs`. Covered by Task 2's banner test.

---

### Task 1: Hand cursor and hover state on clickable elements

**Files:**
- Modify: `src/web/static/app.css` (add rules just before the existing `@media (prefers-reduced-motion: reduce)` block at the end)
- Modify: `design/route-tools/README.md` (one sentence, see Step 5)
- Test: `tests/test_web_app.py` (add next to `test_segmented_controls_highlight_the_checked_option`, around line 279)

**Interfaces:** none consumed or produced.

The clickable elements, from the templates in `src/web/templates/`:

| Element | Selector | Hover effect |
|---|---|---|
| Buttons and button-styled links/labels (Make wheel, Fetch rides, Download …, Choose files, Change files, Try again, banner close) | `.btn` | secondary: `background:var(--surface-raised)`; primary: accent darkened, see below |
| Choose all / Choose none | `.link-btn` (also `.btn`) | `background:transparent;text-decoration:underline` |
| Source tabs (GPX files / Strava) | `.tab` | unselected only: `color:var(--ink);background:var(--accent-tint)` |
| Segmented options (PNG/Interactive, Dark/White/Transparent, light/dark theme) | `.seg label` | unchecked only: `background:var(--accent-tint)` |
| Ride rows in the Strava list | `label.li` | not `.off`: `background:var(--accent-tint)` widened 8 px each side with `box-shadow:-8px 0 0 var(--accent-tint),8px 0 0 var(--accent-tint)` so the tint does not touch the checkbox and numbers, with no layout change |
| Checkbox labels (Include commutes, Also between rides …) | `.check` | `color:var(--accent)` |
| Train or ferry fold-out | `summary` (already `cursor:pointer`) | `color:var(--accent)` |
| GPX drop zone (its file input already has `cursor:pointer`) | `.drop` | `border-color:var(--accent);background:var(--accent-tint)` |
| Toast close | `.toast .x` | `background:color-mix(in srgb,var(--surface) 15%,transparent)` |
| Map scale slider | `.range` | cursor only |
| Connect with Strava | `a` around `.strava-connect` | browser's own hand cursor for links; **no** hover effect (Strava artwork) |

Primary button hover: `background:color-mix(in srgb,var(--accent) 85%,var(--ink));border-color:color-mix(in srgb,var(--accent) 85%,var(--ink))`.

- [ ] **Step 1: Write the failing test** in `tests/test_web_app.py` (the class that holds `test_segmented_controls_highlight_the_checked_option`; `re` and `REPO` are already imported there):

```python
def test_clickable_elements_show_hand_cursor_and_hover_only_with_a_mouse(self):
    css = (REPO / "src/web/static/app.css").read_text()

    def selectors_with(declaration):
        rules = re.findall(r"([^{}]+)\{[^}]*" + re.escape(declaration), css)
        return {s.strip() for rule in rules for s in rule.split(",")}

    pointer = selectors_with("cursor:pointer")
    for selector in [".btn", ".tab", ".seg label", "label.li", ".check", ".toast .x", ".range", "summary"]:
        self.assertIn(selector, pointer)
    not_clickable = selectors_with("cursor:default")
    for selector in [".btn[disabled]", ".tab[disabled]", "label.li.off"]:
        self.assertIn(selector, not_clickable)

    start = css.index("@media (hover: hover) and (pointer: fine){")
    end = css.index("\n}", start)
    inside, outside = css[start:end], css[:start] + css[end:]
    for selector in [".btn:not([disabled]):hover", ".btn.primary:not([disabled]):hover",
                     ".tab:not(.on):not([disabled]):hover", "label.li:not(.off):hover",
                     ".seg label:not(:has(input:checked)):hover", ".drop:hover"]:
        self.assertIn(selector, inside)
    self.assertEqual(outside.count(":hover"), 1)  # only the existing toast countdown pause
    self.assertNotIn("strava", inside)
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run python -m unittest tests.test_web_app -v 2>&1 | grep -A3 hand_cursor`
Expected: FAIL (`'.btn' not found` or `substring not found`).

- [ ] **Step 3: Add the CSS** to `src/web/static/app.css`, before the reduced-motion block:
  - One unconditional rule with `cursor:pointer` for `.btn,.tab,.seg label,label.li,.check,.toast .x,.range` (`summary` already has it).
  - One unconditional rule with `cursor:default` for `.btn[disabled],.tab[disabled],label.li.off`.
  - One `@media (hover: hover) and (pointer: fine){ … }` block holding every hover rule from the table above, one rule per line, two-space indent, closing `}` on its own line. Order inside: `.btn`, `.btn.primary`, `.link-btn`, `.tab`, `.seg label`, `label.li`, `.check`, `summary`, `.drop`, `.toast .x`, so later rules win over `.btn` for `.link-btn`.
  - No transitions, no changes to existing rules.

- [ ] **Step 4: Run the tests**

Run: `uv run python -m unittest discover -s tests -v 2>&1 | tail -3`
Expected: `Ran 119 tests` … `OK`.

- [ ] **Step 5: Record the rule in the design profile.** In `design/route-tools/README.md`, after the sentence "Anything tapped is at least `touch-target` (44 px); text fields are 44 px tall." add:

> With a mouse, everything clickable shows the hand cursor and a hover state: secondary buttons turn `surface-raised`, the primary button a shade darker, unselected tabs, options and ride rows `accent-tint`, text-only controls `accent` or underlined. Disabled controls keep the normal cursor and no hover. Touch screens get no hover state. The Strava artwork has none.

- [ ] **Step 6: Check in a browser.** Start the app (`cd src && uv run --env-file ../.env.example uvicorn web.main:app --port 8765 --log-config web/uvicorn_log_config.ini`), open http://localhost:8765 in Chrome and hover each element in the table on the GPX tab and the Strava tab (the Strava tab shows the connect button only without real keys). Check: hand cursor, the hover state, nothing moves or changes size, the normal look is unchanged. Then switch DevTools to device mode with touch (e.g. 400 px wide), tap a tab and an option: no tint stays after the tap. Ride rows can only be seen after a real Strava fetch; add that to **Not verified** in the progress log if it cannot be done.

- [ ] **Step 7: Commit**

```bash
git add src/web/static/app.css tests/test_web_app.py design/route-tools/README.md
git commit -m "Show a hand cursor and hover state on clickable elements"
```

---

### Task 2: Run the web app without Docker

**Files:**
- Create: `run-web-app.sh` (repo root, executable)
- Modify: `src/web/main.py:204` (banner text)
- Modify: `CLAUDE.md` (the "Web app, locally" line under Commands)
- Test: `tests/test_web_container.py`, `tests/test_web_app.py:273`

**Interfaces:**
- Produces: `./run-web-app.sh [uvicorn options]` — Task 3 documents it.

- [ ] **Step 1: Write the failing tests.**

In `tests/test_web_container.py`, class `ContainerFilesTests`:

```python
def test_run_script_starts_the_app_with_uv_and_the_env_file(self):
    path = REPO / "run-web-app.sh"
    text = path.read_text()
    self.assertTrue(os.access(path, os.X_OK))
    for needle in ['cd "$(dirname "$0")/src"', "uv run --env-file ../.env uvicorn web.main:app",
                   "--log-config web/uvicorn_log_config.ini", '"$@"']:
        self.assertIn(needle, text)
    self.assertNotIn("/home/", text)
    self.assertEqual(subprocess.run(["bash", "-n", str(path)]).returncode, 0)
```

In `tests/test_web_app.py`, change the expected text in the existing assertion at line 273 to:

```python
"The wheel could not be made. The details are in the app's log."
```

- [ ] **Step 2: Run them to see both fail**

Run: `uv run python -m unittest tests.test_web_container tests.test_web_app 2>&1 | tail -5`
Expected: 2 failures (missing `run-web-app.sh`; old banner text).

- [ ] **Step 3: Create `run-web-app.sh`** with exactly this content, then `chmod +x run-web-app.sh`:

```bash
#!/bin/bash
# Runs the web app without Docker on http://localhost:8000. Needs uv and a .env file next to this script.
# Extra options go to uvicorn, for example --host 0.0.0.0, --port 8010 or --reload.
cd "$(dirname "$0")/src" || exit 1
exec uv run --env-file ../.env uvicorn web.main:app --log-config web/uvicorn_log_config.ini "$@"
```

`uv run` installs the dependencies on first use, so no `uv sync` step is needed. A missing `.env` makes uv stop with "No environment file found"; that message is enough.

- [ ] **Step 4: Change the banner text** in `src/web/main.py:204` to `"The wheel could not be made. The details are in the app's log."` (the README says where the log is for each way of running).

- [ ] **Step 5: Update `CLAUDE.md`.** Replace the "Web app, locally" bullet under Commands with:

> - Web app, locally: `cp .env.example .env` once (empty values are fine without Strava), then `./run-web-app.sh --reload` and open http://localhost:8000. The script stops with an error if `.env` is missing.

- [ ] **Step 6: Run the tests**

Run: `uv run python -m unittest discover -s tests -v 2>&1 | tail -3`
Expected: `Ran 120 tests` … `OK`.

- [ ] **Step 7: Run the script for real**, from outside the repo so the `cd` is exercised. If there is no `.env`, copy `.env.example` to `.env` for the check and delete it afterwards; never overwrite an existing `.env`.

```bash
cd /tmp && /path/to/route-tools/run-web-app.sh --port 8765 &
sleep 5; curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8765/health; kill %1
```

Expected: `200`, and the log lines in the terminal show `Uvicorn running on http://127.0.0.1:8765`.

- [ ] **Step 8: Commit**

```bash
git add run-web-app.sh src/web/main.py tests/test_web_container.py tests/test_web_app.py CLAUDE.md
git commit -m "Add run-web-app.sh to run the web app without Docker"
```

---

### Task 3: README covers the three ways to run

**Files:**
- Modify: `README.md`
- Test: `tests/test_web_container.py` (`test_readme_documents_web_app_strava_and_docker`)

**Interfaces:**
- Consumes: `./run-web-app.sh` from Task 2.

- [ ] **Step 1: Write the failing test.** Add to the end of `test_readme_documents_web_app_strava_and_docker`:

```python
self.assertIn("## Ways to run", text)
for needle in ["./run-web-app.sh", "--host 0.0.0.0", "uv run python src/generate-wheel.py",
               "uv run --env-file ..\\.env uvicorn web.main:app", "### Set up .env",
               "STRAVA_CLIENT_ID=", "STRAVA_CLIENT_SECRET=", "activity:read_all",
               "restart it after a change"]:
    self.assertIn(needle, text)
self.assertNotIn("cd src && uv run", text)
```

The existing assertion for `python src\\generate-wheel.py` stays: the PowerShell examples are kept.

- [ ] **Step 2: Run it to see it fail**

Run: `uv run python -m unittest tests.test_web_container -v 2>&1 | tail -5`
Expected: FAIL on `'## Ways to run' not found`.

- [ ] **Step 3: Edit `README.md`.** Keep everything not named here as it is.
  1. After the paragraph "The wheel can be made from the command line or from a small web app …", add a `## Ways to run` section with three bullets, each linking to its section:
     - **Command line**: `generate-wheel.py` reads a GPX folder and writes the PNG or the interactive pages. Python with pip, or uv. → [Run script](#run-script)
     - **Web app on your computer**: `./run-web-app.sh`, open http://localhost:8000. Needs uv and a `.env` file. → [Web app](#web-app)
     - **Web app in Docker**: `./create-container-route-tools.sh`, open `http://<host>:8006`. Needs Docker and a `.env` file. → [Docker](#docker)
     One sentence under the list: both web app ways read the same `.env` (copy `.env.example`); the command line needs no `.env`.
  2. Under **Run script**, after the first PowerShell example, add: "With uv, from the repository folder:" and a `~~~bash` block with `uv run python src/generate-wheel.py "path/to/gpx_tracks"`, then the sentence "Every option below works the same way after `uv run python src/generate-wheel.py`." Leave all other CLI examples, the pip line and **Prerequisites** unchanged.
  3. Under **Web app**, replace "Run it locally:" and its code block and the sentence after it with a `### On your computer` subsection:
     - `cp .env.example .env` once (the empty values are fine as long as you do not use Strava), then `./run-web-app.sh`, and open http://localhost:8000. `uv` installs the dependencies on the first run. Stop it with Ctrl+C. The log, including error details, is in that terminal.
     - Options go to uvicorn: `./run-web-app.sh --port 8010` for another port; `./run-web-app.sh --host 0.0.0.0` to open it from other devices on your network at `http://<this computer's name>:8000` (then use that name as the Strava callback domain, see below).
     - On Windows, where the script does not run, use from the repository folder: `cd src` then `uv run --env-file ..\.env uvicorn web.main:app --log-config web/uvicorn_log_config.ini`, in a `~~~powershell` block.
     - Then a short sentence: "To run it on a server instead, see **Docker**."
  4. Under **Strava API app**, after the sentence that ends "`localhost` always works.", add: "The callback domain has no port, so `localhost` covers both the app on your computer (port 8000) and a container on the same computer (port 8006)."
     Then, in the same section, replace "Put the Client ID and Client Secret in `.env` (copy `.env.example`), and press **Connect with Strava** once after each restart. The tokens stay in memory only." with a `### Set up .env` subsection:
     - "Copy `.env.example` to `.env` in the repository folder and fill in the Client ID and Client Secret from the API application page:" followed by a `~~~bash` block with exactly these lines:

       ```
       STRAVA_CLIENT_ID=12345
       STRAVA_CLIENT_SECRET=your-client-secret
       # TZ=Europe/Oslo
       ```

     - "`TZ` is only needed in Docker; see **Docker**. `.env` is git-ignored, so the secret stays on your computer."
     - "The app reads `.env` when it starts: restart it after a change (`Ctrl+C` and `./run-web-app.sh` again, or `./create-container-route-tools.sh`)."
     - "Without the two Strava values the app still works with GPX files; the Strava tab then says \"Strava is not set up\"." (This matches `src/web/templates/_source_strava.html:4`.)
     - "Press **Connect with Strava** once after each start. The app asks Strava for `activity:read_all`, read access to all your activities, so private rides are included. The tokens stay in memory only."
  5. Under **Docker**, after "Logs are in `docker logs route-tools`." nothing changes; check the section still matches `create-container-route-tools.sh` (port 8006, `.env`, `TZ`).
  6. Read the whole README once more and fix any other sentence that is now wrong about how to run, install or find logs. List each such change in the progress log.

- [ ] **Step 4: Run the tests**

Run: `uv run python -m unittest discover -s tests -v 2>&1 | tail -3`
Expected: `Ran 120 tests` … `OK`.

- [ ] **Step 5: Check the documented commands.** Run `uv run python src/generate-wheel.py --help` (exit 0) and `./run-web-app.sh --port 8765` with a `/health` probe as in Task 2, Step 7. Check that the three anchor links in **Ways to run** match GitHub's heading anchors (`#run-script`, `#web-app`, `#docker`).

- [ ] **Step 6: Commit**

```bash
git add README.md tests/test_web_container.py
git commit -m "README: the three ways to run, with uv and run-web-app.sh"
```

---

### Task 4: Progress log

- [ ] **Step 1:** In `docs/superpowers/plans/2026-11-28-web-container-progress.md`, update **Current status** (date 2026-12-01 → the day of the work; test count; "owner follow-ups 2 done: hover, run script, README"; next step: owner checks the hover states and `./run-web-app.sh`, then merge when the owner says so). Add a section `## Owner follow-ups 2: hover, local run, run docs` at the end, at most 15 lines: what was done, the three commit hashes, test results, deviations from this plan and why, README sentences changed in Task 3 Step 3.6, open questions. Add anything not checked (e.g. ride-row hover without a real Strava fetch) to **Not verified**.

- [ ] **Step 2: Commit**

```bash
git add docs/superpowers/plans/2026-11-28-web-container-progress.md
git commit -m "Progress log: hover, run script and run docs"
```
