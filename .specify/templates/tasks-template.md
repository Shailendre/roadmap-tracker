# Tasks: [NNN-name]

Plan: `./plan.md` · Format: `- [ ] T### [P?] [US#] description (file path) — Reqs`
`[P]` = can run in parallel (different files, no dependency).

## Phase 1: Setup
## Phase 2: Foundations (blocks all stories)
## Phase 3: US1 (P1), MVP slice
- [ ] T0xx [US1] Write a failing acceptance test for scenario 1 (tests/…) — NU-1
- [ ] T0xx [US1] Implement … (src/…) — NU-1
## Phase 4: US2 …
## Phase N: Polish (docs, metrics events, tone check)

## Checkpoints
After each phase: tests green, demo to the human, tick the gate in `aidlc/audit.md`.
