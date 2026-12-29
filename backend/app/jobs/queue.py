"""T023: the Postgres job queue (research R4).

- `claim` picks the oldest queued job with `FOR UPDATE SKIP LOCKED`, so concurrent
  workers never take the same job.
- Workers heartbeat; `reap` puts a job back in the queue when its worker has gone
  silent, or fails it once it has used up its attempts (so a poison job can't loop).
- Every status change is a guarded UPDATE (expected status, and the owning worker
  where relevant). The state machine lives in `states.py`.
"""

import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import AiJob
from app.domain.time import Clock
from app.jobs.states import TRANSITIONS, InvalidTransition

ENTRY_STATES = frozenset({"estimating", "queued", "awaiting_confirm", "blocked_cap"})
MAX_ATTEMPTS = 3


@dataclass(frozen=True)
class ClaimedJob:
    id: uuid.UUID
    learner_id: uuid.UUID
    roadmap_id: uuid.UUID | None
    kind: str
    payload: dict[str, Any]
    attempts: int


class JobQueue:
    def __init__(self, sessionmaker: async_sessionmaker[AsyncSession], clock: Clock) -> None:
        self._sm = sessionmaker
        self._clock = clock

    async def enqueue(
        self,
        learner_id: uuid.UUID,
        kind: str,
        payload: dict[str, Any],
        *,
        roadmap_id: uuid.UUID | None = None,
        status: str = "queued",
        est_cost_usd: Any = None,
        model: str | None = None,
    ) -> uuid.UUID:
        if status not in ENTRY_STATES:
            raise ValueError(f"a job cannot start as {status}")
        now = self._clock.now()
        job = AiJob(
            learner_id=learner_id,
            roadmap_id=roadmap_id,
            kind=kind,
            status=status,
            payload=payload,
            est_cost_usd=est_cost_usd,
            model=model,
            created_at=now,
            updated_at=now,
        )
        async with self._sm() as s:
            s.add(job)
            await s.commit()
        return job.id

    async def get(self, job_id: uuid.UUID) -> AiJob:
        async with self._sm() as s:
            return (await s.execute(select(AiJob).where(AiJob.id == job_id))).scalar_one()

    async def get_for_learner(self, job_id: uuid.UUID, learner_id: uuid.UUID) -> AiJob | None:
        async with self._sm() as s:
            stmt = select(AiJob).where(AiJob.id == job_id, AiJob.learner_id == learner_id)
            return (await s.execute(stmt)).scalar_one_or_none()

    async def claim(self, worker: str) -> ClaimedJob | None:
        now = self._clock.now()
        oldest = (
            select(AiJob.id)
            .where(AiJob.status == "queued")
            .order_by(AiJob.created_at)
            .limit(1)
            .with_for_update(skip_locked=True)
            .scalar_subquery()
        )
        stmt = (
            update(AiJob)
            .where(AiJob.id == oldest)
            .values(
                status="running",
                locked_by=worker,
                heartbeat_at=now,
                started_at=func.coalesce(AiJob.started_at, now),
                attempts=AiJob.attempts + 1,
                updated_at=now,
            )
            .returning(
                AiJob.id,
                AiJob.learner_id,
                AiJob.roadmap_id,
                AiJob.kind,
                AiJob.payload,
                AiJob.attempts,
            )
        )
        async with self._sm() as s:
            row = (await s.execute(stmt)).one_or_none()
            await s.commit()
        return ClaimedJob(*row) if row else None

    async def heartbeat(self, job_id: uuid.UUID, worker: str) -> None:
        await self._move(job_id, {"running"}, "running", worker=worker)

    async def progress(
        self, job_id: uuid.UUID, *, done: int, total: int, current: str, worker: str
    ) -> None:
        await self._move(
            job_id,
            {"running"},
            "running",
            worker=worker,
            progress={"done": done, "total": total, "current": current},
        )

    async def succeed(self, job_id: uuid.UUID, result: dict[str, Any], *, worker: str) -> None:
        await self._move(
            job_id,
            {"running"},
            "succeeded",
            worker=worker,
            result=result,
            finished_at=self._clock.now(),
            locked_by=None,
        )

    async def fail(
        self,
        job_id: uuid.UUID,
        error: str,
        *,
        worker: str,
        result: dict[str, Any] | None = None,
    ) -> None:
        await self._move(
            job_id,
            {"running"},
            "failed",
            worker=worker,
            error=error,
            result=result,
            finished_at=self._clock.now(),
            locked_by=None,
        )

    async def confirm(self, job_id: uuid.UUID) -> None:
        await self._move(job_id, {"awaiting_confirm"}, "queued")

    async def cancel(self, job_id: uuid.UUID) -> None:
        await self._move(job_id, {"awaiting_confirm"}, "cancelled")

    async def retry(self, job_id: uuid.UUID) -> None:
        await self._move(job_id, {"failed"}, "queued", error=None, finished_at=None)

    async def reap(self, *, stale_after: timedelta) -> int:
        now = self._clock.now()
        stale = (AiJob.status == "running", AiJob.heartbeat_at < now - stale_after)
        async with self._sm() as s:
            failed = await s.execute(
                update(AiJob)
                .where(*stale, AiJob.attempts >= MAX_ATTEMPTS)
                .values(
                    status="failed",
                    error="worker_lost",
                    locked_by=None,
                    finished_at=now,
                    updated_at=now,
                )
                .returning(AiJob.id)
            )
            requeued = await s.execute(
                update(AiJob)
                .where(*stale)
                .values(status="queued", locked_by=None, updated_at=now)
                .returning(AiJob.id)
            )
            await s.commit()
            return len(failed.all()) + len(requeued.all())

    async def _move(
        self,
        job_id: uuid.UUID,
        expected: Iterable[str],
        target: str,
        *,
        worker: str | None = None,
        **values: Any,
    ) -> None:
        expected = set(expected)
        assert all(target in TRANSITIONS[e] for e in expected), (expected, target)
        now: datetime = self._clock.now()
        if target == "running":
            values["heartbeat_at"] = now
        conditions = [AiJob.id == job_id, AiJob.status.in_(expected)]
        if worker is not None:
            conditions.append(AiJob.locked_by == worker)
        async with self._sm() as s:
            moved = await s.execute(
                update(AiJob)
                .where(*conditions)
                .values(status=target, updated_at=now, **values)
                .returning(AiJob.id)
            )
            if moved.one_or_none() is None:
                current = (
                    await s.execute(select(AiJob.status).where(AiJob.id == job_id))
                ).scalar_one_or_none()
                raise InvalidTransition(current or "missing", target)
            await s.commit()
