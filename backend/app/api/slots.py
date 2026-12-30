"""T036: /api/slots (implementation intentions, MO-2) and /api/holidays (LJ-2)."""

import uuid
from datetime import date, time
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session
from app.api.types import LocalTime
from app.auth import current_learner
from app.db.models import Learner, Slot
from app.domain.intention import intention
from app.services.availability import AvailabilityService, SlotStateError

router = APIRouter(prefix="/api", tags=["slots"])
DayTypeLit = Literal["working", "free"]
Text120 = Annotated[str, Field(max_length=120)]
Weekdays = Annotated[list[Annotated[int, Field(ge=0, le=6)]], Field(min_length=1, max_length=7)]


def _unique(days: list[int] | None) -> list[int] | None:
    if days is not None and len(set(days)) != len(days):
        raise ValueError("each weekday once")
    return sorted(days) if days is not None else None


class SlotOut(BaseModel):
    id: uuid.UUID | None
    day_type: DayTypeLit
    weekdays: list[int]
    week_index: int | None
    start_local: LocalTime
    length_min: int
    cue: str | None
    place: str | None
    state: Literal["suggested", "confirmed", "retired"]
    intention: str
    short: bool = False


def slot_out(**f: object) -> SlotOut:
    start = f["start_local"]
    assert isinstance(start, time)
    return SlotOut(intention=intention(f["cue"], start, f["place"]), **f)  # type: ignore[arg-type]


def _from_row(s: Slot) -> SlotOut:
    return slot_out(
        id=s.id,
        day_type=s.day_type,
        weekdays=s.weekdays,
        week_index=s.week_index,
        start_local=s.start_local,
        length_min=s.length_min,
        cue=s.cue,
        place=s.place,
        state=s.state,
    )


class SlotIn(BaseModel):
    day_type: DayTypeLit
    weekdays: Weekdays
    week_index: Annotated[int, Field(ge=0, le=3)] | None = None
    start_local: LocalTime
    length_min: Annotated[int, Field(ge=10, le=240)]
    cue: Text120 | None = None
    place: Text120 | None = None
    state: Literal["suggested", "confirmed"] = "confirmed"

    _days = field_validator("weekdays")(_unique)


class SlotPatch(BaseModel):
    weekdays: Weekdays | None = None
    start_local: LocalTime | None = None
    length_min: Annotated[int, Field(ge=10, le=240)] | None = None
    cue: Text120 | None = None
    place: Text120 | None = None
    state: Literal["suggested", "confirmed", "retired"] | None = None

    _days = field_validator("weekdays")(_unique)


class HolidayIO(BaseModel):
    date: date
    kind: Literal["holiday", "leave"]


@router.get("/slots", response_model=list[SlotOut])
async def list_slots(
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
) -> list[SlotOut]:
    return [_from_row(s) for s in await AvailabilityService(session).list_slots(learner.id)]


@router.post("/slots", response_model=SlotOut, status_code=201)
async def create_slot(
    body: SlotIn,
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
) -> SlotOut:
    slot = await AvailabilityService(session).add_slot(learner.id, body.model_dump())
    await session.commit()
    return _from_row(slot)


@router.patch("/slots/{slot_id}", response_model=SlotOut)
async def patch_slot(
    slot_id: uuid.UUID,
    body: SlotPatch,
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
) -> SlotOut:
    service = AvailabilityService(session)
    slot = await service.get_slot(learner.id, slot_id)
    if slot is None:
        raise HTTPException(404)
    changes = body.model_dump(exclude_unset=True)
    try:
        await service.update_slot(slot, changes)
    except SlotStateError as exc:
        raise HTTPException(409, "A retired slot can't come back; add a new one") from exc
    await session.commit()
    return _from_row(slot)


@router.get("/holidays", response_model=list[HolidayIO])
async def list_holidays(
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
) -> list[HolidayIO]:
    rows = await AvailabilityService(session).holidays(learner.id)
    return [HolidayIO(date=h.date, kind=h.kind) for h in rows]


@router.post("/holidays", response_model=HolidayIO, status_code=201)
async def mark_holiday(
    body: HolidayIO,
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
) -> HolidayIO:
    await AvailabilityService(session).mark_holiday(learner.id, body.date, body.kind)
    await session.commit()
    return body
