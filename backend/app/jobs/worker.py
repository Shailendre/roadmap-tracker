"""T023: the in-process worker loop (research R4).

One loop per process: claim a job, run its handler with a heartbeat running
alongside, then record the outcome. Handlers raise `JobFailed(code)` for expected
failures; anything else becomes `internal_error`, and its message is never stored
or logged (it may quote learner input).
"""

import asyncio
import contextlib
import socket
import uuid
from collections.abc import Awaitable, Callable, Mapping
from datetime import datetime, timedelta
from typing import Any

from app.adapters.clock import SystemClock
from app.domain.time import Clock
from app.jobs.queue import ClaimedJob, JobQueue
from app.logging import get_logger

log = get_logger("app.worker")


class JobFailed(Exception):
    def __init__(self, code: str, *, result: dict[str, Any] | None = None) -> None:
        super().__init__(code)
        self.code = code
        self.result = result


class JobContext:
    def __init__(self, queue: JobQueue, job: ClaimedJob, worker_id: str) -> None:
        self._queue, self._job, self._worker = queue, job, worker_id

    async def progress(self, done: int, total: int, current: str) -> None:
        await self._queue.progress(
            self._job.id, done=done, total=total, current=current, worker=self._worker
        )


Handler = Callable[[ClaimedJob, JobContext], Awaitable[dict[str, Any]]]


class Worker:
    def __init__(
        self,
        queue: JobQueue,
        handlers: Mapping[str, Handler],
        *,
        worker_id: str | None = None,
        poll_s: float = 1.0,
        heartbeat_s: float = 15.0,
        stale_after: timedelta = timedelta(minutes=2),
        clock: Clock | None = None,
    ) -> None:
        self.queue = queue
        self.handlers = handlers
        self.worker_id = worker_id or f"{socket.gethostname()}:{uuid.uuid4().hex[:8]}"
        self.poll_s = poll_s
        self.heartbeat_s = heartbeat_s
        self.stale_after = stale_after
        self._clock = clock or SystemClock()
        self.last_beat: datetime | None = None  # read by /readyz

    async def run_once(self) -> bool:
        """Run at most one job. Returns False when the queue was empty."""
        job = await self.queue.claim(self.worker_id)
        if job is None:
            return False
        extra = {"job_id": str(job.id), "job_kind": job.kind, "attempt": job.attempts}
        log.info("job.started", extra=extra)
        beat = asyncio.create_task(self._heartbeat(job.id))
        try:
            handler = self.handlers.get(job.kind)
            if handler is None:
                raise JobFailed("no_handler")
            result = await handler(job, JobContext(self.queue, job, self.worker_id))
        except JobFailed as failure:
            await self.queue.fail(
                job.id, failure.code, worker=self.worker_id, result=failure.result
            )
            log.info("job.failed", extra={**extra, "reason": failure.code})
        except Exception:
            await self.queue.fail(job.id, "internal_error", worker=self.worker_id)
            log.exception("job.crashed", extra=extra)
        else:
            await self.queue.succeed(job.id, result, worker=self.worker_id)
            log.info("job.succeeded", extra=extra)
        finally:
            beat.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await beat
        return True

    async def run_forever(self, stop: asyncio.Event) -> None:
        log.info("worker.started")
        while not stop.is_set():
            self.last_beat = self._clock.now()
            try:
                await self.queue.reap(stale_after=self.stale_after)
                if await self.run_once():
                    continue
            except Exception:  # keep the loop alive (e.g. a DB blip); the reaper recovers jobs
                log.exception("worker.loop_error")
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(stop.wait(), self.poll_s)
        log.info("worker.stopped")

    async def _heartbeat(self, job_id: uuid.UUID) -> None:
        while True:
            await asyncio.sleep(self.heartbeat_s)
            await self.queue.heartbeat(job_id, self.worker_id)
