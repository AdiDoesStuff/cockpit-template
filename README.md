# cockpit-template

Starter repository for the dual-agent cockpit workflow: project code lives in `src/`, cockpit tooling in `tools/` and orchestration in `scripts/`. First-time setup for a repo created from this template is [prompts/bootstrap.md](prompts/bootstrap.md).

## Create a repo from this template
Create a new repository from `cockpit-template`, then give your agent `prompts/bootstrap.md` for the one-time setup.

## Human-only commands
Run `just task` yourself from a normal PowerShell window outside Herdr: `scripts/task.ps1` stops the Herdr server first and exits if launched inside Herdr (`HERDR_ENV=1`).

```powershell
just task <id> <mode>
```

- `<id>` (required): issue ID (`-Id`).
- `<mode>`: `guided`, `gated` (default), or `auto` (`-Mode`).
- `scripts/task.ps1` also defines `-SkipIssueCheck` and `-ResetHerdr`; the `just task` recipe forwards only `-Id` and `-Mode`. `-ResetHerdr` is redundant because the script always stops the Herdr server first.

## Prerequisites
- A read-only reviewer subagent available to OpenCode. `prompts/gated-run.md` requires Pane 1 to send the review task to OpenCode's reviewer subagent, which comments without editing; if it is unavailable, stop and tell the human. No reviewer profile is committed in this repo.

## Repo map
- `AGENTS.md` — repository rules, modes, delegation and verification rules
- `CONTEXT.md` — project contract: stack, repo map, architecture boundaries, invariants and exact commands
- `docs/TESTING.md` — test layers, role-by-action matrix and drift checks
- `docs/specs/0000-template.md` — spec template
- `docs/plans/0000-template.md` — plan template
- `docs/adr/` — architecture decision records
