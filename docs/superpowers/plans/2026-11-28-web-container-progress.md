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
- Commit: `Add project dependencies and web package skeleton` — the commit that adds this log, so its own hash is recorded in the next log update (see Decisions).
- Files: created `pyproject.toml`, `uv.lock`, `.env.example`, `src/web/__init__.py`, this log; changed `.gitignore`.
- Tests: `uv run python -m unittest discover -s tests -v` → 21 tests, OK.
- Decisions: the per-task log format asks for the task's own commit hash, which cannot be inside the commit that creates the log without rewriting history; recorded the subject here and the hash is filled in at the next update. Left uv's resolved lower bounds (for example `numpy>=2.4.6`) rather than pinning exact versions; `uv.lock` is the source of truth.
- Deviations: none from the plan's files or commands.
- Open: none.
