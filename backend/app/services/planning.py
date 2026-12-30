"""T066: PlanningService: the estimate (with a what-if) and Accept (FR-007, FR-008, design §4.9).

The estimate is computed, never stored. Accept re-runs it on the server and stores the
result as the fixed plan, in the caller's single transaction: plan + items, the policy's
start, the roadmap made active (any other active one becomes inactive, RM-9), and the
`plan.accepted` event.
"""

import uuid
from dataclasses import dataclass, replace
from datetime import date, timedelta
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Learner, Plan, PlanItem, PolicyRow, Roadmap, Slot
from app.domain.day_types import day_type
from app.domain.estimator import (
    Calendar,
    Estimate,
    NoCapacity,
    PlanMission,
    PlanTooLong,
    StudySlot,
    estimate,
    slot_for,
)
from app.domain.fixes import Fix, fixes
from app.domain.intention import intention
from app.domain.policy import Policy, normalise, validate_policy
from app.events import EventEmitter
from app.services.availability import AvailabilityService
from app.services.policy import PolicyService
from app.services.structure import StructureService

PREVIEW_DAYS = 14
NO_SLOT = "Confirm at least one study slot (step 1)."
NO_MISSION = "Add at least one mission that isn't optional (step 3)."
NO_POLICY = "Review and save your plan rules (step 4)."
SLOTS_NEVER_FIT = "None of your confirmed slots falls on a day you can study. Check them in step 1."
TOO_LONG = (
    "At these daily targets the plan runs past ten years. "
    "Raise a target or mark some missions optional."
)
NOT_DRAFT = "This roadmap's plan is already accepted."


class NotReady(Exception):
    """The plan can't be made yet; `reasons` say what is missing, in plain words."""

    def __init__(self, reasons: list[str]) -> None:
        super().__init__("; ".join(reasons))
        self.reasons = reasons


class PolicyOverrideInvalid(ValueError):
    def __init__(self, errors: list[str]) -> None:
        super().__init__("; ".join(errors))
        self.errors = errors


@dataclass(frozen=True)
class DayPreview:
    date: date
    day_type: str
    missions: list[str]
    minutes: int


@dataclass(frozen=True)
class EstimateView:
    estimate: Estimate
    target_date: date | None
    achievable: bool | None
    fixes: list[Fix]
    first_days: list[DayPreview]


@dataclass(frozen=True)
class FirstSession:
    date: date
    start_local: str
    intention: str


@dataclass(frozen=True)
class AcceptedPlan:
    plan: Plan
    first_session: FirstSession


@dataclass(frozen=True)
class _Inputs:
    missions: list[PlanMission]
    titles: dict[str, str]
    calendar: Calendar
    slots: dict[str, Slot]
    availability_version: int


class PlanningService:
    def __init__(self, session: AsyncSession, events: EventEmitter) -> None:
        self.s = session
        self.events = events

    async def _inputs(self, learner: Learner, rm: Roadmap, today: date) -> _Inputs:
        structure = await StructureService(self.s).get(rm)
        missions = [
            m
            for view in structure.stations
            for m in view.missions
            if not m.optional and m.state == "planned"
        ]
        slots = list(
            await self.s.scalars(
                select(Slot)
                .where(Slot.learner_id == learner.id, Slot.state == "confirmed")
                .order_by(Slot.start_local)
            )
        )
        availability = AvailabilityService(self.s)
        week = await availability.current(learner.id, today)
        holidays = {
            h.date: h.kind for h in await availability.holidays(learner.id) if h.date > today
        }
        calendar = Calendar(
            week.week,
            tuple(
                StudySlot(
                    s.day_type,  # type: ignore[arg-type]
                    frozenset(s.weekdays),
                    s.start_local,
                    s.length_min,
                    s.week_index,
                    ref=str(s.id),
                )
                for s in slots
            ),
            holidays,  # type: ignore[arg-type]
        )
        return _Inputs(
            missions=[PlanMission(str(m.id), m.est_minutes, title=m.title) for m in missions],
            titles={str(m.id): m.title for m in missions},
            calendar=calendar,
            slots={str(s.id): s for s in slots},
            availability_version=week.version,
        )

    @staticmethod
    def _missing(inputs: _Inputs) -> list[str]:
        reasons = []
        if not inputs.slots:
            reasons.append(NO_SLOT)
        if not inputs.missions:
            reasons.append(NO_MISSION)
        return reasons

    @staticmethod
    def _run(inputs: _Inputs, policy: Policy, start: date) -> Estimate:
        try:
            return estimate(inputs.missions, policy, inputs.calendar, start=start)
        except NoCapacity as exc:
            raise NotReady([SLOTS_NEVER_FIT]) from exc
        except PlanTooLong as exc:
            raise NotReady([TOO_LONG]) from exc

    async def estimate(
        self, learner: Learner, rm: Roadmap, *, today: date, override: dict[str, Any] | None = None
    ) -> EstimateView:
        inputs = await self._inputs(learner, rm, today)
        if reasons := self._missing(inputs):
            raise NotReady(reasons)
        policy = (await PolicyService(self.s).current(rm)).policy
        if override:
            policy = normalise(replace(policy, **override))
            if errors := validate_policy(policy):
                raise PolicyOverrideInvalid(errors)
        start = today + timedelta(days=1)
        result = self._run(inputs, policy, start)
        target = rm.target_date
        return EstimateView(
            estimate=result,
            target_date=target,
            achievable=None if target is None else result.finish_date <= target,
            fixes=fixes(inputs.missions, policy, inputs.calendar, start=start, target=target),
            first_days=self._preview(result, inputs),
        )

    @staticmethod
    def _preview(result: Estimate, inputs: _Inputs) -> list[DayPreview]:
        days = []
        for i in range(PREVIEW_DAYS):
            d = result.start_date + timedelta(days=i)
            items = [it for it in result.items if it.date == d]
            days.append(
                DayPreview(
                    date=d,
                    day_type=day_type(d, inputs.calendar.week, inputs.calendar.holidays),
                    missions=[inputs.titles[it.mission_id] for it in items],
                    minutes=sum(it.minutes for it in items),
                )
            )
        return days

    async def accept(self, learner: Learner, rm: Roadmap, *, today: date) -> AcceptedPlan:
        await self.s.refresh(rm, with_for_update=True)  # one accept at a time per roadmap
        if rm.state != "draft":
            raise NotReady([NOT_DRAFT])
        inputs = await self._inputs(learner, rm, today)
        reasons = self._missing(inputs)
        current = await PolicyService(self.s).current(rm)
        if current.version == 0:
            reasons.append(NO_POLICY)
        elif errors := validate_policy(current.policy):
            reasons.extend(errors)
        if reasons:
            raise NotReady(reasons)

        start = today + timedelta(days=1)
        result = self._run(inputs, current.policy, start)  # authoritative, server side
        policy_row = await self.s.scalar(
            select(PolicyRow).where(
                PolicyRow.roadmap_id == rm.id, PolicyRow.version == current.version
            )
        )
        assert policy_row is not None
        version = (
            await self.s.scalar(select(func.max(Plan.version)).where(Plan.roadmap_id == rm.id)) or 0
        ) + 1
        plan = Plan(
            roadmap_id=rm.id,
            version=version,
            policy_id=policy_row.id,
            availability_version=inputs.availability_version,
            start_date=result.start_date,
            finish_date=result.finish_date,
            total_minutes=result.total_minutes,
            session_count=result.session_count,
            status="accepted",
        )
        self.s.add(plan)
        await self.s.flush()
        self.s.add_all(
            PlanItem(
                plan_id=plan.id,
                date=it.date,
                seq=it.seq,
                mission_id=uuid.UUID(it.mission_id),
                minutes=it.minutes,
                day_type=it.day_type,
            )
            for it in result.items
        )
        policy_row.effective_from = start
        # RM-9: only one active roadmap. Retire the other first, so the unique index holds.
        await self.s.execute(
            update(Roadmap)
            .where(Roadmap.learner_id == learner.id, Roadmap.state == "active", Roadmap.id != rm.id)
            .values(state="inactive")
        )
        rm.state = "active"
        rm.accepted_plan_id = plan.id
        await self.s.flush()
        await self.events.emit(
            learner.id,
            "plan.accepted",
            finish_date=result.finish_date.isoformat(),
            total_min=result.total_minutes,
        )
        return AcceptedPlan(plan, self._first_session(result, inputs))

    @staticmethod
    def _first_session(result: Estimate, inputs: _Inputs) -> FirstSession:
        first = result.items[0].date
        study = slot_for(first, inputs.calendar)
        assert study is not None  # the estimator only plans days with a slot
        slot = inputs.slots[study.ref]
        return FirstSession(
            date=first,
            start_local=slot.start_local.strftime("%H:%M"),
            intention=intention(slot.cue, slot.start_local, slot.place),
        )
