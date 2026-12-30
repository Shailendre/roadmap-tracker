"""T036: GET/PUT /api/me, the learner's profile (SC-1, G1, Q3)."""

from typing import Annotated, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session
from app.api.types import LocalTime
from app.auth import current_learner
from app.db.models import Learner

router = APIRouter(prefix="/api/me", tags=["me"])
LearnerType = Literal["professional", "student", "both"]


class LearnerOut(BaseModel):
    tz: str
    learner_type: LearnerType | None
    wake_local: LocalTime
    quiet_start_local: LocalTime
    after_work_gap_min: int


class LearnerIn(BaseModel):
    """Every field optional: what is omitted stays as it is."""

    tz: str | None = None
    learner_type: LearnerType | None = None
    wake_local: LocalTime | None = None
    quiet_start_local: LocalTime | None = None
    after_work_gap_min: Annotated[int, Field(ge=0, le=240)] | None = None

    @field_validator("tz")
    @classmethod
    def known_zone(cls, tz: str | None) -> str | None:
        if tz is not None:
            try:
                ZoneInfo(tz)
            except (ZoneInfoNotFoundError, ValueError) as exc:
                raise ValueError("unknown IANA time zone, e.g. Asia/Kolkata") from exc
        return tz


def to_out(learner: Learner) -> LearnerOut:
    return LearnerOut(
        tz=learner.tz,
        learner_type=learner.learner_type,
        wake_local=learner.wake_time,
        quiet_start_local=learner.quiet_start,
        after_work_gap_min=learner.after_work_gap_min,
    )


@router.get("", response_model=LearnerOut)
async def get_me(learner: Learner = Depends(current_learner)) -> LearnerOut:  # noqa: B008
    return to_out(learner)


@router.put("", response_model=LearnerOut)
async def put_me(
    body: LearnerIn,
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
) -> LearnerOut:
    row = await session.merge(learner)
    changes = body.model_dump(exclude_unset=True)
    mapping = {"wake_local": "wake_time", "quiet_start_local": "quiet_start"}
    for key, value in changes.items():
        if value is not None or key == "learner_type":
            setattr(row, mapping.get(key, key), value)
    if row.wake_time == row.quiet_start:
        raise HTTPException(422, "Wake time and quiet time must differ")
    await session.commit()
    return to_out(row)
