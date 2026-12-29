# Implementation plan: 000-roadmap-to-plan

Spec: `./spec.md` (approved 2026-12-28) · Status: **APPROVED 2026-12-30**
Companion documents: `design.md` (the design doc with all diagrams) · `data-model.md` · `research.md` · `contracts/` · `quickstart.md`

## Technical context
| Area | Choice | Decision / research |
|---|---|---|
| Language and runtime | Python 3.13 (backend), TypeScript 5 (frontend) | D8 · R1 |
| Backend framework | FastAPI + Pydantic v2 | D8 · R1 |
| Persistence | Postgres 17 on Supabase (the current Supabase default; amended in Phase 1); SQLAlchemy 2 (async) + Alembic migrations | D8 · R1 |
| Background jobs | A Postgres-backed job table using `SELECT … FOR UPDATE SKIP LOCKED`, with a worker loop inside the same service | R4 |
| Frontend | Vite + React + TypeScript + TanStack Query, mobile-first, built as static files served by FastAPI (one deployable) | D3, D12 · R6 |
| Auth | Supabase Auth email magic link; the backend checks the JWT and an allow-list of one user (D1) | R5 |
| LLM | Claude API through an `InstructorLLM` port. **`claude-sonnet-5-6`** for the roadmap breakdown and plain-words plan changes; **`claude-haiku-5-5`** for instructor names and P3 per-link extraction. Structured outputs with `client.messages.parse(output_format=PydanticModel)`, then the result is checked again in our own code. | D8 · R2, R3 |
| Fallback without AI | A `NullLLM` adapter: every AI step returns `Unavailable`, and the UI moves to entering things by hand (FR-004, US3-3) | Constitution V |
| AI budget | A cost ledger per roadmap, priced from the response's `usage` and the price table; a pre-flight estimate from the token-counting endpoint; a hard gate at the cap (FR-012) | D7 · R10 |
| P3 link reading | The Claude `web_fetch` server tool, with `max_content_tokens`, run per link on Haiku 5.5. No fetcher of our own in the MVP. | R9 |
| Time | Stored as UTC instants; local wall times + IANA zones for rules; `zoneinfo`; all date maths in pure functions | Constitution VI · R12 |
| Testing | pytest, Hypothesis (property tests), time-machine, httpx `AsyncClient`, Postgres via the Supabase CLI local stack, Playwright (wizard end to end), recorded LLM fixtures, plus a small eval set | Constitution VII · R13 |
| Target platform | One container on Fly.io (always-on machine; needed for nudges from unit 001) + Supabase Postgres | D8 · R7 |
| Performance goals | Estimate recalculated in ≤ 2 s (target ≤ 200 ms server time); P1 breakdown of 18 courses ≤ 60 s wall time and ≤ $0.50 | SC-004, SC-006 |
| Scale | 1 user, ≤ 5 roadmaps, ≤ 300 missions each | D1 |

## Constitution check
| Principle | How this plan complies | Violation and justification |
|---|---|---|
| I Persistent for the streak, kind about life | Unit 000 sends no nudges. All instructor copy here (name suggestions, estimate wording, the "target not achievable" message) goes through the tone-check test (banned phrasing + LLM-judge eval). The estimate message states facts and fixes; it never blames. | None |
| II Proof over claims | Missions start as `planned`. There is no way to mark a mission proven in 000. Every duration carries `basis = estimated | measured`, and the UI shows it (FR-007). | None |
| III Smaller before skipping | The breakdown schema *requires* `ten_min_version` on every mission; validation rejects a mission without one. Postponing rules are in unit 002. | None |
| IV Collect the minimum | Busy blocks have an optional label that is never required (PQ-1). The data sent to the LLM is limited to the roadmap text, goal, skills, background and interests: no name, email or schedule. The why and identity statement are sent only to the instructor-voice prompts (003, 005), not to the breakdown. No calendar integration. P3 fetching uses only URLs the learner pasted. | None |
| V Works without AI or a network | `InstructorLLM` has a `NullLLM` adapter. Slots, policy, estimate, accept and entry by hand never touch AI. AI output is schema-validated twice (by the API grammar and by Pydantic) before use. *Offline* use of the setup wizard isn't supported; PQ-7 covers the daily loop (unit 006), not setup. | None |
| VI Time is correct | Slots store a local wall time + the learner's zone. Day types are calculated per local date. Property tests cover DST transitions and the shift pattern's week index. | None |
| VII Spec first, test first | Each acceptance scenario has a test task (in `/tasks`). Pure domain modules (`slot_suggester`, `day_types`, `estimator`, `fixes`, `plan_ops`) are built test-first, with Hypothesis. | None |
| VIII Simplest thing | One service (API + worker + static frontend), one database, no Redis or Celery, no microservices. P3 reuses the Claude server tool instead of a fetcher of our own. | **Mild tension:** a separate frontend toolchain (Vite) on top of Python. *Justified*: the plan editor needs a rich, phone-friendly UI; server-rendered templates would cost more to build. It is still a single deployable. |

## Design (see `design.md` for the diagrams)
- **Architecture:** a hexagonal core. Pure domain functions; ports for the LLM, the clock, channels and the repository; FastAPI routes as the driving adapters.
- **Main flows:** set up the week → suggest slots → paste the roadmap → AI breakdown job (asynchronous, with progress) → edit → policy → estimate (recalculated on each change, with what-if) → instructor → accept → active plan. P2: plain-words change proposals, several roadmaps, budget gate. P3: deep analysis job.
- **Key algorithms:** the slot suggester, the day-type resolver, the estimator (placing missions into slots), the fix generator, plan operations (applying validated LLM operations deterministically).
- **Data:** `data-model.md` (ER diagram, the Roadmap, Mission, Session and AI-job state machines, versioned policy and plan).
- **Contracts:** `contracts/openapi.yaml` (HTTP), `contracts/llm/*.schema.json` (structured outputs), `contracts/telegram-webhook.md` (the channel contract, used from unit 001).

## Project structure (files created in this unit)
```
backend/
  pyproject.toml                    # uv-managed
  app/
    main.py                         # FastAPI app, static frontend mount, worker start-up
    config.py
    auth.py                         # Supabase JWT check + single-user allow-list
    api/                            # driving adapters (routers)
      me.py availability.py slots.py holidays.py roadmaps.py structure.py
      policy.py estimate.py instructor.py plan_changes.py jobs.py budget.py later.py
    domain/                         # PURE, no I/O
      time.py day_types.py slot_suggester.py estimator.py fixes.py
      policy.py plan_ops.py validation.py
    ai/
      port.py                       # InstructorLLM protocol + result types
      claude_adapter.py null_adapter.py
      prompts/ breakdown.md instructor_names.md plan_change.md link_analysis.md
      schemas.py                    # Pydantic models = contracts/llm/*.schema.json
      pricing.py budget.py          # cost ledger, pre-flight estimate, cap gate
    jobs/ queue.py worker.py handlers/{breakdown,names,plan_change,deep_analysis}.py
    db/ models.py session.py repo.py
  migrations/                       # Alembic
  tests/
    unit/domain/  property/  api/  contract/  llm_fixtures/  evals/
frontend/
  package.json vite.config.ts
  src/
    api/ (client generated from openapi.yaml)
    routes/setup/ Week.tsx Slots.tsx Roadmap.tsx Breakdown.tsx Policy.tsx Estimate.tsx Instructor.tsx Review.tsx
    routes/roadmaps/ List.tsx Detail.tsx PlanChange.tsx Later.tsx
    components/ MissionEditor.tsx EstimatePanel.tsx BudgetMeter.tsx BasisBadge.tsx
  tests/e2e/ setup-wizard.spec.ts
Dockerfile  fly.toml  .github/workflows/ci.yml
```

## Delivery slices (input for `/tasks`)
1. **Foundations:** repo scaffolding, CI, DB and migrations, auth, the `InstructorLLM` port with `NullLLM`, the job queue.
2. **US1 (P1):** availability, day types, slot suggester (test 1), slot confirmation with implementation intentions.
3. **US2 + US3 (P1):** roadmap intake, the breakdown job (Claude), the structure editor, entry by hand.
4. **US4 + US5 (P1):** policy (versioned), estimator, fixes, accept → plan.
5. **US6 (P1):** instructor names, tone, teaching notes.
6. **US7–US9 (P2):** plain-words changes, several roadmaps and the later list (test 7), the budget meter and gate.
7. **US10 (P3):** deep analysis and gap sources.

## Risks
| Risk | Mitigation |
|---|---|
| Breakdown quality varies (missions too big or vague) | Prompt + schema with hard rules (≤ 60 min per mission, a required finish criterion), an eval set built from AIENG1000x, and the learner always edits before accepting |
| Prompt injection through pasted text or fetched pages | The LLM returns schema data only, with no tools in P1. In P3, `web_fetch` can only reach URLs the learner pasted. Output is validated, and plan operations are applied by our own code, which refuses to touch done missions. |
| Cost overrun | A pre-flight estimate, a per-job hard limit and the lifetime cap per roadmap, checked *before* each call |
| Estimates are unrealistic | A visible 1.5× factor, `estimated` labels, and an option to assume the allowed skips are used |
| Supabase or Fly free-tier limits or sleeping | An always-on machine (needed in 001 anyway); verify current pricing when deploying |
| Model IDs or prices change | `pricing.py` table + config; a contract test checks that the price table covers every configured model |

## Gate
Approval of this plan (and `design.md`, `data-model.md`, `research.md`, `contracts/`) is recorded in `aidlc/audit.md`. Next: `/tasks`.
