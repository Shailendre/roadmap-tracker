"""T023 (jobs API) and T025 (/readyz), through the real app factory."""

import asyncio
import time
import uuid
from collections.abc import AsyncIterator, Iterator
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from app.adapters.clock import SystemClock
from app.ai.null_adapter import NullLLM
from app.auth import TokenVerifier
from app.container import Container
from app.db.repo import LearnerRepo
from app.db.session import make_engine, make_sessionmaker
from app.jobs.handlers import build_handlers
from app.jobs.queue import JobQueue
from app.jobs.worker import Worker
from app.main import create_app
from tests.support.openapi import assert_conforms
from tests.support.tokens import ALLOWED, ISSUER, StaticKeys, TokenFactory

tokens = TokenFactory()
ME = uuid.uuid4()


def make_container(db_url: str) -> Container:
    """Built inside the app's own event loop (asyncpg connections are loop-bound)."""
    engine = make_engine(db_url, pool_size=2)
    sm = make_sessionmaker(engine)
    queue = JobQueue(sm, SystemClock())
    return Container(
        engine=engine,
        sessionmaker=sm,
        verifier=TokenVerifier(
            keys=StaticKeys(tokens.public_key), issuer=ISSUER, allowed_email=ALLOWED
        ),
        llm=NullLLM(),
        queue=queue,
        worker=Worker(queue, build_handlers(NullLLM()), worker_id="test", poll_s=0.05),
        clock=SystemClock(),
    )


@pytest.fixture
def queue(sessionmaker: async_sessionmaker) -> JobQueue:  # type: ignore[type-arg]
    """The test's own handle on the same database."""
    return JobQueue(sessionmaker, SystemClock())


@pytest.fixture
def client(migrated_db: str, engine: AsyncEngine) -> Iterator[TestClient]:
    with TestClient(create_app(container_factory=lambda: make_container(migrated_db))) as c:
        yield c


def auth(sub: uuid.UUID = ME) -> dict[str, str]:
    return {"Authorization": f"Bearer {tokens.mint(sub=str(sub))}"}


@pytest.fixture
async def my_learner(sessionmaker: async_sessionmaker) -> AsyncIterator[uuid.UUID]:  # type: ignore[type-arg]
    async with sessionmaker() as s:
        learner = await LearnerRepo(s).get_or_create(ME)
        await s.commit()
    yield learner.id


async def test_poll_my_job(client: TestClient, queue: JobQueue, my_learner: uuid.UUID) -> None:
    job_id = await queue.enqueue(
        my_learner, "breakdown", {}, status="awaiting_confirm", est_cost_usd=Decimal("1.25")
    )
    r = client.get(f"/api/jobs/{job_id}", headers=auth())
    assert r.status_code == 200
    assert_conforms(r, "get", "/jobs/{id}")
    body = r.json()
    assert body["id"] == str(job_id)
    assert (body["kind"], body["status"], body["result"], body["error"]) == (
        "breakdown",
        "awaiting_confirm",
        None,
        None,
    )
    assert "payload" not in body  # inputs are never echoed back


async def test_someone_elses_job_is_404(
    client: TestClient, queue: JobQueue, sessionmaker: async_sessionmaker
) -> None:
    async with sessionmaker() as s:
        other = await LearnerRepo(s).get_or_create(uuid.uuid4())
        await s.commit()
    job_id = await queue.enqueue(other.id, "breakdown", {})
    assert client.get(f"/api/jobs/{job_id}", headers=auth()).status_code == 404


async def test_confirm_moves_a_job_to_the_queue_and_the_worker_runs_it(
    client: TestClient, queue: JobQueue, my_learner: uuid.UUID
) -> None:
    job_id = await queue.enqueue(
        my_learner,
        "instructor_names",
        {"goal": "AI engineer", "kind": "technical"},
        status="awaiting_confirm",
    )
    r = client.post(f"/api/jobs/{job_id}/confirm", headers=auth())
    assert r.status_code == 202
    assert_conforms(r, "post", "/jobs/{id}/confirm")
    again = client.post(f"/api/jobs/{job_id}/confirm", headers=auth())
    assert again.status_code == 409  # no longer awaiting confirmation

    for _ in range(100):  # the in-process worker picks it up
        status = client.get(f"/api/jobs/{job_id}", headers=auth()).json()["status"]
        if status not in ("queued", "running"):
            break
        await asyncio.sleep(0.02)
    assert client.get(f"/api/jobs/{job_id}", headers=auth()).json()["error"] == "ai_unavailable"


def test_jobs_need_auth(client: TestClient) -> None:
    assert client.get(f"/api/jobs/{uuid.uuid4()}").status_code == 401


def test_readyz_reports_db_migrations_and_worker(client: TestClient) -> None:
    time.sleep(0.1)  # let the worker loop beat once
    r = client.get("/readyz")
    assert r.status_code == 200, r.text
    assert r.json() == {
        "status": "ready",
        "checks": {"db": "ok", "migrations": "ok", "worker": "ok"},
    }


async def test_readyz_fails_when_migrations_are_behind(
    client: TestClient, engine: AsyncEngine
) -> None:
    async with engine.begin() as conn:
        head = (await conn.execute(text("SELECT version_num FROM alembic_version"))).scalar_one()
        await conn.execute(text("UPDATE alembic_version SET version_num = 'old'"))
    try:
        r = client.get("/readyz")
        assert r.status_code == 503
        assert r.json()["checks"]["migrations"] == "behind"
    finally:
        async with engine.begin() as conn:
            await conn.execute(text("UPDATE alembic_version SET version_num = :v"), {"v": head})
