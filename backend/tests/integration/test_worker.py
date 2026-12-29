"""T023: the worker loop: runs handlers, records outcomes, heartbeats, and the
Checkpoint F demo (a job runs end to end with NullLLM)."""

import asyncio
import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.adapters.clock import FrozenClock, SystemClock
from app.ai.null_adapter import NullLLM
from app.db.repo import LearnerRepo
from app.jobs.handlers import build_handlers
from app.jobs.queue import ClaimedJob, JobQueue
from app.jobs.worker import JobContext, JobFailed, Worker


@pytest.fixture
async def learner_id(sessionmaker: async_sessionmaker) -> uuid.UUID:  # type: ignore[type-arg]
    async with sessionmaker() as s:
        learner = await LearnerRepo(s).get_or_create(uuid.uuid4())
        await s.commit()
    return learner.id


@pytest.fixture
def queue(sessionmaker: async_sessionmaker) -> JobQueue:  # type: ignore[type-arg]
    return JobQueue(sessionmaker, SystemClock())


async def test_success_stores_the_result(queue: JobQueue, learner_id: uuid.UUID) -> None:
    async def handler(job: ClaimedJob, ctx: JobContext) -> dict[str, object]:
        await ctx.progress(1, 1, "done")
        return {"echo": job.payload["x"]}

    job_id = await queue.enqueue(learner_id, "breakdown", {"x": 42})
    worker = Worker(queue, {"breakdown": handler}, worker_id="w1")
    assert await worker.run_once() is True
    job = await queue.get(job_id)
    assert (job.status, job.result) == ("succeeded", {"echo": 42})
    assert await worker.run_once() is False  # nothing left


async def test_job_failed_records_a_safe_error(queue: JobQueue, learner_id: uuid.UUID) -> None:
    async def handler(job: ClaimedJob, ctx: JobContext) -> dict[str, object]:
        raise JobFailed("invalid_output", result={"fallback": "manual"})

    job_id = await queue.enqueue(learner_id, "breakdown", {})
    await Worker(queue, {"breakdown": handler}, worker_id="w1").run_once()
    job = await queue.get(job_id)
    assert (job.status, job.error, job.result) == (
        "failed",
        "invalid_output",
        {"fallback": "manual"},
    )


async def test_unexpected_exception_fails_the_job_without_leaking_detail(
    queue: JobQueue, learner_id: uuid.UUID
) -> None:
    async def handler(job: ClaimedJob, ctx: JobContext) -> dict[str, object]:
        raise RuntimeError("secret roadmap text in a message")

    job_id = await queue.enqueue(learner_id, "breakdown", {})
    await Worker(queue, {"breakdown": handler}, worker_id="w1").run_once()
    job = await queue.get(job_id)
    assert (job.status, job.error) == ("failed", "internal_error")


async def test_unknown_kind_fails(queue: JobQueue, learner_id: uuid.UUID) -> None:
    job_id = await queue.enqueue(learner_id, "gap_sources", {})
    await Worker(queue, {}, worker_id="w1").run_once()
    assert (await queue.get(job_id)).error == "no_handler"


async def test_long_jobs_heartbeat(
    sessionmaker: async_sessionmaker,  # type: ignore[type-arg]
    learner_id: uuid.UUID,
) -> None:
    queue = JobQueue(sessionmaker, SystemClock())
    gate = asyncio.Event()

    async def handler(job: ClaimedJob, ctx: JobContext) -> dict[str, object]:
        await gate.wait()
        return {}

    job_id = await queue.enqueue(learner_id, "breakdown", {})
    worker = Worker(queue, {"breakdown": handler}, worker_id="w1", heartbeat_s=0.05)
    run = asyncio.create_task(worker.run_once())
    await asyncio.sleep(0.02)
    first = (await queue.get(job_id)).heartbeat_at
    await asyncio.sleep(0.15)
    later = (await queue.get(job_id)).heartbeat_at
    gate.set()
    await run
    assert first is not None and later is not None and later > first


async def test_run_forever_stops_on_signal_and_beats(queue: JobQueue) -> None:
    clock = FrozenClock(datetime(2027, 1, 4, tzinfo=UTC))
    worker = Worker(queue, {}, worker_id="w1", poll_s=0.01, clock=clock)
    stop = asyncio.Event()
    task = asyncio.create_task(worker.run_forever(stop))
    await asyncio.sleep(0.05)
    stop.set()
    await asyncio.wait_for(task, 1)
    assert worker.last_beat == clock.now()


async def test_checkpoint_f_a_job_runs_end_to_end_with_null_llm(
    queue: JobQueue, learner_id: uuid.UUID
) -> None:
    job_id = await queue.enqueue(
        learner_id, "instructor_names", {"goal": "Become an AI engineer", "kind": "technical"}
    )
    await Worker(queue, build_handlers(NullLLM()), worker_id="w1").run_once()
    job = await queue.get(job_id)
    # No AI: the job ends cleanly and tells the UI which manual path to offer.
    assert (job.status, job.error, job.result) == (
        "failed",
        "ai_unavailable",
        {"fallback": "type_name"},
    )
