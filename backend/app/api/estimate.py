"""T067: POST /roadmaps/{id}/estimate (what-if, nothing saved) and /accept (FR-007, FR-008)."""

import uuid
from datetime import date
from typing import Any, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import clock, db_session
from app.api.errors import Problem
from app.api.policy import PolicyIn
from app.api.roadmaps import owned_roadmap
from app.auth import current_learner
from app.db.models import Learner
from app.domain.time import Clock, local_date
from app.events import EventEmitter
from app.services.planning import NotReady, PlanningService, PolicyOverrideInvalid

router = APIRouter(prefix="/api/roadmaps", tags=["plan"])


class FixOut(BaseModel):
    kind: Literal["raise_working_target", "raise_free_target", "mark_optional", "move_target_date"]
    label: str
    finish_date: date
    patch: dict[str, Any]


class DayOut(BaseModel):
    date: date
    day_type: Literal["working", "free"]
    missions: list[str]
    minutes: int


class EstimateOut(BaseModel):
    total_minutes: int
    session_count: int
    weekly_load_min: int
    start_date: date
    finish_date: date
    basis: Literal["estimated", "mixed", "measured"]
    target_date: date | None
    achievable: bool | None
    fixes: list[FixOut]
    first_days: list[DayOut]


class FirstSessionOut(BaseModel):
    date: date
    start_local: str
    intention: str


class PlanOut(BaseModel):
    id: uuid.UUID
    version: int
    start_date: date
    finish_date: date
    total_minutes: int
    session_count: int
    first_session: FirstSessionOut


def _not_ready(exc: NotReady) -> Problem:
    return Problem(409, "The plan isn't ready yet", reasons=exc.reasons)


@router.post("/{roadmap_id}/estimate", response_model=EstimateOut)
async def post_estimate(
    roadmap_id: uuid.UUID,
    body: PolicyIn | None = None,
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
    clk: Clock = Depends(clock),  # noqa: B008
) -> EstimateOut:
    rm = await owned_roadmap(session, learner, roadmap_id)
    override = body.model_dump(exclude_none=True) if body else None
    try:
        view = await PlanningService(session, EventEmitter(session, clk)).estimate(
            learner, rm, today=local_date(clk.now(), learner.tz), override=override
        )
    except NotReady as exc:
        raise _not_ready(exc) from exc
    except PolicyOverrideInvalid as exc:
        raise Problem(422, "These plan rules need a few fixes", errors=exc.errors) from exc
    e = view.estimate
    return EstimateOut(
        total_minutes=e.total_minutes,
        session_count=e.session_count,
        weekly_load_min=e.weekly_load_min,
        start_date=e.start_date,
        finish_date=e.finish_date,
        basis=e.basis,
        target_date=view.target_date,
        achievable=view.achievable,
        fixes=[
            FixOut(kind=f.kind, label=f.label, finish_date=f.finish_date, patch=f.patch)
            for f in view.fixes
        ],
        first_days=[DayOut(**d.__dict__) for d in view.first_days],
    )


@router.post("/{roadmap_id}/accept", response_model=PlanOut)
async def post_accept(
    roadmap_id: uuid.UUID,
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
    clk: Clock = Depends(clock),  # noqa: B008
) -> PlanOut:
    rm = await owned_roadmap(session, learner, roadmap_id)
    try:
        accepted = await PlanningService(session, EventEmitter(session, clk)).accept(
            learner, rm, today=local_date(clk.now(), learner.tz)
        )
    except NotReady as exc:
        raise _not_ready(exc) from exc
    p = accepted.plan
    out = PlanOut(
        id=p.id,
        version=p.version,
        start_date=p.start_date,
        finish_date=p.finish_date,
        total_minutes=p.total_minutes,
        session_count=p.session_count,
        first_session=FirstSessionOut(**accepted.first_session.__dict__),
    )
    await session.commit()
    return out
