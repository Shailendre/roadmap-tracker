# Tasks: 000-roadmap-to-plan

Plan: `./plan.md` (approved 2026-12-30) · Design: `./design.md` · Status: **APPROVED 2026-12-30**
Format: `- [ ] T### [P?] [US#] description (file path) — Reqs`
- `[P]` = can run in parallel: different files, no dependency on an unfinished task in the same phase.
- **Test-first:** every 🧪 test task comes before the implementation it covers, and must fail (red) before that implementation starts.
- Paths are relative to the repo root. `be/` = `backend/`, `fe/` = `frontend/`.

---

## Phase 1: Setup
- [x] T001 Scaffold the backend: uv project, Python 3.13, FastAPI, Pydantic v2, SQLAlchemy 2 async, Alembic, ruff, mypy (strict), pytest, Hypothesis, time-machine (`backend/pyproject.toml`, `backend/app/main.py`) — plan
- [x] T002 [P] Scaffold the frontend: Vite, React, TS, TanStack Query, React Router, Vitest, Playwright, a mobile-first base layout (`frontend/package.json`, `frontend/src/main.tsx`) — D3, D12
- [x] T003 [P] Supabase local stack config, plus `.env.example` (no secrets) (`supabase/config.toml`, `.env.example`) — R5
- [x] T004 [P] CI pipeline: lint, type-check, pytest, contract tests, Playwright, `alembic check` (`.github/workflows/ci.yml`) — constitution VII
- [x] T005 [P] Dockerfile (multi-stage: builds the SPA, then a Python runtime serving the static files), `fly.toml` with `release_command = alembic upgrade head` (`Dockerfile`, `fly.toml`) — R7
- [x] T006 [P] 🧪 Import-linter contract: `app.domain` must not import `app.api|db|ai|channels|jobs` (`backend/.importlinter`, `backend/tests/test_architecture.py`) — design §3.3

## Phase 2: Foundations (blocks every story)
- [x] T007 Settings and config: env vars, model IDs, `LLM_ADAPTER=claude|null`, `ALLOWED_EMAIL` (`backend/app/config.py`) — D1, R2
- [x] T008 Async DB session and repository base; Alembic baseline (`backend/app/db/session.py`, `backend/app/db/repo.py`, `backend/migrations/`) — R1
- [x] T009 🧪 Auth tests: valid JWT for the allowed email → 200; another email → 403; expired or bad signature → 401 (`backend/tests/api/test_auth.py`) — D1, FR-015 (001)
- [x] T010 Auth: Supabase JWKS verification + single-user allow-list dependency; learner row created on first login (`backend/app/auth.py`) — D1, R5
- [x] T011 [P] Problem+json error handler; request IDs; structured logging with an **allow-list of fields** (`backend/app/api/errors.py`, `backend/app/logging.py`) — constitution IV
- [x] T012 [P] 🧪 Log redaction test: roadmap text, notes, why and identity, and chat IDs never appear in log output (`backend/tests/unit/test_log_redaction.py`) — constitution IV, PQ-5
- [x] T013 [P] `Clock` port: `SystemClock`, `FrozenClock` (`backend/app/domain/time.py`, `backend/app/adapters/clock.py`) — constitution VI
- [x] T014 [P] `InstructorLLM` port + result types (`Ok`, `Unavailable`, `Invalid`) + the `NullLLM` adapter (`backend/app/ai/port.py`, `backend/app/ai/null_adapter.py`) — constitution V, FR-004
- [x] T015 [P] Pydantic LLM schemas mirroring `contracts/llm/*.schema.json` (`backend/app/ai/schemas.py`)
- [x] T016 [P] 🧪 Contract test: each Pydantic model's JSON schema matches `contracts/llm/*.schema.json` in required keys, enums and nullability (`backend/tests/contract/test_llm_schemas.py`) — R3
- [x] T017 `ClaudeAdapter` skeleton: `messages.parse` wrapper, `stop_reason` guard, usage capture, retries with backoff ×3, recorded-fixture mode for tests (`backend/app/ai/claude_adapter.py`, `backend/tests/llm_fixtures/`) — R2, R3, design §9
- [x] T018 [P] 🧪 Pricing tests: cost from `usage` (input, output, cache read, cache write) for sonnet-5-6 and haiku-5-5; every configured model has a price (`backend/tests/unit/test_pricing.py`) — D7, R10
- [x] T019 [P] Price table + cost function (`backend/app/ai/pricing.py`) — R10
- [x] T020 🧪 BudgetService tests: pre-flight projected ≤ remaining → allowed; > remaining → `blocked_cap`; > $1 → `awaiting_confirm`; `record_spend` updates the ledger and `ai_spent_usd` (`backend/tests/unit/test_budget.py`) — FR-012, D7
- [x] T021 BudgetService: `preflight` (via `count_tokens` + an output heuristic), `record_spend`, gate (`backend/app/ai/budget.py`) — FR-012
- [x] T022 🧪 Job queue tests: two workers never claim the same job (SKIP LOCKED); the reaper requeues a stale `running` job; the state machine transitions in data-model.md hold (`backend/tests/integration/test_job_queue.py`) — R4, FR-013 (resume)
- [x] T023 Job table, queue, worker loop with heartbeat, reaper; `GET /jobs/{id}`, `POST /jobs/{id}/confirm` (`backend/app/jobs/queue.py`, `backend/app/jobs/worker.py`, `backend/app/api/jobs.py`) — R4
- [x] T024 [P] Event emitter (append-only `event` table) (`backend/app/events.py`) — design §8
- [x] T025 [P] `/healthz`, `/readyz` (DB ping, migrations at head, worker heartbeat) (`backend/app/api/health.py`) — design §8
- [x] T026 [P] Tone-check utility: banned-phrase list + an LLM-judge eval runner, applied to all instructor copy (`backend/app/copy/tone.py`, `backend/tests/unit/test_tone.py`) — constitution I, IN-8
- [x] T027 [P] Frontend shell: magic-link login, auth guard, API client generated from `contracts/openapi.yaml`, error toasts (`frontend/src/api/`, `frontend/src/auth/`) — R5, R6
- [x] T028 🧪 OpenAPI contract-test harness (checks responses against `contracts/openapi.yaml`) (`backend/tests/contract/test_openapi.py`) — plan

**Checkpoint F:** CI green; login works locally; a dummy job runs with `NullLLM`. Demo, then tick the gate in the audit log.

---

## Phase 3: US1 (P1), my week once, slots as plans · SC-1, SC-2, SC-4, SC-5, IN-4, MO-2, PQ-1
- [x] T029 [P] [US1] 🧪 day_types tests: office day → working; non-office → free; holiday or leave → free; shift pattern week index from the anchor (US1-2, US1-3) (`backend/tests/unit/domain/test_day_types.py`) — SC-2, FR-001
- [x] T030 [P] [US1] 🧪 slot_suggester example tests. **Test 1, word for word:** "Office hours are 9:30 am to 6:30 pm with a one-hour commute. The app suggests no slot before 7:30 pm…" → first working slot 20:00 with the 30-min gap (US1-4); late day pushes the slot later; free-day slot after wake + 2 h (`backend/tests/unit/domain/test_slot_suggester.py`) — SC-5, FR-002
- [x] T031 [P] [US1] 🧪 slot_suggester Hypothesis properties: no suggestion overlaps busy, commute, commitment or sleep; it starts ≥ home + gap; it's DST-safe across zones (`backend/tests/property/test_slot_properties.py`) — constitution VI, SC-002
- [x] T032 [US1] Implement `domain/day_types.py` and `domain/slot_suggester.py` (design §4.3, §5.1) — FR-001, FR-002
- [x] T033 [US1] Models + migration: learner fields, availability (versioned), work_block, commitment (optional label), slot, holiday (`backend/app/db/models.py`, `backend/migrations/versions/0001_availability.py`) — FR-001, PQ-1
- [x] T034 [P] [US1] 🧪 API tests: `PUT /availability` creates a new version (US1-2); a commitment without a label is accepted (US1-6); `GET/PUT /me` stores learner type, and professional vs student changes the questions shown (US1-1); `POST /availability/suggest-slots` (`backend/tests/api/test_availability.py`) — SC-1, SC-4, PQ-1
- [x] T035 [P] [US1] 🧪 API tests: confirming a slot stores cue and place and returns the intention sentence; unconfirmed slots are never used (US1-5) (`backend/tests/api/test_slots.py`) — SC-5, MO-2
- [x] T036 [US1] AvailabilityService + routers `/me`, `/availability`, `/availability/suggest-slots`, `/slots`, `/holidays` (`backend/app/services/availability.py`, `backend/app/api/{me,availability,slots,holidays}.py`) — FR-001, FR-002
- [x] T037 [US1] UI, wizard step 1: learner type, office days and hours, commute, late days, shift pattern (≤ 4 weeks), commitments with an optional label (`frontend/src/routes/setup/Week.tsx`) — SC-1, SC-2, SC-4, PQ-1
- [x] T038 [US1] UI: suggested slots → confirm, move or remove, plus "After ⟨cue⟩, at ⟨time⟩, I will study at ⟨place⟩" (`frontend/src/routes/setup/Slots.tsx`) — SC-5, MO-2

## Phase 4: US2 (P1), roadmap, goal, why · RM-1, RM-2, GN-1, MO-1
- [x] T039 [P] [US2] 🧪 API tests: create needs goal + raw_input + kind (US2-1); free text with links is accepted up to 50k characters (US2-2); kind sets the quiz-floor default (US2-3); why and identity are optional, editable, and stored exactly as given (US2-4) (`backend/tests/api/test_roadmaps_create.py`) — RM-1, RM-2, GN-1, MO-1
- [x] T040 [US2] Models + migration: roadmap (state, AI cap fields, why, identity) (`backend/migrations/versions/0002_roadmap.py`) — FR-003
- [x] T041 [US2] RoadmapService create, get, patch + routers (`backend/app/services/roadmaps.py`, `backend/app/api/roadmaps.py`) — FR-003
- [x] T042 [US2] UI, wizard step 2: paste area, goal, optional details, kind, why, "I'm becoming…" (`frontend/src/routes/setup/Roadmap.tsx`) — RM-1, RM-2, MO-1

## Phase 5: US3 (P1), quick breakdown into missions · RA-0, RM-5, RM-6, IN-9
- [x] T043 [P] [US3] 🧪 Validation tests: a mission must have `ten_min_version` and `finish_criteria`; 5 ≤ est_minutes ≤ 600; every station has ≥ 1 mission + a project; titles ≤ 200 characters (`backend/tests/unit/domain/test_validation.py`) — RM-5, RM-6, FR-004
- [x] T044 [P] [US3] 🧪 Breakdown job test with a recorded fixture (AIENG1000x): the job succeeds, stations each have a project, every mission has a 10-min version, all `duration_basis = estimated`; progress is reported (US3-1, US3-2) (`backend/tests/integration/test_breakdown_job.py`) — RA-0, IN-9
- [x] T045 [P] [US3] 🧪 Breakdown repair path: a fixture with an empty `ten_min_version` → one repair call → valid; a second failure → job failed (`backend/tests/integration/test_breakdown_repair.py`) — design §6
- [x] T046 [P] [US3] 🧪 Fallback: with `NullLLM`, `POST /breakdown` returns 503 `fallback=manual`; `PUT /structure` with hand-entered stations and missions succeeds (US3-3) (`backend/tests/api/test_structure_manual.py`) — PQ-8, FR-004
- [x] T047 [P] [US3] 🧪 Structure edit: rename, split, merge, reorder, mark optional are kept; positions stay gapless (US3-2) (`backend/tests/api/test_structure_edit.py`) — FR-004
- [x] T048 [US3] Implement `domain/validation.py` — FR-004
- [x] T049 [US3] Models + migration: station, mission (with the state enum), plus a `structure_version` column (`backend/migrations/versions/0003_structure.py`) — FR-004
- [x] T050 [US3] Breakdown prompt, covering the rules in design §6 and treating pasted text as data only (`backend/app/ai/prompts/breakdown.md`) — RA-0, RM-5, RM-6
- [x] T051 [US3] `ClaudeAdapter.breakdown` (sonnet-5-6, max_tokens 16k) + job handler (pre-flight, run, validate, repair once, record spend) (`backend/app/ai/claude_adapter.py`, `backend/app/jobs/handlers/breakdown.py`) — RA-0, D7
- [x] T052 [US3] Routes `POST /roadmaps/{id}/breakdown`, `GET/PUT /roadmaps/{id}/structure` (`backend/app/api/structure.py`) — FR-004
- [x] T053 [US3] UI, wizard step 3: breakdown progress, the structure editor (drag reorder, inline edit, split, merge, optional), an "estimated" badge, a manual-entry mode (`frontend/src/routes/setup/Breakdown.tsx`, `frontend/src/components/MissionEditor.tsx`, `frontend/src/components/BasisBadge.tsx`) — RA-0, IN-9
- [x] T054 [P] [US3] Eval set: AIENG1000x, a docs-only list, an "other" list; rule checks (100%) plus a rubric score ≥ 4/5; run manually or nightly (`backend/tests/evals/test_breakdown_eval.py`) — R13

## Phase 6: US4 (P1), learning plan policy · PP-1 to PP-7
- [x] T055 [P] [US4] 🧪 Policy tests: defaults 30/60, 2 per month, rule a, quiz floor on for technical (US4-1); rule c forces allowance 0; the plan uses every confirmed slot (D23: no slot IDs in the policy); a version saved on an active roadmap applies from tomorrow, and past dates resolve to the old version (US4-3) (`backend/tests/unit/domain/test_policy.py`) — PP-1 to PP-7, FR-005
- [x] T056 [P] [US4] 🧪 Streak-rule sentence for a, b and c with different allowances and periods; each sentence passes the tone check (US4-2, SC-007) (`backend/tests/unit/domain/test_streak_sentence.py`) — PP-7, FR-006
- [x] T057 [US4] Implement `domain/policy.py` (resolver, validation, sentence) + model and migration `0004_policy.py` — FR-005, FR-006
- [x] T058 [US4] Routes `GET/PUT /roadmaps/{id}/policy` (`backend/app/api/policy.py`) — FR-005
- [x] T059 [US4] UI, wizard step 4: each setting reviewed and confirmed; streak rule a/b/c with a live sentence; skip count and period (week, month, roadmap) (`frontend/src/routes/setup/Policy.tsx`) — PP-2 to PP-7

## Phase 7: US5 (P1), rough but honest finish date · RA-3, RM-7
- [x] T060 [P] [US5] 🧪 Estimator example tests: totals, sessions, weekly load, finish date for a known week; factor 1.5 applied to measured content and editable (US5-1, US5-5, D24); missions spanning days; two missions per day when ≥ 10 min remains; `assume_skips_used` removes the last N agreed days of each period (`backend/tests/unit/domain/test_estimator.py`) — RA-3, RM-7, R11
- [x] T061 [P] [US5] 🧪 Estimator properties: order preserved; Σ placed = Σ minutes; no day over its cap; raising a target never makes the finish later; adding a holiday never changes the plan before its date, D25 (`backend/tests/property/test_estimator_properties.py`) — constitution VII
- [x] T062 [P] [US5] 🧪 Fix tests: when the target is missed, ≤ 3 fixes, each with its date; "move target date" is included when nothing reaches the target; when the target is met, no fixes (US5-2) (`backend/tests/unit/domain/test_fixes.py`) — RM-7, FR-007
- [x] T063 [P] [US5] 🧪 Performance: 300 missions over 2 years, estimate + fixes < 200 ms (US5-3, SC-006) (`backend/tests/perf/test_estimator_perf.py`) — FR-007
- [x] T064 [P] [US5] 🧪 Accept tests: 409 with the reasons when there's no confirmed slot, no non-optional mission, or an invalid policy; on success the plan + plan_items are stored, the roadmap is active, the policy's effective_from = start, and `plan.accepted` is emitted (US5-4) (`backend/tests/api/test_accept.py`) — FR-008
- [x] T065 [US5] Implement `domain/estimator.py` and `domain/fixes.py` (design §4.7, §5.2) — FR-007
- [x] T066 [US5] Models + migration: plan, plan_item (`0005_plan.py`); PlanningService estimate (with what-if override) + accept in one transaction (`backend/app/services/planning.py`) — FR-007, FR-008
- [x] T067 [US5] Routes `POST /roadmaps/{id}/estimate`, `POST /roadmaps/{id}/accept` (`backend/app/api/estimate.py`) — FR-007, FR-008
- [x] T068 [US5] UI, wizard step 5: estimate panel (finish, load, basis label), target verdict, one-tap fixes, debounced live update, preview of the first 14 days (`frontend/src/routes/setup/Estimate.tsx`, `frontend/src/components/EstimatePanel.tsx`) — RA-3, RM-7

## Phase 8: US6 (P1), meet my instructor · IN-1, IN-2, IN-3, IN-5, IN-9
- [x] T069 [P] [US6] 🧪 Name suggestions: a fixture returns exactly 3 names with reasons; `NullLLM` → 503 `fallback=type_name`; a typed name is accepted (US6-1) (`backend/tests/api/test_instructor_names.py`) — IN-1
- [x] T070 [P] [US6] 🧪 Instructor set: tone defaults to balanced and accepts gentle or strict (US6-2); teaching notes are seeded from goal, background, why and identity (only the ones that exist) and readable through `GET /teaching-notes` (US6-3) (`backend/tests/api/test_instructor.py`) — IN-3, IN-5, MO-1
- [x] T071 [US6] Models + migration: instructor, teaching_note (`0006_instructor.py`); InstructorService; names prompt (haiku-5-5) (`backend/app/services/instructor.py`, `backend/app/ai/prompts/instructor_names.md`) — FR-009
- [x] T072 [US6] Routes: suggestions, `PUT instructor`, `GET teaching-notes` (`backend/app/api/instructor.py`) — FR-009
- [x] T073 [US6] UI, wizard step 6 + Review: 3 name cards or type your own, tone picker; the instructor name is in the header of every roadmap page (US6-4) (`frontend/src/routes/setup/Instructor.tsx`, `frontend/src/routes/setup/Review.tsx`, `frontend/src/components/RoadmapHeader.tsx`) — IN-1, IN-2, IN-5

**Checkpoint P1, MVP setup:**
- [x] T074 [P] 🧪 E2E: the full wizard with `NullLLM` reaches an accepted plan (SC-005) (`frontend/tests/e2e/setup-manual.spec.ts`)
- [x] T075 [P] 🧪 E2E: the full wizard with breakdown fixtures; time on task is measured ≤ 10 min in a scripted run (SC-001); test 1 slot check (SC-002); instructor name in the header (US6-4) (`frontend/tests/e2e/setup-ai.spec.ts`)
- [ ] T076 Demo to the human on a real AIENG1000x paste (live Claude); record the cost against ≤ $0.50 (SC-004); tick the gate in `aidlc/audit.md`

---

## Phase 9: US7 (P2), change the plan in plain words · RM-8, D4
- [ ] T077 [P] [US7] 🧪 plan_ops tests: each operation type; an operation touching a mission that isn't `planned` is dropped and reported; unknown IDs are rejected; positions recalculated (US7-2) (`backend/tests/unit/domain/test_plan_ops.py`) — RM-8, FR-010
- [ ] T078 [P] [US7] 🧪 Propose and apply: propose returns a preview with the finish delta and changes nothing (US7-1); `needs_clarification` returns a question; apply uses the optimistic lock (409 on a stale structure); reject leaves the plan unchanged (`backend/tests/api/test_plan_changes.py`) — RM-8, D4, FR-010
- [ ] T079 [US7] Implement `domain/plan_ops.py`; model + migration for plan_change (`0007_plan_change.py`) — FR-010
- [ ] T080 [US7] PlanChangeService + prompt (sonnet-5-6) + job handler + routes (`backend/app/services/plan_changes.py`, `backend/app/ai/prompts/plan_change.md`, `backend/app/jobs/handlers/plan_change.py`, `backend/app/api/plan_changes.py`) — FR-010
- [ ] T081 [US7] UI: a request box → preview diff (added, removed, moved, finish before → after) → Apply or Reject (`frontend/src/routes/roadmaps/PlanChange.tsx`) — RM-8

## Phase 10: US8 (P2), several roadmaps, one active · RM-9, IN-4
- [ ] T082 [P] [US8] 🧪 **Test 7, word for word:** "The learner creates a second roadmap. It gets its own instructor and uses the existing schedule." The wizard skips the week and slot steps; the second instructor is separate (US8-1) (`backend/tests/api/test_second_roadmap.py`) — IN-4, RM-9
- [ ] T083 [P] [US8] 🧪 Exactly one active roadmap: activating B makes A inactive in one transaction; the DB partial unique index rejects two active roadmaps; both finish dates are returned (US8-2) (`backend/tests/integration/test_single_active.py`) — RM-9, FR-011
- [ ] T084 [P] [US8] 🧪 Later list: add, list, and promote to a draft roadmap with no breakdown (US8-3) (`backend/tests/api/test_later_ideas.py`) — RM-9
- [ ] T085 [US8] Partial unique index migration; activate route; later_idea model and routes (`0008_multi_roadmap.py`, `backend/app/api/later.py`) — FR-011
- [ ] T086 [US8] UI: roadmap list (active first), switch with a finish-date comparison, later list (`frontend/src/routes/roadmaps/List.tsx`, `frontend/src/routes/roadmaps/Later.tsx`) — RM-9

## Phase 11: US9 (P2), stay inside the AI budget · D7, PQ-8
- [ ] T087 [P] [US9] 🧪 Budget API: `GET /ai-budget` shows the ledger, spent, remaining and cap (US9-1); a job > $1 waits for `/confirm` (US9-2); crossing 80% sets `warned_80` once; at 100% AI routes return 402 while estimate, policy, structure and accept still work (US9-3) (`backend/tests/api/test_budget_api.py`) — FR-012, PQ-8
- [ ] T088 [US9] Routes `GET/PATCH /roadmaps/{id}/ai-budget`; 80% notification event (`backend/app/api/budget.py`) — FR-012
- [ ] T089 [US9] UI: budget meter on the roadmap page, a cost confirmation dialog, a cap-reached banner with "raise cap" or "continue by hand" (`frontend/src/components/BudgetMeter.tsx`) — FR-012

---

## Phase 12: US10 (P3), deep analysis · RA-1, RA-2, RA-4, RM-3, RM-4, PQ-9
- [ ] T090 [P] [US10] 🧪 Link analysis with recorded `web_fetch` fixtures: a readable course → measured minutes and modules; the result is read from the **last** text block (US10-1) (`backend/tests/integration/test_link_analysis.py`) — RA-1, R9
- [ ] T091 [P] [US10] 🧪 Broken, login-required or no-length links are flagged; once deep analysis has run, saving is blocked until each is replaced, given a manual length, or removed (US10-2) (`backend/tests/api/test_deep_analysis_flags.py`) — PQ-9, FR-013
- [ ] T092 [P] [US10] 🧪 Overlap detection (same modules or titles across sources) and price vs budget (US10-3) (`backend/tests/unit/domain/test_overlap.py`) — RM-4
- [ ] T093 [P] [US10] 🧪 Gap sources: `dry_run` returns only a cost; a real run proposes sources that need acceptance (US10-4) (`backend/tests/api/test_gap_sources.py`) — RA-4
- [ ] T094 [P] [US10] 🧪 Resume: kill the worker mid-job, then requeue → already analysed items are not called again, and spend isn't doubled (US10-5) (`backend/tests/integration/test_deep_resume.py`) — FR-013
- [ ] T095 [P] [US10] 🧪 Privacy: fetch requests carry only the pasted URL; no learner fields are in the prompt (`backend/tests/unit/test_link_prompt_privacy.py`) — FR-014
- [ ] T096 [US10] Source model + migration (`0009_sources.py`); `domain/overlap.py`; link_analysis prompt; `ClaudeAdapter.analyse_link` (haiku-5-5 + web_fetch, `messages.create`, last text block) (`backend/app/ai/claude_adapter.py`, `backend/app/ai/prompts/link_analysis.md`) — RA-1, RA-2
- [ ] T097 [US10] Deep-analysis and gap-source job handlers (checking the cap per item, resumable) + routes (`backend/app/jobs/handlers/deep_analysis.py`, `backend/app/api/roadmaps.py`) — FR-013
- [ ] T098 [US10] UI: run with a cost preview, per-link progress, flags to fix, measured vs estimated badges updated, gap-source suggestions to accept or reject (`frontend/src/routes/roadmaps/Analysis.tsx`) — RA-1, RA-2, RA-4

---

## Phase 13: Polish and operations
- [ ] T099 [P] Tone eval over every instructor string and template in this unit (LLM judge + banned phrases) (`backend/tests/evals/test_tone_copy.py`) — constitution I, IN-8
- [ ] T100 [P] Events: `availability.saved`, `slot.confirmed`, `roadmap.created`, `breakdown.succeeded`, `estimate.viewed`, `plan.accepted`, `plan.changed`, `ai.cap_warned`, `ai.cap_blocked` (`backend/app/events.py` + call sites) — design §8
- [ ] T101 [P] Run `quickstart.md` scenarios 1–10 by hand; record the results (`specs/000-roadmap-to-plan/quickstart.md`)
- [ ] T102 Create the Supabase project and the Fly app; set secrets; deploy; set up the custom domain or HTTPS; check health (`fly.toml`, `aidlc/operations/deploy-000.md`) — R7
- [ ] T103 [P] README: local setup, architecture summary linking `design.md`, how to run evals (`README.md`)
- [ ] T104 Run `/analyze` for spec, plan and tasks consistency; fix any findings; final demo; ask for gate approval (`aidlc/audit.md`)

---

## Coverage

### Acceptance scenarios → test tasks
| Story | Scenarios → tests |
|---|---|
| US1 | 1→T034 · 2→T029, T034 · 3→T029 · 4 (test 1)→T030, T075 · 5→T035 · 6→T034 |
| US2 | 1, 2, 3, 4→T039 |
| US3 | 1→T044 · 2→T044, T047 · 3→T046, T074 |
| US4 | 1→T055 · 2→T056 · 3→T055 |
| US5 | 1→T060 · 2→T062 · 3→T063 · 4→T064 · 5→T060 |
| US6 | 1→T069 · 2→T070 · 3→T070 · 4→T075 |
| US7 | 1→T078 · 2→T077 |
| US8 | 1 (test 7)→T082 · 2→T083 · 3→T084 |
| US9 | 1, 2, 3→T087 |
| US10 | 1→T090 · 2→T091 · 3→T092 · 4→T093 · 5→T094 |

### Functional requirements → tasks
| FR | Tasks |
|---|---|
| FR-001 | T029, T032, T033, T034, T036, T037 |
| FR-002 | T030, T031, T032, T035, T036, T038 |
| FR-003 | T039–T042 |
| FR-004 | T043–T053, T014 |
| FR-005 | T055, T057, T058, T059 |
| FR-006 | T056, T057, T059 |
| FR-007 | T060–T063, T065–T068 |
| FR-008 | T064, T066, T067 |
| FR-009 | T069–T073 |
| FR-010 | T077–T081 |
| FR-011 | T082–T086 |
| FR-012 | T018–T021, T087–T089 |
| FR-013 | T090–T094, T096–T098, T022 |
| FR-014 | T095, T012 |

### Success criteria → tasks
SC-001→T075, T076 · SC-002→T030, T031, T075 · SC-003→T082 · SC-004→T076 (+ T054 cost log) · SC-005→T046, T074 · SC-006→T063 · SC-007→T056

## Checkpoints
After each phase: tests green, demo to the human, gate ticked in `aidlc/audit.md`. The P1 checkpoint (T074–T076) is the point where unit 001 can start.
