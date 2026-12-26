# PLAN-0000: <Title>

- **Status:** Draft | Approved | Superseded
- **Date:** YYYY-MM-DD
- **Issue:** #<id>
- **Spec:** `docs/specs/<fill-in>.md`

## Goal
<fill-in: outcome this plan delivers>

## Spec Link
- Contract: `docs/specs/<fill-in>.md` (template: `docs/specs/0000-template.md`)

## Constraints
- Mode: Guided | Gated | Auto
- Allowed paths: `<fill-in>`
- Forbidden paths: `<fill-in>`
- Stop rules: follow `AGENTS.md`; stop on ambiguity, out-of-scope edits or 3 consecutive failures.
- Dependencies: do not add or swap without approval (`CONTEXT.md` section 1).

## Review Focus
- <fill-in: behaviours, invariants and boundaries reviewers must check>
- Required checks and matrix impact follow `docs/TESTING.md`.
- Review against this versioned plan/spec and the issue scope, not chat history.

## Contract-First Task Ordering
- Confirm the contract and write failing acceptance/contract tests before implementation.
- Order: contract/tests -> implementation -> integration/drift checks -> docs/handoff.
- Each task owns disjoint files; no file has two owners at the same time.

## Ordered Tasks
- [ ] Task 1: <fill-in description>
  - Allowed files: `<fill-in>`
  - Verification: `<exact command>`
- [ ] Task 2: <fill-in description>
  - Allowed files: `<fill-in>`
  - Verification: `<exact command>`
