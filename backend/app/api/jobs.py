"""T023: job polling and cost confirmation (contracts/openapi.yaml: Job)."""

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from app.api.types import Usd
from app.auth import current_learner
from app.db.models import Learner
from app.jobs.queue import JobQueue
from app.jobs.states import InvalidTransition

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


class JobOut(BaseModel):
    id: uuid.UUID
    kind: str
    status: str
    est_cost_usd: Usd | None
    progress: dict[str, Any]
    result: dict[str, Any] | None
    error: str | None


def _queue(request: Request) -> JobQueue:
    queue: JobQueue = request.app.state.container.queue
    return queue


@router.get("/{job_id}", response_model=JobOut)
async def get_job(
    job_id: uuid.UUID,
    request: Request,
    learner: Learner = Depends(current_learner),  # noqa: B008
) -> JobOut:
    job = await _queue(request).get_for_learner(job_id, learner.id)
    if job is None:
        raise HTTPException(404)
    return JobOut.model_validate(job, from_attributes=True)


@router.post("/{job_id}/confirm", status_code=202)
async def confirm_job(
    job_id: uuid.UUID,
    request: Request,
    learner: Learner = Depends(current_learner),  # noqa: B008
) -> dict[str, str]:
    queue = _queue(request)
    if await queue.get_for_learner(job_id, learner.id) is None:
        raise HTTPException(404)
    try:
        await queue.confirm(job_id)
    except InvalidTransition as exc:
        raise HTTPException(409, "This job is not waiting for confirmation") from exc
    return {"status": "queued"}
