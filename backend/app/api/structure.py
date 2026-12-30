"""T052: POST /roadmaps/{id}/breakdown and GET/PUT /roadmaps/{id}/structure (FR-004, RA-0)."""

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import AfterValidator, BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.claude_adapter import breakdown_message, load_prompt
from app.api.deps import db_session
from app.api.errors import Problem
from app.api.jobs import JobOut
from app.api.roadmaps import owned_roadmap
from app.auth import current_learner
from app.container import Container
from app.db.models import AiJob, Learner
from app.services.structure import (
    NotDraft,
    StaleStructure,
    StoredStructure,
    StructureInvalid,
    StructureService,
    drafts_from_dicts,
)

router = APIRouter(prefix="/api/roadmaps", tags=["structure"])
BREAKDOWN_OUTPUT_TOKENS = 8_000  # typical output; the request allows 16k (design §6)
ACTIVE_JOB = ("estimating", "awaiting_confirm", "queued", "running")


def _storable(v: str) -> str:
    if "\x00" in v:
        raise ValueError("text contains a character that can't be stored")
    return v


# Lengths and ranges are checked by domain.validation, which gives the learner
# sentences that name the place. These caps only bound the request size.
Text = Annotated[str, Field(max_length=10_000), AfterValidator(_storable)]


class _In(BaseModel):
    model_config = ConfigDict(extra="ignore")  # resubmitted GET output carries read-only fields


class MissionIn(_In):
    id: uuid.UUID | None = None
    title: Text
    full_version: Text
    ten_min_version: Text
    finish_criteria: Text
    est_minutes: Annotated[int, Field(ge=-100_000, le=100_000)]
    optional: bool = False


class StationIn(_In):
    id: uuid.UUID | None = None
    title: Text
    project_title: Text
    project_description: Text = ""
    missions: Annotated[list[MissionIn], Field(max_length=1000)]


class StructureIn(_In):
    stations: Annotated[list[StationIn], Field(max_length=200)]
    structure_version: int | None = None


class MissionOut(BaseModel):
    id: uuid.UUID
    position: int
    title: str
    full_version: str
    ten_min_version: str
    finish_criteria: str
    est_minutes: int
    duration_basis: Literal["estimated", "measured"]
    optional: bool
    state: str


class StationOut(BaseModel):
    id: uuid.UUID
    position: int
    title: str
    project_title: str
    project_description: str
    missions: list[MissionOut]


class StructureOut(BaseModel):
    stations: list[StationOut]
    structure_version: int


def to_out(stored: StoredStructure) -> StructureOut:
    return StructureOut(
        structure_version=stored.version,
        stations=[
            StationOut(
                **{k: getattr(v.station, k) for k in StationOut.model_fields if k != "missions"},
                missions=[MissionOut.model_validate(m, from_attributes=True) for m in v.missions],
            )
            for v in stored.stations
        ],
    )


def _container(request: Request) -> Container:
    c: Container = request.app.state.container
    return c


@router.get("/{roadmap_id}/structure", response_model=StructureOut)
async def get_structure(
    roadmap_id: uuid.UUID,
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
) -> StructureOut:
    rm = await owned_roadmap(session, learner, roadmap_id)
    return to_out(await StructureService(session).get(rm))


@router.put("/{roadmap_id}/structure", response_model=StructureOut)
async def put_structure(
    roadmap_id: uuid.UUID,
    body: StructureIn,
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
) -> StructureOut:
    rm = await owned_roadmap(session, learner, roadmap_id)
    drafts = drafts_from_dicts(body.model_dump(mode="json")["stations"])
    try:
        stored = await StructureService(session).replace(
            rm, drafts, expected_version=body.structure_version
        )
    except StructureInvalid as exc:
        raise Problem(422, "The structure needs a few fixes", errors=exc.errors) from exc
    except StaleStructure as exc:
        raise HTTPException(409, "This changed somewhere else; reload and try again") from exc
    except NotDraft as exc:
        raise HTTPException(409, "An accepted plan changes through a plan change") from exc
    await session.commit()
    return to_out(stored)


@router.post("/{roadmap_id}/breakdown", response_model=JobOut, status_code=202)
async def start_breakdown(
    roadmap_id: uuid.UUID,
    request: Request,
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
) -> JobOut:
    rm = await owned_roadmap(session, learner, roadmap_id)
    if rm.state != "draft":
        raise HTTPException(409, "An accepted plan changes through a plan change")
    c = _container(request)
    if not c.llm.available:
        raise Problem(
            503, "AI isn't available. You can add stations and missions by hand.", fallback="manual"
        )
    running = await session.scalar(
        select(AiJob)
        .where(AiJob.roadmap_id == rm.id, AiJob.kind == "breakdown", AiJob.status.in_(ACTIVE_JOB))
        .order_by(AiJob.created_at.desc())
        .limit(1)
    )
    if running is not None:  # a double tap returns the same job
        return JobOut.model_validate(running, from_attributes=True)
    decision = await c.budget.preflight(
        rm.id,
        model=c.model_reasoning,
        system=load_prompt("breakdown"),
        user=breakdown_message(
            raw_input=rm.raw_input,
            goal=rm.goal,
            kind=rm.kind,
            context={"skills": rm.skills, "background": rm.background, "interests": rm.interests},
        ),
        expected_output_tokens=BREAKDOWN_OUTPUT_TOKENS,
    )
    if decision.status == "blocked_cap":
        raise Problem(
            402,
            "This would go over the roadmap's AI budget. You can add stations and "
            "missions by hand.",
            fallback="manual",
            remaining_usd=float(decision.remaining_usd),
        )
    job_id = await c.queue.enqueue(
        learner.id,
        "breakdown",
        {},
        roadmap_id=rm.id,
        status="awaiting_confirm" if decision.status == "awaiting_confirm" else "queued",
        est_cost_usd=decision.projected_usd,
        model=c.model_reasoning,
    )
    return JobOut.model_validate(await c.queue.get(job_id), from_attributes=True)
