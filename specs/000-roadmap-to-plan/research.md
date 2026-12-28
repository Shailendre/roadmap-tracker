# Research: 000-roadmap-to-plan

Each entry lists the options considered, the choice made, and the reason. Prices come from Anthropic's pricing page, checked on 2026-12-28.

## R1 · Backend stack
- **Options:** FastAPI + SQLAlchemy · Django + DRF · TypeScript (NestJS or Next).
- **Choice:** FastAPI, Pydantic v2, SQLAlchemy 2 (async), Alembic.
- **Why:** D8 makes this a portfolio project on the AIENG1000x stack. Pydantic models also serve as the LLM structured-output types (R3), so one model is shared by the API, the DB-facing code and the LLM.

## R2 · Model choice and cost
| Model | Input / output per MTok | Used for |
|---|---|---|
| `claude-sonnet-5-6` | $2 / $10 | Roadmap breakdown, plain-words plan change (reasoning over structure) |
| `claude-haiku-5-5` | $0.10 / $0.50 (prompts ≤ 100k tokens) | Instructor names, P3 per-link extraction |

- D8 named `claude-sonnet-5-5`. **Sonnet 5.6 is now available at the same price, so it's used instead.** The model is configurable.
- **Cost of the P1 breakdown for 18 courses:** about 6k input tokens (≈ $0.012) plus about 9k output tokens for ~90 missions (≈ $0.09). That's **≈ $0.10**, inside the $0.50 target (SC-004).
- **Cost of P3 deep analysis:** 18 links, each fetched at ≤ 25k tokens on Haiku, is ≈ 450k input tokens (≈ $0.045) plus output (≈ $0.01). That's **≈ $0.06**, far under $3. The cap still protects against playlists with 100+ items.
- **Prompt caching:** the system prompt and schema for the breakdown are stable. It's cached when the breakdown is re-run within 5 minutes (e.g. after an edit and re-generate).
- Batch API (50% cheaper) was rejected for P1, because the learner is waiting. It may be worth using for P3 deep analysis later.

## R3 · Structured outputs
- **Choice:** `client.messages.parse(model=…, output_format=PydanticModel)`. The SDK sends the schema as `output_config.format` and validates the response.
- **Guards from the docs:**
  - Parse only when `stop_reason == "end_turn"`. Otherwise, mark the job failed and allow a retry.
  - String lengths and some keywords aren't enforced by the API, so lengths, `est_minutes` ranges and non-empty `ten_min_version` are checked again in our own validator.
  - Every key of every object must be listed; there are no free-form maps.
  - With server tools (P3 `web_fetch`), use `messages.create()` and read the **last** text block. The parse helper reads the first.
  - JSON outputs can't be combined with citations or prefill.
  - Changing the schema invalidates the prompt cache, so schemas are kept stable and versioned (`schema_version` in each job).
- **To check during implementation:** `claude-haiku-5-5` follows the "Claude 5.5 and earlier" structured-output rules, which differ slightly. Contract tests run each schema against both models.

## R4 · Background jobs
- **Options:** Celery + Redis · RQ · Postgres `SKIP LOCKED` table · FastAPI `BackgroundTasks`.
- **Choice:** a Postgres job table plus an in-process async worker.
- **Why:** constitution VIII (one service, one DB). Jobs survive restarts (FR-018, a resumable analysis), and progress is stored on the job row so the UI can poll it. `BackgroundTasks` was rejected because jobs would be lost on a restart.

## R5 · Auth
- **Choice:** Supabase Auth with an email magic link. The backend checks the JWT (JWKS) and an allow-list of one email (D1).
- **Why:** Supabase is already connected, and there are no passwords to store. Moving to the "few friends" option (D1-B) is just a matter of removing the allow-list.

## R6 · Frontend
- **Options:** Next.js · Vite + React SPA · server-rendered Jinja + HTMX.
- **Choice:** a Vite + React + TS SPA, served as static files from FastAPI.
- **Why:** the plan editor (drag-to-reorder, inline edits, a live estimate) needs a rich client. An SPA keeps one deployable, and Next.js's server features aren't needed. It's a PWA later, for unit 006 offline use.

## R7 · Deployment
- **Choice:** one Docker image on Fly.io with an always-on machine, plus Supabase Postgres.
- **Why:** unit 001 needs a process that never sleeps for minute-accurate nudges (PQ-6). Render or Railway are equivalent fallbacks. Verify current pricing at deploy time.

## R8 · Scheduler (designed now, used from unit 001)
- **Choice:** an in-process tick every 30 s that takes a Postgres advisory lock and picks due `session` rows (`planned_at ≤ now`, `state = planned`) with `SKIP LOCKED`. Sends are idempotent (a unique `(session_id, kind)` on the outbox). It catches up for 30 min (FR-005 of 001).
- **Why:** this gives exactly-once nudges across restarts, and no cron service is needed.

## R9 · P3 link reading
- **Options:** our own httpx + readability fetcher · a YouTube or Coursera API · the Claude `web_fetch` server tool.
- **Choice:** `web_fetch` (no extra charge beyond tokens) with `max_content_tokens = 25000`, one Haiku call per link.
- **Why:** less code; it only fetches URLs that appear in the conversation, which limits prompt injection and fetching anything else; and it returns structured data in one step. Known limits: pages behind a login, and lengths rendered by JavaScript. These become `unreadable`, and the learner types the length (US10-2).

## R10 · Budget enforcement
- **Ledger:** each LLM call writes an `ai_spend` row built from `usage` (input, output, cache read and cache write tokens × the `pricing.py` rates).
- **Pre-flight:** use `messages.count_tokens` for the input, plus a heuristic output estimate (missions × ~100 tokens).
  - If the projected spend is over the remaining cap, block the call.
  - If the projected cost is over $1, ask the learner first.
- **Per-job ceiling:** `max_tokens` is set per job kind.
- **Warn once at 80%.**

## R11 · Estimator assumptions
- Planned capacity is the policy target per day type, using the confirmed slot for that day type (FR-007).
- **The skip allowance is optionally subtracted:** a toggle, "assume I use my skips", on by default for realism. With 2 per month, it removes the last 2 agreed days of each month. *This is a presentation choice that doesn't change the spec; it needs approval.*
- A mission longer than the day's capacity spans consecutive agreed days. Two missions can share a day if the remaining capacity is ≥ 10 min.
- Holidays and leave days count as free days. Days with 0 minutes of capacity aren't agreed days.

## R12 · Time handling
- Use Python `zoneinfo` for zones.
- Slot = (local wall time, IANA zone). Instants are calculated per date, which is DST-safe. A nonexistent local time moves to the next valid minute; an ambiguous one takes the first occurrence.
- The day type comes from the local date only.

## R13 · Testing strategy
- **Domain:** example tests from spec scenarios (test 1 word for word), plus Hypothesis properties:
  - no suggested slot overlaps a busy block;
  - the estimator preserves mission order;
  - total minutes placed = total mission minutes;
  - the finish date never moves earlier when a target is lowered.
- **API:** contract tests against `openapi.yaml`.
- **LLM:** recorded fixtures for deterministic CI. An eval set (AIENG1000x plus 2 others) is scored on rules: every mission has a 10-min version, ≤ 60 min, a finish criterion, and a project per station.
- **E2E:** Playwright runs the wizard with `NullLLM` (entry by hand) and with fixtures.
- **Tone:** banned-phrase lint plus an LLM-judge eval on all instructor copy.

## R14 · Telegram library (unit 001)
- **Options:** python-telegram-bot · aiogram.
- **Choice:** aiogram 3 in webhook mode behind the `ChannelAdapter` port.
- **Why:** async-native, so it fits FastAPI. Two-message nudges (a generic one with notification, then a silent detailed one) handle PQ-3.
