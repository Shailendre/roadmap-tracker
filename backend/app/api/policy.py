"""T058: GET/PUT /roadmaps/{id}/policy (US4; PP-1 to PP-7, FR-005, FR-006, D23)."""

import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import clock, db_session
from app.api.errors import Problem
from app.api.roadmaps import owned_roadmap
from app.auth import current_learner
from app.db.models import Learner
from app.domain.policy import PolicyVersion, SkipPeriod, StreakRule, streak_sentence
from app.domain.time import Clock, local_date
from app.services.policy import PolicyInvalid, PolicyLocked, PolicyService

router = APIRouter(prefix="/api/roadmaps", tags=["policy"])
Int = Annotated[int, Field(ge=-10_000, le=10_000)]  # ranges are explained by the domain


class PolicyIn(BaseModel):
    """Every field optional: what is left out keeps its value. Read-only fields that a
    client sends back (version, sentence, start) are ignored."""

    model_config = ConfigDict(extra="ignore")
    working_target_min: Int | None = None
    free_target_min: Int | None = None
    skip_allowance: Int | None = None
    skip_period: SkipPeriod | None = None
    streak_rule: StreakRule | None = None
    quiz_floor: bool | None = None
    learning_factor: Annotated[float, Field(ge=-100, le=100)] | None = None
    assume_skips_used: bool | None = None


class PolicyOut(BaseModel):
    version: int
    effective_from: date | None
    working_target_min: int
    free_target_min: int
    skip_allowance: int
    skip_period: SkipPeriod
    streak_rule: StreakRule
    streak_rule_sentence: str
    quiz_floor: bool
    learning_factor: float
    assume_skips_used: bool


def to_out(v: PolicyVersion) -> PolicyOut:
    return PolicyOut(
        version=v.version,
        effective_from=v.effective_from,
        streak_rule_sentence=streak_sentence(v.policy),
        **v.policy.__dict__,
    )


@router.get("/{roadmap_id}/policy", response_model=PolicyOut)
async def get_policy(
    roadmap_id: uuid.UUID,
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
) -> PolicyOut:
    rm = await owned_roadmap(session, learner, roadmap_id)
    return to_out(await PolicyService(session).current(rm))


@router.put("/{roadmap_id}/policy", response_model=PolicyOut)
async def put_policy(
    roadmap_id: uuid.UUID,
    body: PolicyIn,
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
    clk: Clock = Depends(clock),  # noqa: B008
) -> PolicyOut:
    rm = await owned_roadmap(session, learner, roadmap_id)
    changes = body.model_dump(exclude_none=True)
    try:
        saved = await PolicyService(session).save(
            rm, changes, today=local_date(clk.now(), learner.tz)
        )
    except PolicyInvalid as exc:
        raise Problem(422, "The plan policy needs a few fixes", errors=exc.errors) from exc
    except PolicyLocked as exc:
        raise HTTPException(409, "An archived roadmap's policy can't change") from exc
    await session.commit()
    return to_out(saved)
