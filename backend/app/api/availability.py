"""T036: /api/availability (versioned week) and /api/availability/suggest-slots (FR-001, FR-002)."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import clock, db_session
from app.api.slots import SlotOut, slot_out
from app.api.types import LocalTime
from app.auth import current_learner
from app.db.models import Learner
from app.domain.time import Clock, local_date
from app.domain.week import Commitment, Week, WorkBlock
from app.services.availability import AvailabilityService, StoredWeek

router = APIRouter(prefix="/api/availability", tags=["availability"])
Minutes = Annotated[int, Field(ge=0, le=360)]
WeekIndex = Annotated[int, Field(ge=0, le=3)]
Weekday = Annotated[int, Field(ge=0, le=6)]


class WorkBlockIO(BaseModel):
    week_index: WeekIndex = 0
    weekday: Weekday
    start_local: LocalTime
    end_local: LocalTime
    commute_before_min: Minutes = 0
    commute_after_min: Minutes = 0
    late_until_local: LocalTime | None = None


class CommitmentIO(BaseModel):
    week_index: WeekIndex | None = None
    weekday: Weekday
    start_local: LocalTime
    end_local: LocalTime
    label: Annotated[str, Field(max_length=60)] | None = None  # optional (PQ-1)


class AvailabilityIn(BaseModel):
    pattern_weeks: Annotated[int, Field(ge=1, le=4)] = 1
    pattern_anchor: date
    work_blocks: Annotated[list[WorkBlockIO], Field(max_length=28)] = []
    commitments: Annotated[list[CommitmentIO], Field(max_length=100)] = []


class AvailabilityOut(AvailabilityIn):
    version: int
    effective_from: date | None


def today_for(learner: Learner, clk: Clock) -> date:
    return local_date(clk.now(), learner.tz)


def to_week(body: AvailabilityIn) -> Week:
    try:
        return Week(
            pattern_anchor=body.pattern_anchor,
            pattern_weeks=body.pattern_weeks,
            work_blocks=tuple(
                WorkBlock(
                    b.week_index,
                    b.weekday,
                    b.start_local,
                    b.end_local,
                    b.commute_before_min,
                    b.commute_after_min,
                    b.late_until_local,
                )
                for b in body.work_blocks
            ),
            commitments=tuple(
                Commitment(c.weekday, c.start_local, c.end_local, c.week_index, c.label)
                for c in body.commitments
            ),
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


def to_out(stored: StoredWeek) -> AvailabilityOut:
    w = stored.week
    return AvailabilityOut(
        version=stored.version,
        effective_from=stored.effective_from,
        pattern_weeks=w.pattern_weeks,
        pattern_anchor=w.pattern_anchor,
        work_blocks=[
            WorkBlockIO(
                week_index=b.week_index,
                weekday=b.weekday,
                start_local=b.start,
                end_local=b.end,
                commute_before_min=b.commute_before_min,
                commute_after_min=b.commute_after_min,
                late_until_local=b.late_until,
            )
            for b in w.work_blocks
        ],
        commitments=[
            CommitmentIO(
                week_index=c.week_index,
                weekday=c.weekday,
                start_local=c.start,
                end_local=c.end,
                label=c.label,
            )
            for c in w.commitments
        ],
    )


@router.get("", response_model=AvailabilityOut)
async def get_availability(
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
    clk: Clock = Depends(clock),  # noqa: B008
) -> AvailabilityOut:
    return to_out(await AvailabilityService(session).current(learner.id, today_for(learner, clk)))


@router.put("", response_model=AvailabilityOut)
async def put_availability(
    body: AvailabilityIn,
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
    clk: Clock = Depends(clock),  # noqa: B008
) -> AvailabilityOut:
    stored = await AvailabilityService(session).save(
        learner.id, to_week(body), today_for(learner, clk)
    )
    await session.commit()
    return to_out(stored)


@router.post("/suggest-slots", response_model=list[SlotOut])
async def suggest_slots(
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
    clk: Clock = Depends(clock),  # noqa: B008
) -> list[SlotOut]:
    suggestions = await AvailabilityService(session).suggest(learner, today_for(learner, clk))
    return [
        slot_out(
            id=None,
            day_type=s.day_type,
            weekdays=list(s.weekdays),
            week_index=s.week_index,
            start_local=s.start,
            length_min=s.length_min,
            cue=None,
            place=None,
            state="suggested",
            short=s.short,
        )
        for s in suggestions
    ]
