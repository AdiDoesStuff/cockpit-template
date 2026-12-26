# Bootstrap: One-Time Setup for a New Repo from `cockpit-template`

This is a one-time setup prompt for a repository newly created from `cockpit-template`.

Read `AGENTS.md`, `CONTEXT.md`, `scripts/task.ps1`, `prompts/gated-run.md`, `.github/workflows/` and `justfile` first. Work on a new setup branch. Ask the questions in Step 1, then show a plan and wait for human approval before changing anything.

## 1. Ask first
Ask the human for:
- the project's purpose and scope,
- the target stack and runtime/tooling, and
- required and optional dependencies.

Do not assume answers or scaffold a stack before approval.

## 2. Set up the project stack
- Set up the chosen stack (`uv` if Python).
- Replace placeholder package names and sample code in `src/` with the new project's structure.
- Add only dependencies the human approved.

## 3. Fill the contract and rewrite the README
- Fill in `CONTEXT.md` from the human's answers and the real files.
- Replace the temporary `tools/safety.py` Named Reference Slice once real project code exists.
- Rewrite `README.md` for the new project, keeping the Human-only commands and Prerequisites sections and removing links to `prompts/bootstrap.md`.

## 4. Wire verification and CI
- Configure `just verify` and update `.github/workflows/` (currently `.github/workflows/ci.yml`) to install what it needs.
- `just verify` must run the project tests AND the cockpit tests (`tests/test_safety.py`), even if the project is not Python.
- Show that `just verify` passes on clean code, fails on a temporary broken test, and passes again after removing it.
- Never commit the temporary broken test.

## 5. Keep the cockpit tooling working
Do not break or remove:
- `tools/safety.py`
- `scripts/task.ps1`
- `tests/test_safety.py`
- `prompts/gated-run.md`
- `HANDOFF.example.md`

Keep their existing checks passing using the commands in `CONTEXT.md` section 7.

## 6. Delete this prompt
Delete `prompts/bootstrap.md` in the setup branch so its deletion is part of the setup PR.

## Forbidden actions and manual steps
The agent must not run `just task`, push, merge, set GitHub secrets or change branch rulesets. List whichever of these are needed as manual steps for the human.
