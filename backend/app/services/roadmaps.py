"""T041: RoadmapService: create, read and edit what the learner brings (FR-003).

Text is stored exactly as given (RM-2, MO-1): never trimmed or rewritten. A blank
optional answer means "not given" and is stored as NULL, so nothing downstream can
mistake it for an answer or invent one."""

import uuid
from typing import Any

from sqlalchemy import case, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Roadmap

EDITABLE = (
    "title",
    "goal",
    "raw_input",
    "kind",
    "skills",
    "background",
    "interests",
    "budget_amount",
    "budget_currency",
    "target_date",
    "why",
    "identity_statement",
)


class RoadmapError(ValueError):
    pass


def _check(rm: Roadmap) -> None:
    if rm.budget_amount is not None and rm.budget_currency is None:
        raise RoadmapError("A budget needs its currency, e.g. USD")


class RoadmapService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, learner_id: uuid.UUID, fields: dict[str, Any]) -> Roadmap:
        rm = Roadmap(learner_id=learner_id, **{k: fields.get(k) for k in EDITABLE})
        _check(rm)
        self.session.add(rm)
        await self.session.flush()
        await self.session.refresh(rm)
        return rm

    async def get(self, learner_id: uuid.UUID, roadmap_id: uuid.UUID) -> Roadmap | None:
        rm = await self.session.get(Roadmap, roadmap_id)
        return rm if rm is not None and rm.learner_id == learner_id else None

    async def list(self, learner_id: uuid.UUID) -> list[Roadmap]:
        active_first = case((Roadmap.state == "active", 0), else_=1)
        rows = await self.session.scalars(
            select(Roadmap)
            .where(Roadmap.learner_id == learner_id, Roadmap.state != "archived")
            .order_by(active_first, Roadmap.created_at.desc(), Roadmap.id)
        )
        return list(rows)

    async def patch(self, rm: Roadmap, changes: dict[str, Any]) -> Roadmap:
        for key, value in changes.items():
            if key not in EDITABLE:
                raise RoadmapError(f"{key} can't be edited here")
            setattr(rm, key, value)
        _check(rm)
        await self.session.flush()
        await self.session.refresh(rm)
        return rm
