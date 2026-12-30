"""T036: AvailabilityService: profile, the versioned week, slots and holidays (FR-001, FR-002).

The week is stored as versions that are never edited (IN-4), so a plan always knows
which week it was made with. Suggestions are computed, not stored; a slot exists only
once the learner keeps it, and only `confirmed` slots are ever used (SC-5)."""

import uuid
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Availability, CommitmentRow, Holiday, Learner, Slot, WorkBlockRow
from app.domain.slot_suggester import SuggestedSlot, suggest
from app.domain.week import Commitment, Routine, Week, WorkBlock

SLOT_TRANSITIONS = {
    "suggested": {"suggested", "confirmed", "retired"},
    "confirmed": {"confirmed", "retired"},
    "retired": set[str](),
}


class SlotStateError(Exception):
    pass


@dataclass(frozen=True)
class StoredWeek:
    version: int
    effective_from: date | None
    week: Week


def monday_of(d: date) -> date:
    return d - timedelta(days=d.weekday())


class AvailabilityService:
    def __init__(self, session: AsyncSession) -> None:
        self.s = session

    # --- the week ---------------------------------------------------------------------
    async def current(self, learner_id: uuid.UUID, today: date) -> StoredWeek:
        row = (
            await self.s.execute(
                select(Availability)
                .where(Availability.learner_id == learner_id)
                .order_by(Availability.version.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if row is None:
            return StoredWeek(0, None, Week(pattern_anchor=monday_of(today)))
        blocks = (
            await self.s.execute(
                select(WorkBlockRow)
                .where(WorkBlockRow.availability_id == row.id)
                .order_by(WorkBlockRow.week_index, WorkBlockRow.weekday, WorkBlockRow.start_local)
            )
        ).scalars()
        commitments = (
            await self.s.execute(
                select(CommitmentRow)
                .where(CommitmentRow.availability_id == row.id)
                .order_by(CommitmentRow.weekday, CommitmentRow.start_local)
            )
        ).scalars()
        week = Week(
            pattern_anchor=row.pattern_anchor,
            pattern_weeks=row.pattern_weeks,
            work_blocks=tuple(
                WorkBlock(
                    b.week_index,
                    b.weekday,
                    b.start_local,
                    b.end_local,
                    b.commute_before_min,
                    b.commute_after_min,
                    b.late_until,
                )
                for b in blocks
            ),
            commitments=tuple(
                Commitment(c.weekday, c.start_local, c.end_local, c.week_index, c.label)
                for c in commitments
            ),
        )
        return StoredWeek(row.version, row.effective_from, week)

    async def save(self, learner_id: uuid.UUID, week: Week, today: date) -> StoredWeek:
        latest = (
            await self.s.execute(
                select(func.max(Availability.version)).where(Availability.learner_id == learner_id)
            )
        ).scalar_one()
        row = Availability(
            learner_id=learner_id,
            version=(latest or 0) + 1,
            effective_from=today,
            pattern_weeks=week.pattern_weeks,
            pattern_anchor=week.pattern_anchor,
        )
        self.s.add(row)
        await self.s.flush()
        self.s.add_all(
            WorkBlockRow(
                availability_id=row.id,
                week_index=b.week_index,
                weekday=b.weekday,
                start_local=b.start,
                end_local=b.end,
                commute_before_min=b.commute_before_min,
                commute_after_min=b.commute_after_min,
                late_until=b.late_until,
            )
            for b in week.work_blocks
        )
        self.s.add_all(
            CommitmentRow(
                availability_id=row.id,
                week_index=c.week_index,
                weekday=c.weekday,
                start_local=c.start,
                end_local=c.end,
                label=c.label,
            )
            for c in week.commitments
        )
        await self.s.flush()
        return StoredWeek(row.version, today, week)

    async def suggest(self, learner: Learner, today: date) -> list[SuggestedSlot]:
        stored = await self.current(learner.id, today)
        routine = Routine(learner.wake_time, learner.quiet_start, learner.after_work_gap_min)
        return suggest(stored.week, routine)

    # --- slots ------------------------------------------------------------------------
    async def list_slots(self, learner_id: uuid.UUID) -> list[Slot]:
        rows = await self.s.execute(
            select(Slot)
            .where(Slot.learner_id == learner_id, Slot.state != "retired")
            .order_by(Slot.day_type.desc(), Slot.start_local)
        )
        return list(rows.scalars())

    async def confirmed_slots(self, learner_id: uuid.UUID) -> list[Slot]:
        """The only slots planning may use (SC-5)."""
        rows = await self.s.execute(
            select(Slot)
            .where(Slot.learner_id == learner_id, Slot.state == "confirmed")
            .order_by(Slot.day_type.desc(), Slot.start_local)
        )
        return list(rows.scalars())

    async def add_slot(self, learner_id: uuid.UUID, fields: dict[str, Any]) -> Slot:
        slot = Slot(learner_id=learner_id, **fields)
        self.s.add(slot)
        await self.s.flush()
        return slot

    async def get_slot(self, learner_id: uuid.UUID, slot_id: uuid.UUID) -> Slot | None:
        return (
            await self.s.execute(
                select(Slot).where(Slot.id == slot_id, Slot.learner_id == learner_id)
            )
        ).scalar_one_or_none()

    async def update_slot(self, slot: Slot, changes: dict[str, Any]) -> Slot:
        target = changes.get("state", slot.state)
        if target not in SLOT_TRANSITIONS[slot.state]:
            raise SlotStateError(f"a {slot.state} slot cannot become {target}")
        for key, value in changes.items():
            setattr(slot, key, value)
        await self.s.flush()
        return slot

    # --- holidays ---------------------------------------------------------------------
    async def mark_holiday(self, learner_id: uuid.UUID, day: date, kind: str) -> None:
        stmt = insert(Holiday).values(learner_id=learner_id, date=day, kind=kind)
        await self.s.execute(
            stmt.on_conflict_do_update(
                constraint="uq_holiday_learner_id_date",
                set_={"kind": stmt.excluded.kind, "updated_at": func.now()},
            )
        )

    async def holidays(self, learner_id: uuid.UUID) -> list[Holiday]:
        rows = await self.s.execute(
            select(Holiday).where(Holiday.learner_id == learner_id).order_by(Holiday.date)
        )
        return list(rows.scalars())
