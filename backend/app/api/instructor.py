"""T072: name suggestions, PUT/GET instructor, GET teaching-notes (FR-009; IN-1 to IN-5)."""

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import AfterValidator, BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session
from app.api.errors import Problem
from app.api.roadmaps import owned_roadmap
from app.auth import current_learner
from app.container import Container
from app.db.models import Learner
from app.services.instructor import InstructorLocked, InstructorService, TypeAName

router = APIRouter(prefix="/api/roadmaps", tags=["instructor"])
Tone = Literal["gentle", "balanced", "strict"]
MAX_NAME = 60


def _name(v: str) -> str:
    v = " ".join(v.split())
    if not v:
        raise ValueError("give your instructor a name")
    if len(v) > MAX_NAME:
        raise ValueError(f"a name is at most {MAX_NAME} characters")
    return v


class SuggestionOut(BaseModel):
    name: str
    reason: str


class SuggestionsOut(BaseModel):
    suggestions: list[SuggestionOut]


class InstructorIn(BaseModel):
    name: Annotated[str, AfterValidator(_name)]
    tone: Tone | None = None


class InstructorOut(BaseModel):
    name: str | None
    tone: Tone


class NoteOut(BaseModel):
    kind: Literal["goal", "background", "why", "identity", "weak_spot", "decision"]
    text: str
    source: Literal["learner", "system"]


@router.post("/{roadmap_id}/instructor/suggestions", response_model=SuggestionsOut)
async def suggest_names(
    roadmap_id: uuid.UUID,
    request: Request,
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
) -> SuggestionsOut:
    rm = await owned_roadmap(session, learner, roadmap_id)
    c: Container = request.app.state.container
    try:
        names = await InstructorService(session).suggest(
            learner, rm, llm=c.llm, budget=c.budget, model=c.model_fast, now=c.clock.now()
        )
    except TypeAName as exc:
        raise Problem(
            503, "No name ideas right now. Type a name you like.", fallback="type_name"
        ) from exc
    return SuggestionsOut(suggestions=[SuggestionOut(name=n.name, reason=n.reason) for n in names])


@router.get("/{roadmap_id}/instructor", response_model=InstructorOut)
async def get_instructor(
    roadmap_id: uuid.UUID,
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
) -> InstructorOut:
    rm = await owned_roadmap(session, learner, roadmap_id)
    current = await InstructorService(session).get(rm)
    if current is None:
        return InstructorOut(name=None, tone="balanced")
    return InstructorOut(name=current.name, tone=current.tone)


@router.put("/{roadmap_id}/instructor", response_model=InstructorOut)
async def put_instructor(
    roadmap_id: uuid.UUID,
    body: InstructorIn,
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
) -> InstructorOut:
    rm = await owned_roadmap(session, learner, roadmap_id)
    try:
        saved = await InstructorService(session).set(rm, name=body.name, tone=body.tone)
    except InstructorLocked as exc:
        raise HTTPException(409, "An archived roadmap's instructor can't change") from exc
    out = InstructorOut(name=saved.name, tone=saved.tone)
    await session.commit()
    return out


@router.get("/{roadmap_id}/teaching-notes", response_model=list[NoteOut])
async def get_notes(
    roadmap_id: uuid.UUID,
    learner: Learner = Depends(current_learner),  # noqa: B008
    session: AsyncSession = Depends(db_session),  # noqa: B008
) -> list[NoteOut]:
    rm = await owned_roadmap(session, learner, roadmap_id)
    notes = await InstructorService(session).notes(rm)
    return [NoteOut(kind=n.kind, text=n.text, source=n.source) for n in notes]
