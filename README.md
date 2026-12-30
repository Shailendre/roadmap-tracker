# Learning Tracker

A learning tracker and journal: bring a roadmap, get a plan that fits your week, and keep at it with daily sessions.
How we build it (AI-DLC + Spec Kit, gates, audit log) is in [CLAUDE.md](CLAUDE.md). Unit 000 design: [specs/000-roadmap-to-plan](specs/000-roadmap-to-plan).

## Run it locally

Everything runs on your machine: Postgres and Auth from the Supabase CLI (in Podman), the FastAPI backend, and the Vite frontend. No AI key is needed (`LLM_ADAPTER=null`).

### What you need (once)

| Tool | Version | Install (macOS) |
|---|---|---|
| Podman | any recent | `brew install podman` |
| Supabase CLI | any recent | `brew install supabase/tap/supabase` |
| uv (Python 3.13) | any recent | `brew install uv` (uv fetches Python 3.13 itself) |
| Node.js | 22 | `brew install node@22` |

```sh
podman machine init --memory 6144      # once: the Supabase stack needs about 6 GiB
```

### First-time setup

Run from the repo root.

```sh
# 1. Containers: start the VM, and point the Supabase CLI at Podman's socket
podman machine start
export DOCKER_HOST="unix://$(podman machine inspect --format '{{.ConnectionInfo.PodmanSocket.Path}}')"

# 2. Local Supabase: Postgres :54322, Auth :54321, Studio :54323, Mailpit inbox :54324
supabase start

# 3. Backend settings (git-ignored). Then edit backend/.env:
#    set ALLOWED_EMAIL to the email you will sign in with; the defaults fit `supabase start`.
cp .env.example backend/.env

# 4. Frontend settings (git-ignored): the local Supabase URL and its publishable key
echo "VITE_SUPABASE_URL=http://127.0.0.1:54321" > frontend/.env.local
echo "VITE_SUPABASE_ANON_KEY=$(supabase status -o env | grep '^PUBLISHABLE_KEY=' | cut -d= -f2- | tr -d '"')" >> frontend/.env.local

# 5. Dependencies and database tables
(cd backend && uv sync && uv run alembic upgrade head)
(cd frontend && npm ci)
```

### Start the app

Use two terminals:

```sh
# Terminal 1: backend on http://127.0.0.1:8000
cd backend && uv run uvicorn app.main:app --reload

# Terminal 2: frontend on http://localhost:5173 (it forwards /api to the backend)
cd frontend && npm run dev
```

Open http://localhost:5173 and enter your `ALLOWED_EMAIL`. The sign-in email goes to **Mailpit** at http://127.0.0.1:54324: open it and click the link. Any other email is refused (single-user app).

Check that it works:
- http://127.0.0.1:8000/healthz: the backend is up
- http://127.0.0.1:8000/readyz: the database answers and migrations are at head (`503` means run `alembic upgrade head`)
- http://127.0.0.1:54323: Supabase Studio, to browse the tables

### What you can try now

1. **Your week** (`/setup`): office days and hours, commute, late days, commitments, wake and quiet times, time zone.
2. **Study slots** (`/setup/slots`): with office Mon–Fri 9:30–18:30 and a 60-minute commute, the suggestions are 8:00 pm on working days and 9:00 am on free days. Add a cue and place to see "After dinner, at 8:30 pm, I will study at my desk".
3. **Your roadmap** (`/setup/roadmap`): paste a roadmap, set the goal, the kind, your why and "I'm becoming…".
4. **Missions** (after saving the roadmap): "Break it down with AI" or "Enter it by hand". With `LLM_ADAPTER=null` the AI button switches you to entry by hand. Edit, split, merge, reorder or mark missions optional, then save.

5. **Plan rules** ("Next: your plan rules" after saving missions): daily targets, your confirmed slots (read-only), skips, the streak rule with its sentence, the quiz floor and the learning-time factor. Tick "Looks right" on each, then save.

6. **Finish date** ("Next: your finish date" after saving the rules): the estimate, the target-date verdict with one-tap fixes, a what-if for the daily targets and the first two weeks.
7. **Instructor** ("Next: your instructor"): three suggested names with reasons (with AI), or type your own, and a tone: gentle, balanced or strict. The name then shows at the top of every roadmap page.
8. **Review** ("Next: review your plan"): everything at a glance. "Accept this plan" makes the roadmap active and names your first session with your instructor.

To see the AI path without an API key, run the backend with the recorded breakdown:
`LLM_ADAPTER=fixture LLM_FIXTURES_DIR=$PWD/tests/fixtures/llm/aieng uv run uvicorn app.main:app --reload` (from `backend/`). It always returns the same sample breakdown.

The hand checks for every scenario are in [quickstart.md](specs/000-roadmap-to-plan/quickstart.md). Steps that are not built yet are marked open in [tasks.md](specs/000-roadmap-to-plan/tasks.md).

### Every day after that

```sh
podman machine start
export DOCKER_HOST="unix://$(podman machine inspect --format '{{.ConnectionInfo.PodmanSocket.Path}}')"
supabase start
(cd backend && uv run alembic upgrade head)   # picks up new migrations after a pull
```
Then start the backend and frontend as above. After a pull, also run `uv sync` and `npm ci` if the dependencies changed.

### Run the tests

```sh
cd backend
uv run pytest                 # unit, property, API and DB tests (DB tests skip if Postgres is not up)
uv run ruff check . && uv run mypy && uv run lint-imports

cd ../frontend
npm test                      # component tests
npm run e2e                   # browser test at phone size (builds and serves the app itself)
npm run e2e:full              # the whole wizard, with and without AI, on throwaway backends
                              # (needs `supabase start`; uses ports 8011, 8012 and 4173)
npm run lint && npm run typecheck
```
DB tests use their own throwaway `app_test` database, so your local data is never touched.

### Stop everything

```sh
# Ctrl-C in both terminals, then:
supabase stop                 # keeps your data; `supabase stop --no-backup` wipes it
podman machine stop
```

### Optional: real AI

In `backend/.env`, set `LLM_ADAPTER=claude` and `ANTHROPIC_API_KEY=…`. Each roadmap has a lifetime AI cap of $10 (D7). Never commit `.env`.

### If something goes wrong

| Symptom | Fix |
|---|---|
| `supabase start` says it can't connect to Docker | Export `DOCKER_HOST` in this terminal (step 1). Each new terminal needs it. |
| `supabase start` fails on the analytics or vector service | It is already off in `supabase/config.toml`, because Podman has no Docker socket for it. Run `supabase stop`, then start again. |
| The page says "Setup needed" | `frontend/.env.local` is missing or empty: redo step 4, then restart `npm run dev`. |
| The magic link signs you straight back out, or "This app is private…"; the backend log shows `403` on `/api/me` | The email you signed in with isn't `ALLOWED_EMAIL` in `backend/.env`. Fix it, then **restart** the backend: `--reload` does not reload `.env`. |
| No sign-in email | Look in Mailpit (http://127.0.0.1:54324), not your real inbox. |
| API calls fail with 500 and `readyz` is 503 | Run `cd backend && uv run alembic upgrade head`. |
| An AI breakdown fails at once though `LLM_ADAPTER` is `fixture` or `claude` | Another backend on the same database (for example an old one with `LLM_ADAPTER=null`) took the job: every backend's worker shares one job queue. Run one backend per database. |
| Port already in use (8000, 5173, 543xx) | Stop the other process, or `supabase stop` an old stack. |
