# CONTEXT.md

Domain terms, architecture boundaries and invariants for **project-name**.

## Purpose
_Describe the project purpose, scope and constraints._

## Key Terms and Invariants
- Add terms here during Stage 1 (Grill).

## Stack & Approved Dependencies
- Language/runtime: Python 3.14 (`.python-version`, `pyproject.toml`).
- Package manager/build backend: `uv` with `uv.lock`; `uv_build`.
- Approved runtime dependencies: none (`dependencies = []`).
- Approved dev dependencies: `pytest`, `ruff` (`pyproject.toml` `[dependency-groups].dev`).
- Unlisted dependencies require human approval before adding or swapping.

## Repo Map
- Project code: `src/project_name/` (console entry point `project_name:main` in `pyproject.toml`).
- Cockpit tooling: `tools/` (`tools/safety.py`, `tools/__init__.py`).
- Tests: `tests/` (`tests/test_safety.py`, `tests/test_smoke.py`).
- Orchestration: `scripts/task.ps1`; task launcher `justfile` (`task`, `init-handoff`, placeholder `verify`).
- Docs: `docs/adr/` (design decisions), `docs/specs/` (spec template), `docs/plans/` (plan template), `docs/TESTING.md`.
- Templates/prompts: `.github/ISSUE_TEMPLATE/issue-spec.md`, `HANDOFF.example.md`, `prompts/gated-run.md`.

## Module / Layer Pattern
- Orchestration/I/O layer: `scripts/task.ps1` reads issue data, builds JSON for the safety CLI, manages worktrees, ports, `.env`, state and agent launch.
- Cockpit business logic: `tools/safety.py` keeps pure classification (`downgrade_reasons`, pattern matching) separate from I/O (`main`, stdin/file reading, JSON validation and printing).
- Project code: `src/project_name/` is the placeholder application package; keep future business logic separate from I/O.
- Tests verify behaviour at module/CLI boundaries (`tests/test_safety.py`) plus a smoke check (`tests/test_smoke.py`).

## Named Reference Slice (Temporary)
- **Status:** temporary cockpit slice; replace with a real project feature when available.
- **Tool:** `tools/safety.py`.
- **Input contract:** JSON object via stdin (or optional file path argument) with required `title` (string), `body` (string), and `labels` (array of strings or `{"name": ...}` objects).
- **Output contract:** exit `0` and a JSON array of matching downgrade category strings (`[]` when clean); invalid or missing structure exits `1` with an error on stderr.
- **Tests:** `tests/test_safety.py` covers clean input, malformed payloads, safety/autonomy checkboxes, each category, plain-English triggers, multiple matches and fail-closed mode resolution.
- **Caller:** `scripts/task.ps1` builds issue JSON and runs `uv run --project $ProjectRoot python -m tools.safety` in Auto mode; non-zero/empty/unparseable output or any reason forces `gated`.

## Architecture Boundaries
- Cockpit tooling lives in `tools/`; project code lives in `src/`.
- Orchestration lives in `scripts/`; tests live in `tests/`; guidance lives in `CONTEXT.md` and `docs/`.
- Allowed imports: `tools/` and `src/` may import the Python standard library and approved dependencies; tests may import `tools.*` and `src.*`.
- Forbidden imports: `src/` must not import `tools.*` or `scripts/`; `tools/` must not import `src/`; do not import undeclared third-party packages.

## Invariants & Deny Behavior
- Auto mode fails closed to Gated if issue lookup is skipped/fails, the classifier errors or returns empty/unparseable/non-list output, or returns any downgrade reason (`scripts/task.ps1`, `tests/test_safety.py`).
- OpenCode never runs Auto; Auto requests from OpenCode resolve to `gated`.
- Protected changes (auth/session/crypto, secrets/credentials, data deletion/database, dependencies, CI/workflows/repository config) downgrade to Gated and require human approval.
- Unauthorized access returns "not found" where appropriate instead of revealing resource existence.
- Agents never approve each other's permission prompts; never push, force-push or delete branches without explicit human approval; agents never merge to `main`.
- Do not modify existing tests outside task scope without stopping and asking.

## Exact Commands
- **Setup:** `uv sync --locked`
- **Dev run:** `uv run project-name`
- **Targeted test:** `uv run pytest tests/test_safety.py`
- **Full test suite:** `uv run pytest`
- **`just verify`:** not configured; exits `1` (`justfile` placeholder)
- **Lint:** `uv run ruff check .`
- **Format:** `uv run ruff format --check .` (write: `uv run ruff format .`)
- **Build:** `uv build`
- **Safety CLI:** `uv run python -m tools.safety` (JSON on stdin)
