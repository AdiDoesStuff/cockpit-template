# TESTING.md

How this repository places tests, protects sensitive operations and verifies change.

## Test Layers & Placement
All pytest tests live under `tests/` (currently flat: `tests/test_safety.py`, `tests/test_smoke.py`). Split into subdirectories only when the suite grows.

- **Unit:** fast, isolated checks of pure logic and edge cases (e.g. `downgrade_reasons` in `tests/test_safety.py`). Place beside the related unit tests in `tests/`.
- **Contract:** verify public boundaries and formats — CLI stdin/stdout JSON, exit codes, template/checkbox contracts (e.g. `tools/safety.py` and issue-template tests in `tests/test_safety.py`). Place in `tests/` next to unit tests.
- **Integration:** combine real modules or I/O boundaries. None exist yet; place in `tests/` when the first integration boundary is added.
- **E2E:** exercise a full workflow through its public entry point. None exist yet (placeholder project); place in `tests/` when a real feature workflow exists.

Test behaviour, boundaries and invariants — not implementation details. There is **no arbitrary coverage percentage**. Prefer real code over mocks; every regression test should catch a realistic mutation of the behaviour it guards.

## Role-by-Action Matrix
Legend: ✅ allowed, ⚠️ allowed only under stated condition, ❌ denied.

| Action / protected operation | Human | Pane 1 (driver) | Pane 2 (OpenCode) | Reviewer | CI |
|---|---|---|---|---|---|
| Read repo, issues, docs, ADRs | ✅ | ✅ | ✅ | ✅ | ✅ |
| Edit assigned in-scope non-protected files | ✅ | ✅ | ✅ (delegated, disjoint files) | ❌ | ❌ |
| Auth, sessions or cryptographic keys | ✅ | ⚠️ Gated + human approval | ⚠️ delegated + Gated/human approval | ❌ | ❌ |
| Secrets, credentials or env variable schemas | ✅ | ⚠️ Gated + human approval | ⚠️ delegated + Gated/human approval | ❌ | ❌ |
| Persistent data deletion, schema drops or migrations | ✅ | ⚠️ Gated + human approval | ⚠️ delegated + Gated/human approval | ❌ | ❌ |
| Add, remove or swap dependencies | ✅ | ⚠️ human approval | ⚠️ delegated + human approval | ❌ | ❌ |
| CI/CD workflows or repository configuration | ✅ | ⚠️ Gated + human approval | ⚠️ delegated + Gated/human approval | ❌ | ❌ |
| Edit out-of-scope files or existing tests | ✅ | ⚠️ only after human scope approval | ❌ | ❌ | ❌ |
| Delegate work to Pane 2 | ✅ | ✅ | ❌ | ❌ | ❌ |
| Approve another agent's permission prompt | ✅ | ❌ | ❌ | ❌ | ❌ |
| Approve spec, plan, milestones or merge | ✅ | ❌ | ❌ | ❌ | ❌ |
| Stage or commit locally | ✅ | ⚠️ only when task explicitly authorizes | ❌ | ❌ | ❌ |
| Push, force-push or delete branches | ✅ | ⚠️ explicit human approval | ❌ | ❌ | ❌ |
| Merge to `main` | ✅ | ❌ | ❌ | ❌ | ❌ |
| Run targeted checks / full verification | ✅ | ✅ (own files; full gate at end) | ✅ (own delegated files) | ✅ read-only | ✅ |

Reviewer is read-only: comments only, never edits. Protected operations also trigger the safety downgrade to Gated (`tools/safety.py`, `scripts/task.ps1`).

## Acceptance & Drift Checks
- Map issue acceptance tests to concrete automated tests or an explicit human check.
- Do not modify existing tests outside the task scope without stopping and asking.
- There are no committed generated artifacts today. If one is introduced, document its generator and exact drift-check command in `CONTEXT.md` section 7, and verify regeneration leaves no diff (`git diff --exit-code -- <artifact>`).
- `tests/test_safety.py` guards the issue-template checkbox contract; update tests only with approved scope changes.
