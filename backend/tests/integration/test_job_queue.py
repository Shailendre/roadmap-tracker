"""T022: the Postgres job queue (R4): SKIP LOCKED claims, reaper, transitions."""

import asyncio
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.adapters.clock import FrozenClock
from app.db.repo import LearnerRepo
from app.jobs.queue import JobQueue
from app.jobs.states import InvalidTransition

T0 = datetime(2027, 1, 4, 14, 30, tzinfo=UTC)


@pytest.fixture
async def learner_id(sessionmaker: async_sessionmaker) -> uuid.UUID:  # type: ignore[type-arg]
    async with sessionmaker() as s:
        learner = await LearnerRepo(s).get_or_create(uuid.uuid4())
        await s.commit()
    return learner.id


@pytest.fixture
def clock() -> FrozenClock:
    return FrozenClock(T0)


@pytest.fixture
def queue(sessionmaker: async_sessionmaker, clock: FrozenClock) -> JobQueue:  # type: ignore[type-arg]
    return JobQueue(sessionmaker, clock)


async def test_enqueue_then_claim(queue: JobQueue, learner_id: uuid.UUID) -> None:
    job_id = await queue.enqueue(learner_id, "instructor_names", {"goal": "g"})
    claimed = await queue.claim("w1")
    assert claimed is not None and claimed.id == job_id
    job = await queue.get(job_id)
    assert (job.status, job.attempts, job.locked_by) == ("running", 1, "w1")
    assert job.started_at == T0 and job.heartbeat_at == T0
    assert await queue.claim("w2") is None


async def test_claims_are_oldest_first(
    queue: JobQueue, learner_id: uuid.UUID, clock: FrozenClock
) -> None:
    first = await queue.enqueue(learner_id, "instructor_names", {})
    clock.advance(seconds=1)
    await queue.enqueue(learner_id, "instructor_names", {})
    claimed = await queue.claim("w1")
    assert claimed is not None and claimed.id == first


async def test_two_workers_never_claim_the_same_job(queue: JobQueue, learner_id: uuid.UUID) -> None:
    ids = {await queue.enqueue(learner_id, "instructor_names", {}) for _ in range(20)}

    async def drain(worker: str) -> list[uuid.UUID]:
        got = []
        while (job := await queue.claim(worker)) is not None:
            got.append(job.id)
            await asyncio.sleep(0)
        return got

    a, b, c = await asyncio.gather(drain("w1"), drain("w2"), drain("w3"))
    claimed = a + b + c
    assert len(claimed) == len(set(claimed)) == 20
    assert set(claimed) == ids


async def test_reaper_requeues_only_stale_running_jobs(
    queue: JobQueue, learner_id: uuid.UUID, clock: FrozenClock
) -> None:
    stale = await queue.enqueue(learner_id, "instructor_names", {})
    await queue.claim("dead-worker")
    clock.advance(minutes=4)
    fresh = await queue.enqueue(learner_id, "instructor_names", {})
    await queue.claim("live-worker")
    clock.advance(minutes=2)  # stale: 6 min without a heartbeat; fresh: 2 min
    assert await queue.reap(stale_after=timedelta(minutes=5)) == 1
    s, f = await queue.get(stale), await queue.get(fresh)
    assert (s.status, s.locked_by) == ("queued", None)
    assert f.status == "running"


async def test_heartbeat_keeps_a_job_alive(
    queue: JobQueue, learner_id: uuid.UUID, clock: FrozenClock
) -> None:
    job_id = await queue.enqueue(learner_id, "instructor_names", {})
    await queue.claim("w1")
    clock.advance(minutes=4)
    await queue.heartbeat(job_id, "w1")
    clock.advance(minutes=4)
    assert await queue.reap(stale_after=timedelta(minutes=5)) == 0


async def test_a_reaped_job_cannot_be_finished_by_its_old_worker(
    queue: JobQueue, learner_id: uuid.UUID, clock: FrozenClock
) -> None:
    job_id = await queue.enqueue(learner_id, "instructor_names", {})
    await queue.claim("w1")
    clock.advance(minutes=10)
    await queue.reap(stale_after=timedelta(minutes=5))
    await queue.claim("w2")
    with pytest.raises(InvalidTransition):
        await queue.succeed(job_id, {"x": 1}, worker="w1")
    await queue.succeed(job_id, {"x": 1}, worker="w2")


async def test_progress_success_and_failure(queue: JobQueue, learner_id: uuid.UUID) -> None:
    ok = await queue.enqueue(learner_id, "breakdown", {})
    await queue.claim("w1")
    await queue.progress(ok, done=2, total=5, current="Station 3", worker="w1")
    assert (await queue.get(ok)).progress == {"done": 2, "total": 5, "current": "Station 3"}
    await queue.succeed(ok, {"stations": []}, worker="w1")
    job = await queue.get(ok)
    assert (job.status, job.result, job.finished_at) == ("succeeded", {"stations": []}, T0)

    bad = await queue.enqueue(learner_id, "breakdown", {})
    await queue.claim("w1")
    await queue.fail(bad, "invalid_output", worker="w1")
    assert (await queue.get(bad)).status == "failed"
    await queue.retry(bad)
    assert (await queue.get(bad)).status == "queued"


async def test_confirm_and_cancel_flow(queue: JobQueue, learner_id: uuid.UUID) -> None:
    a = await queue.enqueue(learner_id, "breakdown", {}, status="awaiting_confirm")
    b = await queue.enqueue(learner_id, "breakdown", {}, status="awaiting_confirm")
    await queue.confirm(a)
    await queue.cancel(b)
    assert (await queue.get(a)).status == "queued"
    assert (await queue.get(b)).status == "cancelled"
    with pytest.raises(InvalidTransition):
        await queue.confirm(a)  # already queued
    with pytest.raises(InvalidTransition):
        await queue.confirm(b)  # cancelled is terminal


async def test_enqueue_rejects_states_that_are_not_entry_states(
    queue: JobQueue, learner_id: uuid.UUID
) -> None:
    with pytest.raises(ValueError):
        await queue.enqueue(learner_id, "breakdown", {}, status="running")


async def test_a_job_that_keeps_killing_workers_fails_instead_of_looping(
    queue: JobQueue, learner_id: uuid.UUID, clock: FrozenClock
) -> None:
    job_id = await queue.enqueue(learner_id, "breakdown", {})
    for _ in range(3):
        assert await queue.claim("w") is not None
        clock.advance(minutes=10)
        await queue.reap(stale_after=timedelta(minutes=5))
    job = await queue.get(job_id)
    assert (job.status, job.error) == ("failed", "worker_lost")
