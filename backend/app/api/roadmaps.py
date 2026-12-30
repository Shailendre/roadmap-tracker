"""T041: /api/roadmaps: create, list, read and edit (US2; RM-1, RM-2, GN-1, MO-1)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import clock, db_session
from app.api.types import Usd
from app.auth import current_learner
from app.db.models import Learner, Roadmap
from app.domain.policy import Kind, SkipPeriod, StreakRule, defaults_for
from app.domain.time import Clock, local_date
from app.services.roadmaps import RoadmapError, RoadmapService

router = APIRouter(prefix="/api", tags=["roadmaps"])


def _storable(v: str) -> str:
    if "\x00" in v:  # Postgres text can't hold NUL
        raise ValueError("text contains a character that can't be stored")
    return v


def _required(v: str) -> str:
    if not v.strip():
        raise ValueError("this can't be blank")
    return v


def _blank_is_none(v: str | None) -> str | None:
    return None if v is None or not v.strip() else v


Goal = Annotated[str, Field(max_length=500), AfterValidator(_storable), AfterValidator(_required)]
RawInput = Annotated[
    str, Field(max_length=50_000), AfterValidator(_storable), AfterValidator(_required)
]
Short = Annotated[str, Field(max_length=200), AfterValidator(_storable)]
Identity = Annotated[str, Field(max_length=300), AfterValidator(_storable)]
Long = Annotated[str, Field(max_length=2000), AfterValidator(_storable)]
Money = Annotated[Decimal, Field(ge=0, le=1_000_000_000, decimal_places=2)]
Currency = Annotated[str, Field(pattern=r"^[A-Z]{3}$")]


class _Details(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Annotated[Short | None, AfterValidator(_blank_is_none)] = None
    skills: Annotated[Long | None, AfterValidator(_blank_is_none)] = None
    background: Annotated[Long | None, AfterValidator(_blank_is_none)] = None
    interests: Annotated[Long | None, AfterValidator(_blank_is_none)] = None
    budget_amount: Money | None = None
    budget_currency: Currency | None = None
    target_date: date | None = None
    why: Annotated[Long | None, AfterValidator(_blank_is_none)] = None
    identity_statement: Annotated[Identity | None, AfterValidator(_blank_is_none)] = None


class RoadmapIn(_Details):
    goal: Goal
    raw_input: RawInput
    kind: Kind


class RoadmapPatch(_Details):
    goal: Goal | None = None
    raw_input: RawInput | None = None
    kind: Kind | None = None

    @model_validator(mode="after")
    def _keep_required(self) -> "RoadmapPatch":
        for name in ("goal", "raw_input", "kind"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} can't be removed")
        return self


class PolicyDefaultsOut(BaseModel):
    working_target_min: int
    free_target_min: int
    skip_allowance: int
    skip_period: SkipPeriod
    streak_rule: StreakRule
    quiz_floor: bool
    learning_factor: float
    assume_skips_used: bool


class RoadmapOut(BaseModel):
    id: uuid.UUID
    state: Literal["draft", "active", "inactive", "archived"]
    title: str | None
    goal: str
    raw_input: str
    kind: Kind
    skills: str | None
    background: str | None
    interests: str | None
    budget_amount: Usd | None
    budget_currency: str | None
    target_date: date | None
    why: str | None
    identity_statement: str | None
    ai_cap_usd: Usd
    ai_spent_usd: Usd
    policy_defaults: PolicyDefaultsOut
    created_at: datetime


def to_out(rm: Roadmap) -> RoadmapOut:
    fields = {k: getattr(rm, k) for k in RoadmapOut.model_fields if k != "policy_defaults"}
    d = defaults_for(rm.kind)  # type: ignore[arg-type]
    return RoadmapOut(**fields, policy_defaults=PolicyDefaultsOut(**d.__dict__))


def _check_target(changes: dict[str, Any], learner: Learner, clk: Clock) -> None:
    target = changes.get("target_date")
    if target is not None and target < local_date(clk.now(), learner.tz):
        raise HTTPException(422, "The target date can't be in the past")


async def owned_roadmap(session: AsyncSession, learner: Learner, roadmap_id: uuid.UUID) -> Roadmap:
    """The learner's roadmap, or 404 (someone else's looks the same as a missing one)."""
    rm = await RoadmapService(session).get(learner.id, roadmap_id)
    if rm is None:
        raise HTTPException(404)
    return rm


@router.get("/roadmaps", response_model=list[RoadmapOut])
async def list_roadmaps(
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
) -> list[RoadmapOut]:
    return [to_out(rm) for rm in await RoadmapService(session).list(learner.id)]


@router.post("/roadmaps", response_model=RoadmapOut, status_code=201)
async def create_roadmap(
    body: RoadmapIn,
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
    clk: Clock = Depends(clock),  # noqa: B008
) -> RoadmapOut:
    fields = body.model_dump()
    _check_target(fields, learner, clk)
    try:
        rm = await RoadmapService(session).create(learner.id, fields)
    except RoadmapError as exc:
        raise HTTPException(422, str(exc)) from exc
    await session.commit()
    return to_out(rm)


@router.get("/roadmaps/{roadmap_id}", response_model=RoadmapOut)
async def get_roadmap(
    roadmap_id: uuid.UUID,
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
) -> RoadmapOut:
    return to_out(await owned_roadmap(session, learner, roadmap_id))


@router.patch("/roadmaps/{roadmap_id}", response_model=RoadmapOut)
async def patch_roadmap(
    roadmap_id: uuid.UUID,
    body: RoadmapPatch,
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
    clk: Clock = Depends(clock),  # noqa: B008
) -> RoadmapOut:
    service = RoadmapService(session)
    rm = await owned_roadmap(session, learner, roadmap_id)
    changes = body.model_dump(exclude_unset=True)
    _check_target(changes, learner, clk)
    try:
        await service.patch(rm, changes)
    except RoadmapError as exc:
        raise HTTPException(422, str(exc)) from exc
    await session.commit()
    return to_out(rm)
