# Bootstrap: One-Time Setup for a New Repo from `cockpit-template`

This is a one-time setup prompt for a repository newly created from `cockpit-template`.

Read Issue #1 (`gh issue view 1`), `AGENTS.md` (including its **Skills** section), `CONTEXT.md`, `scripts/task.ps1`, `prompts/gated-run.md`, `.github/workflows/` and `justfile` first. Create and work strictly on branch `setup/bootstrap` (required for post-merge auto-dispatch). Ask only the missing or ambiguous questions in Step 1, then show a plan and wait for human approval before changing anything.

## 1. Ask first
Review Issue #1 (`gh issue view 1`) first, then ask the human only for missing or ambiguous details on:
- the project's purpose and scope,
- the target stack and runtime/tooling, and
- required and optional dependencies.

Do not assume answers or scaffold a stack before approval.

## 2. Set up the project stack
- Set up the chosen stack (`uv` if Python).
- Replace placeholder package names and sample code in `src/` with the new project's structure.
- Add only dependencies the human approved.

## 3. Fill the contract and rewrite the README
- Fill in `CONTEXT.md` from the human's answers, Issue #1, and the real files.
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
Delete `prompts/bootstrap.md` on `setup/bootstrap` as part of the setup PR.

## 7. Commit, push, open PR, and watch CI
- Commit all approved changes (including deleting `prompts/bootstrap.md`) on `setup/bootstrap`.
- Push `setup/bootstrap` to `origin`.
- Open a PR against `main` **without** `Closes #1`, `Fixes #1`, or `Resolves #1` in the title or body.
- Watch CI with `gh pr checks --watch`.
- Follow the **3x failure stop rule**: diagnose and push fixes for up to 3 failed CI cycles; if CI still fails after 3 cycles, stop and report the exact errors and status.
- **Stop strictly before merge.** Do not merge the PR.

After human merge, running `merged <repo>` outside Herdr fast-forwards `main`, cleans up `setup/bootstrap`, and auto-dispatches Issue #1 in `gated` mode.

## Forbidden actions
Do NOT:
- merge the PR,
- push directly to `main`,
- force-push,
- run `just task`,
- set GitHub secrets, or
- change branch rulesets.

List whichever manual steps remain (such as merging the PR and running `merged <repo>` outside Herdr) for the human.
