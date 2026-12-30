"""T058: PolicyService: the current policy of a roadmap, and saving a change (FR-005, PP-6)."""

import uuid
from dataclasses import fields, replace
from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import PolicyRow, Roadmap
from app.domain.policy import (
    Policy,
    PolicyVersion,
    defaults_for,
    effective_from_for_save,
    normalise,
    validate_policy,
)

POLICY_FIELDS = tuple(f.name for f in fields(Policy))


class PolicyInvalid(ValueError):
    def __init__(self, errors: list[str]) -> None:
        super().__init__("; ".join(errors))
        self.errors = errors


class PolicyLocked(Exception):
    """An archived roadmap's rules no longer change."""


def _to_policy(row: PolicyRow) -> Policy:
    values: dict[str, Any] = {f: getattr(row, f) for f in POLICY_FIELDS}
    values["learning_factor"] = float(values["learning_factor"])
    return Policy(**values)


class PolicyService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def versions(self, roadmap_id: uuid.UUID) -> list[PolicyVersion]:
        rows = await self.session.scalars(
            select(PolicyRow).where(PolicyRow.roadmap_id == roadmap_id).order_by(PolicyRow.version)
        )
        return [PolicyVersion(r.version, r.effective_from, _to_policy(r)) for r in rows]

    async def current(self, rm: Roadmap) -> PolicyVersion:
        """The newest version, or the kind's defaults as version 0 (nothing saved yet)."""
        versions = await self.versions(rm.id)
        return versions[-1] if versions else PolicyVersion(0, None, defaults_for(rm.kind))  # type: ignore[arg-type]

    async def save(self, rm: Roadmap, changes: dict[str, Any], *, today: date) -> PolicyVersion:
        if rm.state == "archived":
            raise PolicyLocked
        await self.session.refresh(rm, with_for_update=True)  # one save at a time per roadmap
        base = await self.current(rm)
        policy = normalise(replace(base.policy, **changes))
        if errors := validate_policy(policy):
            raise PolicyInvalid(errors)
        starts = effective_from_for_save(rm.state, today=today)
        # Reuse the newest row when it has the same start (draft, or a second change today);
        # otherwise add a version, so the past keeps the rules that applied then.
        row = await self.session.scalar(
            select(PolicyRow).where(
                PolicyRow.roadmap_id == rm.id, PolicyRow.version == base.version
            )
        )
        if row is None or row.effective_from != starts:
            row = PolicyRow(roadmap_id=rm.id, version=base.version + 1, effective_from=starts)
            self.session.add(row)
        for f in POLICY_FIELDS:
            value = getattr(policy, f)
            setattr(row, f, Decimal(str(value)) if f == "learning_factor" else value)
        await self.session.flush()
        return PolicyVersion(row.version, row.effective_from, policy)
