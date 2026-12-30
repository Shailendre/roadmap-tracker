#!/usr/bin/env bash
# Full-stack e2e (T074, T075): two throwaway backends on their own databases, one without AI
# (NullLLM) and one replaying recorded AI answers, then the Playwright specs that need them.
# Needs the local Supabase running (`supabase start`). Stops what it starts and drops its databases.
set -euo pipefail
cd "$(dirname "$0")/../.."
FRONTEND=$PWD
BACKEND_DIR=$FRONTEND/../backend
PG=${E2E_PG:-postgresql://postgres:postgres@127.0.0.1:54322}
SUPABASE_URL=${SUPABASE_URL:-http://127.0.0.1:54321}
LOGS=$(mktemp -d)
PIDS=()

dbs() { # create | drop
  (cd "$BACKEND_DIR" && uv run python -c "
import asyncio, asyncpg, sys
async def main():
    c = await asyncpg.connect('$PG/postgres')
    for name in ('e2e_null', 'e2e_ai'):
        await c.execute(f'DROP DATABASE IF EXISTS {name} WITH (FORCE)')
        if sys.argv[1] == 'create':
            await c.execute(f'CREATE DATABASE {name}')
    await c.close()
asyncio.run(main())" "$1")
}

cleanup() {
  for pid in "${PIDS[@]}"; do kill "$pid" 2>/dev/null || true; done
  dbs drop || true
  echo "backend logs: $LOGS"
}
trap cleanup EXIT

dbs create
start() { # name port adapter: each backend allows its own email, so the specs never share a sign-in
  local url="postgresql+asyncpg://postgres:postgres@${PG#postgresql://postgres:postgres@}/e2e_$1"
  (cd "$BACKEND_DIR" && DATABASE_URL=$url uv run alembic upgrade head > "$LOGS/$1-migrate.log" 2>&1)
  (cd "$BACKEND_DIR" && DATABASE_URL=$url SUPABASE_URL=$SUPABASE_URL ALLOWED_EMAIL=e2e-$1@example.com \
    LLM_ADAPTER=$3 LLM_FIXTURES_DIR=tests/fixtures/llm/aieng \
    exec uv run uvicorn app.main:app --host 127.0.0.1 --port "$2" > "$LOGS/$1.log" 2>&1) &
  PIDS+=($!)
}
start null 8011 null
start ai 8012 fixture
for port in 8011 8012; do
  for _ in $(seq 60); do curl -sf "127.0.0.1:$port/readyz" > /dev/null && break; sleep 0.5; done
done

E2E_EMAIL_NULL=e2e-null@example.com E2E_EMAIL_AI=e2e-ai@example.com E2E_API_NULL=http://127.0.0.1:8011 E2E_API_AI=http://127.0.0.1:8012 \
  npx playwright test setup-manual setup-ai "$@"
