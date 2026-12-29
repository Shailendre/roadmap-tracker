# Quickstart: checking unit 000 acceptance scenarios by hand

Prerequisites: `supabase start` (local Postgres + Auth), `uv run uvicorn app.main:app --reload`, `npm run dev` in `frontend/`.

Local containers run on **Podman** (no Docker Desktop):
```sh
podman machine start                       # once per boot (VM has 6 GiB for the Supabase stack)
export DOCKER_HOST="unix://$(podman machine inspect --format '{{.ConnectionInfo.PodmanSocket.Path}}')"
supabase start                             # Postgres 17 :54322, Auth :54321, Mailpit inbox :54324
cd backend && uv run alembic upgrade head
```
`[analytics]` is off in `supabase/config.toml`: its log collector needs the Docker socket mounted, which Podman does not offer. Magic-link emails land in Mailpit (http://127.0.0.1:54324). Put the local publishable key in `frontend/.env.local` (`supabase status -o env`, `PUBLISHABLE_KEY`). DB tests use a throwaway `app_test` database and skip when no Postgres is reachable (CI sets `REQUIRE_DB=1`).
Set `LLM_ADAPTER=null` to test without AI, or `LLM_ADAPTER=claude` with `ANTHROPIC_API_KEY`.

| # | Scenario | Steps | Expected |
|---|---|---|---|
| 1 | Test 1 (US1-4) | Week: Mon–Fri 9:30–18:30, commute 60 min → Suggest slots | No working-day slot before 19:30; first suggestion 20:00 |
| 2 | Implementation intention (US1-5) | Confirm 20:30, cue "After dinner", place "at my desk" | Slot shows "After dinner, at 8:30 pm, I will study at my desk" |
| 3 | AI breakdown (US3-1) | Paste the AIENG1000x list → Break down | Progress shown; stations, each with a project; every mission has a 10-min version; all badges say *estimated*; cost ≤ $0.50 |
| 4 | Manual path (US3-3, SC-005) | `LLM_ADAPTER=null`, then enter 2 stations and 5 missions by hand | The wizard completes to an accepted plan with a finish date |
| 5 | Policy and streak sentence (US4) | Pick rule b | The sentence reads: "Every missed day restarts your streak. Your best streak is always kept." |
| 6 | Estimate and fixes (US5-2) | Set a target date 2 weeks before the shown finish | "Not achievable", and up to 3 fixes, each with a date; applying one updates within 2 s |
| 7 | Instructor (US6) | Suggest names → pick one, tone strict | The name appears in the header of every roadmap page |
| 8 | Test 7 (US8-1) | Create a second roadmap | The wizard skips the week; it has its own instructor; activating it makes the first one inactive |
| 9 | Budget (US9) | Set the cap to $0.05, then run a breakdown | 402 with the manual path offered; non-AI features work |
| 10 | Plan change (US7) | "Add a week on RAG before agents" | A preview with the finish-date delta; nothing changes until Apply; done missions untouched |
