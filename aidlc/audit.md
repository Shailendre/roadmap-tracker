# AI-DLC audit log

Every gate approval and every significant decision is appended here. Newest entries go at the bottom.

| Date | Phase | Artifact | Action | By | Notes |
|---|---|---|---|---|---|
| 2026-12-27 | Inception | source-requirements.md | Imported | Claude | Verbatim brief dated 27 Dec 2026 |
| 2026-12-27 | Inception | constitution.md v0.1.0 | Drafted | Claude | Awaiting ratification |
| 2026-12-27 | Inception | requirements-analysis.md, decisions.md, units-of-work.md | Drafted | Claude | Awaiting human answers for D1–D8 |
| 2026-12-27 | Inception | decisions.md | Decided D1=A (only me, 4 weeks), D2=A (Telegram), D4=A (same-day moves), D8=A (FastAPI/Supabase/Claude/PWA); D3=A follows | ssingh | D5–D7, Q1–Q5 still open |
| 2026-12-27 | Inception | requirements-analysis.md (G1–G12), decisions.md D5–D7 | Approved | ssingh | D7 cap amount still blank |
| 2026-12-27 | Construction | specs/000-walking-skeleton/spec.md | Drafted via /specify | Claude | 3 NEEDS CLARIFICATION open; awaiting approval or /clarify |
| 2026-12-27 | Construction | specs/000-walking-skeleton/spec.md | /clarify: 5 questions answered; spec rewritten around focused sessions and the learning journal | ssingh | New decisions D9 (supersedes D5) and D10; new requirements LJ-1–LJ-8 in docs/requirements/addendum-2026-12-27-learning-journal.md; units-of-work updated |
| 2026-12-27 | Construction | specs/000-walking-skeleton/spec.md | Approved | ssingh | "which is fine" |
| 2026-12-27 | Inception (re-opened) | Pivot to a learning tracker | Decided D11–D16 via Q&A; addendum B (GN, CH, RA, PP, RS, ST, QZ, DB); constitution v0.2.0; units re-sliced (v2) | ssingh | Spec renamed to specs/001-daily-loop-journal and marked NEEDS REVISION; new unit 000 = roadmap-to-plan |
| 2026-12-27 | Inception | constitution v0.2.0, units-of-work v2 | Approved | ssingh | |
| 2026-12-27 | Inception | decisions.md | D7 amount = $10 lifetime per roadmap; D17 = illness, travel and date nights reset the streak | ssingh | D17 vs the skip allowance raised as a clarification in spec 000 |
| 2026-12-27 | Construction | specs/000-roadmap-to-plan/spec.md | Drafted via /specify | Claude | 10 user stories, 18 FRs, 7 SCs; 2 NEEDS CLARIFICATION (streak vs skip allowance; adding sources) |
| 2026-12-27 | Construction | specs/000-roadmap-to-plan/spec.md | /clarify: 5 Qs; re-prioritised (deep analysis to P3), motivation design added, streak rule made a learner choice | ssingh | D18–D21; addendum C (RA-0, RA-4, MO-1–7, PP-7); units-of-work v2.1 |
| 2026-12-28 | Construction | specs/000-roadmap-to-plan/spec.md | Approved | ssingh | "sure" |
| 2026-12-28 | Construction | specs/000-roadmap-to-plan/{plan, design, data-model, research, quickstart}.md + contracts/ | Drafted via /plan | Claude | 24 Mermaid diagrams (all parse), OpenAPI 3.1 valid (27 paths), 4 LLM schemas; constitution check passes with one justified tension (VIII, SPA toolchain); 3 design decisions awaiting approval (design.md section 11) |
| 2026-12-30 | Construction | specs/000-roadmap-to-plan plan + design (+ data-model, research, contracts) | Approved | ssingh | design.md section 11 accepted: assume_skips_used on by default; claude-sonnet-5-6 instead of 5-5 (amends D8); setup wizard needs a connection |
| 2026-12-30 | Construction | specs/000-roadmap-to-plan/tasks.md | Drafted via /tasks | Claude | 104 tasks in 13 phases, test-first; every scenario, FR and SC covered |
| 2026-12-30 | Inception + Construction | D22 / addendum D (TG-1–TG-7) | Decided: tentative setup week, updated from Telegram (buttons + plain words) with preview → confirm and one shared calendar. Unit 002 extended (`002-flexible-day-schedule`); spec 000 US1 wording amended (no task change); data model + design sections 4.16 and 4.17 added (26 diagrams parse) | ssingh | |
| 2026-12-30 | Construction | specs/000-roadmap-to-plan/tasks.md | Approved | ssingh | Ready for /implement (Phase 1) |
| 2026-12-30 | Construction | 000 Phase 1 (T001–T006) | Implemented; checkpoint demo pending | Claude | Backend: 6 tests, ruff, mypy strict, import-linter (red→green). Frontend: Vitest + Playwright on a phone viewport. CI with backend, frontend and container jobs. Deviations: Postgres 17 (plan said 16); the SPA mount was added to main.py with tests for T005; no local Docker, so the image and Alembic-on-Postgres are verified in CI only |
| 2026-12-30 | Construction | 000 Phase 1 checkpoint | Approved | ssingh | "commit and push, then start phase 2" |
| 2026-12-30 | Construction | 000 Phase 2 (T007–T028) | Implemented | Claude | Backend 143 tests (unit, contract, integration on Postgres 17, architecture), ruff, mypy strict, alembic check; frontend 14 Vitest + Playwright. Real magic-link login verified locally (allowed 200/404, other account 403, none 401); dummy job runs with NullLLM. Local stack on Podman (analytics off). Additions: ai_job queue columns, event append-only trigger, Usd money type (the contract harness caught Decimal-as-string). Deferred: SQL BudgetStore + spend in handlers → T040; /me gate in UI → T033 |
| 2026-12-30 | Construction | 000 Phase 2 checkpoint F | Approved | ssingh | "approved, commit and push, then start phase 3" |
| 2026-12-30 | Construction | 000 Phase 3 / US1 (T029–T038) | Implemented | Claude | Domain day types + slot suggester (test 1 → 20:00), Hypothesis properties against a minute-level oracle found and fixed 2 edge bugs (after-midnight start, fallback inside the after-work gap). Migration 0001; /me, /availability (versioned), suggest-slots, /slots, /holidays; wizard steps Week + Slots; MeGate closes the Phase 2 shell gap. Contract/data-model additions: slot.day_type, slot.week_index (rotating shifts), Slot.short, Availability.version/effective_from, Holiday schema, nullable learner_type and suggestion id. Real browser run against local Supabase passed |
| 2026-12-30 | Construction | 000 Phase 3 checkpoint (US1) | Approved | ssingh | "approved, commit and push, then start phase 4" |
