# CLAUDE.md

Guidance for AI coding agents (Claude Code or any other) working in this repository. Read it fully before changing anything.

## Project

Route Tools makes an "activity wheel": an infographic of a multi-day ride with each ride's elevation profile around the rim and the routes on an OpenStreetMap in the centre.

- `src/generate-wheel.py` is the generator and command-line tool. It reads a folder of `.gpx` files and writes a PNG, or two linked interactive HTML pages built from `src/templates/`.
- `src/web/` is a single-user web app (FastAPI, Jinja2, htmx) that wraps the generator. It takes GPX uploads or fetches rides from Strava, and runs in one Docker container. It is built by the plan under "Read first"; until that is done, parts of it do not exist yet.
- `docs/` is published with GitHub Pages and holds example output.
- `design/route-tools/` is the design profile (`README.md`, `tokens.json`, `tokens.css`) and the approved sketches (`sketches/*.html`).

## Read first

1. This file.
2. `docs/superpowers/specs/2026-11-28-web-container-design.md`, the approved design.
3. `docs/superpowers/plans/2026-11-28-web-container.md`, the implementation plan, and its progress log `docs/superpowers/plans/2026-11-28-web-container-progress.md` (created in the plan's Task 1).
4. `design/route-tools/README.md` and the sketches, before any UI work.

## Commands

- Install: `uv sync` (creates `.venv` from `uv.lock`). Add packages with `uv add`; never edit `uv.lock` by hand.
- Tests: `uv run python -m unittest discover -s tests -v`
- CLI: `uv run python src/generate-wheel.py path/to/gpx_folder [--interactive] [options]`
- Web app, locally: `cp .env.example .env` once (empty values are fine without Strava), then `cd src && uv run --env-file ../.env uvicorn web.main:app --reload --log-config web/uvicorn_log_config.ini` and open http://localhost:8000. `uv run --env-file` stops with an error if `.env` is missing.
- Container: `./create-container-route-tools.sh` (needs Docker and a `.env` file; see README).

## Rules for this repository

- Do not change `src/generate-wheel.py`, `src/templates/` or the existing tests (`tests/test_interactive_wheel.py`, `tests/test_transit.py`, `tests/test_wheel_layout.py`) unless the owner asks. The web app loads the generator with `importlib`, the same way the tests do.
- The CLI must keep working exactly as documented in the README, inside and outside the container.
- The repository is public. Never commit secrets, tokens, personal paths, hostnames or names of the owner's other projects. Secrets live in `.env`, which is git-ignored; `.env.example` shows the variable names only.
- Nothing is persisted: no database, no token file, no log file, no stored uploads. Tokens, uploads, fetched rides and the latest result live in memory and disappear on restart.
- Tests use the standard library `unittest`. Strava, OpenStreetMap and any other network call are mocked in tests.
- UI text is English and follows `design/route-tools/README.md` (sentence case, dates with the year, the given icons and colours).
- All app CSS goes in `src/web/static/app.css` (tokens in `src/web/static/tokens.css`); all app JavaScript goes in `src/web/static/main.js`.
- No inline code comments unless the logic is truly not obvious; explain such logic in the docstring.

## Communication

- Be concise. Short sentences, no filler, no restating what is written here.
- Progress updates are one or two sentences.
- Handover notes go in the progress log, at most 15 lines per task: what was done, the commit, test results, deviations from the plan and why, open questions.

## Working rules

Adapted from the guidelines at https://github.com/multica-ai/andrej-karpathy-skills/blob/main/CLAUDE.md, written in our own words.

1. **Think before you code.** Say what you assume. If a requirement can be read in more than one way, or something is unclear, stop and ask instead of guessing. If you see a simpler way, say so.
2. **Keep it simple.** Write the least code that does what was asked. No extra features, no abstractions for code used once, no options nobody asked for, no handling of cases that cannot happen.
3. **Change only what you must.** Do not tidy, reformat or refactor code next to your change. Match the existing style. Remove only what your own change made unused; mention other dead code instead of deleting it.
4. **Work towards a check you can run.** Turn each task into something verifiable, usually a test that fails first and passes after. Run the check, and do not call a task done until it passes.
