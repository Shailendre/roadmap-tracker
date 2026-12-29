"""T025: liveness and readiness (design §8).

/healthz: the process is up (no dependencies; used by Fly's restart check).
/readyz:  the DB answers, migrations are at head, and the worker loop beat recently.
"""

import asyncio
from datetime import timedelta
from functools import cache
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.logging import get_logger

log = get_logger("app.health")
router = APIRouter(include_in_schema=False)
BACKEND = Path(__file__).resolve().parents[2]
WORKER_SILENT_AFTER = timedelta(seconds=30)


@cache
def migration_heads() -> frozenset[str]:
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "migrations"))
    return frozenset(ScriptDirectory.from_config(cfg).get_heads())


@router.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/readyz")
async def readyz(request: Request) -> JSONResponse:
    container = request.app.state.container
    checks = {"db": "down", "migrations": "unknown", "worker": "disabled"}
    try:
        async with asyncio.timeout(2), container.engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
            checks["db"] = "ok"
            versions = set(
                (await conn.execute(text("SELECT version_num FROM alembic_version"))).scalars()
            )
            checks["migrations"] = "ok" if versions == migration_heads() else "behind"
    except Exception:  # any failure means "not ready"; details stay out of the response
        log.warning("readyz.check_failed", extra={"reason": checks["db"]})
    if container.worker is not None:
        beat = container.worker.last_beat
        fresh = beat is not None and container.clock.now() - beat < WORKER_SILENT_AFTER
        checks["worker"] = "ok" if fresh else "silent"
    ready = checks["db"] == "ok" and checks["migrations"] == "ok" and checks["worker"] != "silent"
    return JSONResponse(
        {"status": "ready" if ready else "not_ready", "checks": checks},
        status_code=200 if ready else 503,
    )
