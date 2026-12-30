"""T065: the estimator (design §4.7, research R11; RA-3, RM-7, FR-007).

Places the ordered, non-optional missions into future study days and returns the
finish date, the totals and the day-by-day plan items. Pure and deterministic.

- A study day is one with a confirmed slot for its day type, weekday and shift week
  (D23). A holiday or leave day is a free day; with no free-day slot on that weekday it
  borrows the free-day routine (D25).
- A day's capacity is the policy target for its day type. A mission longer than that
  spans study days; a second mission starts the same day only if ≥ 10 min remain.
- "Assume I use my skips" removes the last N study days of each week or month (always
  leaving at least one), or adds N study days at the end for a whole-roadmap allowance (R11).
- Minutes are the mission's own; the learning-time factor applies only to measured
  content length (D24).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, time, timedelta
from typing import Literal

from app.domain.day_types import day_type, week_index
from app.domain.policy import Policy
from app.domain.week import DayType, HolidayKind, Week

MIN_SHARE = 10  # minutes needed to start another mission the same day
HORIZON_DAYS = 3650  # give up beyond ten years
NO_STUDY_GIVE_UP = 400  # days in a row without a study day
Basis = Literal["estimated", "mixed", "measured"]


class NoCapacity(Exception):
    """No study day exists: no confirmed slot fits the week."""


class PlanTooLong(Exception):
    """At these targets the plan would run past the ten-year horizon."""


@dataclass(frozen=True)
class StudySlot:
    day_type: DayType
    weekdays: frozenset[int]
    start: time
    length_min: int
    week_index: int | None = None  # None = every week of the shift pattern
    ref: str = ""  # the stored slot it came from, for the caller


@dataclass(frozen=True)
class Calendar:
    week: Week
    slots: tuple[StudySlot, ...]
    holidays: Mapping[date, HolidayKind] = field(default_factory=dict)


@dataclass(frozen=True)
class PlanMission:
    id: str
    minutes: int  # the mission's own estimate: learning time, practice included
    content_minutes: int | None = None  # measured content length (P3), if known
    title: str = ""


@dataclass(frozen=True)
class PlanItem:
    date: date
    seq: int
    mission_id: str
    minutes: int
    day_type: DayType


@dataclass(frozen=True)
class Estimate:
    start_date: date
    finish_date: date
    items: list[PlanItem]
    total_minutes: int
    session_count: int
    weekly_load_min: int
    basis: Basis


def planned_minutes(m: PlanMission, policy: Policy) -> int:
    """D24: the factor turns measured content length into learning time."""
    if m.content_minutes is None:
        return m.minutes
    return round(m.content_minutes * policy.learning_factor)


def slot_for(d: date, cal: Calendar) -> StudySlot | None:
    kind = day_type(d, cal.week, cal.holidays)
    w = week_index(d, cal.week)
    fits = [
        s
        for s in cal.slots
        if s.day_type == kind
        and d.weekday() in s.weekdays
        and (s.week_index is None or s.week_index == w)
    ]
    if not fits and d in cal.holidays:  # D25: borrow the free-day routine
        fits = [s for s in cal.slots if s.day_type == "free"]
    return min(fits, key=lambda s: s.start) if fits else None


def capacity(d: date, cal: Calendar, policy: Policy) -> tuple[int, DayType]:
    kind = day_type(d, cal.week, cal.holidays)
    if slot_for(d, cal) is None:
        return 0, kind
    return (policy.working_target_min if kind == "working" else policy.free_target_min), kind


def _period(d: date, period: str) -> tuple[date, date]:
    if period == "week":
        first = d - timedelta(days=d.weekday())
        return first, first + timedelta(days=6)
    first = d.replace(day=1)
    nxt = (first + timedelta(days=32)).replace(day=1)
    return first, nxt - timedelta(days=1)


class _Skips:
    """The last N study days of each week or month are expected skips (R11)."""

    def __init__(self, cal: Calendar, policy: Policy, start: date) -> None:
        self.on = policy.assume_skips_used and policy.skip_period != "roadmap"
        self.n = policy.skip_allowance
        self.period = policy.skip_period
        self.cal, self.policy, self.start = cal, policy, start
        self._cache: dict[date, frozenset[date]] = {}

    def is_skip(self, d: date) -> bool:
        if not self.on or self.n <= 0:
            return False
        first, last = _period(d, self.period)
        if first not in self._cache:
            span = (last - max(first, self.start)).days + 1
            days = [max(first, self.start) + timedelta(i) for i in range(span)]
            study = [x for x in days if capacity(x, self.cal, self.policy)[0] > 0]
            # Skips never take every study day of a period: one always stays (else no plan).
            n = min(self.n, len(study) - 1)
            self._cache[first] = frozenset(study[len(study) - n :]) if n > 0 else frozenset()
        return d in self._cache[first]


def estimate(
    missions: Sequence[PlanMission], policy: Policy, cal: Calendar, *, start: date
) -> Estimate:
    queue = [(m.id, planned_minutes(m, policy)) for m in missions]
    skips = _Skips(cal, policy, start)
    items: list[PlanItem] = []
    head, left = 0, queue[0][1] if queue else 0
    d, last_used = start, start
    last_study_day = start - timedelta(days=1)
    while head < len(queue):
        # No study day for over a year (e.g. the only one was a holiday): no plan is possible.
        if (d - last_study_day).days > NO_STUDY_GIVE_UP:
            raise NoCapacity
        if (d - start).days > HORIZON_DAYS:
            raise PlanTooLong
        cap, kind = capacity(d, cal, policy)
        if cap > 0:
            last_study_day = d
        if cap > 0 and not skips.is_skip(d):
            seq = 0
            while head < len(queue) and cap > 0:
                take = min(cap, left)
                items.append(PlanItem(d, seq, queue[head][0], take, kind))
                seq += 1
                cap -= take
                left -= take
                last_used = d
                if left == 0:
                    head += 1
                    left = queue[head][1] if head < len(queue) else 0
                    if cap < MIN_SHARE:
                        break
        d += timedelta(days=1)

    finish = last_used
    if policy.assume_skips_used and policy.skip_period == "roadmap" and items:
        extra, d = policy.skip_allowance, finish + timedelta(days=1)
        while (
            extra > 0
        ):  # the allowance is spent somewhere: the finish moves by that many study days
            if capacity(d, cal, policy)[0] > 0:
                extra -= 1
                finish = d
            d += timedelta(days=1)

    total = sum(it.minutes for it in items)
    days = (finish - start).days + 1
    measured = sum(m.content_minutes is not None for m in missions)
    basis: Basis = (
        "estimated" if measured == 0 else "measured" if measured == len(missions) else "mixed"
    )
    return Estimate(
        start_date=start,
        finish_date=finish,
        items=items,
        total_minutes=total,
        session_count=len({it.date for it in items}),
        weekly_load_min=round(total * 7 / days) if days else 0,
        basis=basis,
    )
