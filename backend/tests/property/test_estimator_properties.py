"""T061: estimator properties (constitution VII, design §4.7).

D25 note: a holiday studies at the free-day target, so it can make the finish earlier.
The design's "a holiday never makes it earlier" is therefore checked in its general
form: more capacity on any day never makes the finish later, and a holiday never
changes anything before its own date."""

import dataclasses
from datetime import date, time, timedelta

from hypothesis import assume, given, settings
from hypothesis import strategies as st

from app.domain.estimator import (
    Calendar,
    Estimate,
    PlanMission,
    PlanTooLong,
    StudySlot,
    capacity,
    estimate,
)
from app.domain.policy import Policy
from app.domain.week import Week, WorkBlock

START = date(2027, 1, 4)

missions_st = st.lists(st.integers(5, 600), min_size=1, max_size=25).map(
    lambda ms: [PlanMission(f"m{i}", m) for i, m in enumerate(ms)]
)


@st.composite
def calendars(draw: st.DrawFn) -> Calendar:
    office = draw(st.sets(st.integers(0, 6), max_size=6))
    week = Week(START, 1, tuple(WorkBlock(0, d, time(9), time(17)) for d in sorted(office)))
    working = draw(st.sets(st.integers(0, 6), min_size=1, max_size=7))
    free = draw(st.sets(st.integers(0, 6), min_size=1, max_size=7))
    slots = (
        StudySlot("working", frozenset(working), time(20), 30),
        StudySlot("free", frozenset(free), time(9), 60),
    )
    holidays = draw(st.sets(st.integers(0, 120), max_size=8))
    return Calendar(week, slots, {START + timedelta(h): "holiday" for h in holidays})


policies = st.builds(
    Policy,
    working_target_min=st.integers(10, 240),
    free_target_min=st.integers(10, 240),
    skip_allowance=st.integers(0, 3),
    skip_period=st.sampled_from(["week", "month", "roadmap"]),
    assume_skips_used=st.booleans(),
)


def run(ms: list[PlanMission], p: Policy, cal: Calendar) -> Estimate:
    """Plans past the ten-year horizon are reported as too long; they say nothing here."""
    try:
        return estimate(ms, p, cal, start=START)
    except PlanTooLong:
        assume(False)
        raise


def _study_days_exist(cal: Calendar, p: Policy) -> bool:
    """A study day that recurs every week, past the generated holidays (≤ day 120)."""
    return any(capacity(START + timedelta(i), cal, p)[0] > 0 for i in range(140, 147))


@settings(max_examples=300, deadline=None)
@given(missions_st, policies, calendars())
def test_order_is_kept_and_every_minute_is_placed(
    ms: list[PlanMission], p: Policy, cal: Calendar
) -> None:
    if not _study_days_exist(cal, p):
        return
    r = run(ms, p, cal)
    order: list[str] = []
    for it in r.items:
        if not order or order[-1] != it.mission_id:
            order.append(it.mission_id)
    assert order == [m.id for m in ms]  # in order, each mission in one contiguous run
    for m in ms:
        assert sum(it.minutes for it in r.items if it.mission_id == m.id) == m.minutes
    assert r.total_minutes == sum(m.minutes for m in ms)


@settings(max_examples=300, deadline=None)
@given(missions_st, policies, calendars())
def test_no_day_goes_over_its_capacity(ms: list[PlanMission], p: Policy, cal: Calendar) -> None:
    if not _study_days_exist(cal, p):
        return
    r = run(ms, p, cal)
    per_day: dict[date, int] = {}
    for it in r.items:
        per_day[it.date] = per_day.get(it.date, 0) + it.minutes
    for d, used in per_day.items():
        assert used <= capacity(d, cal, p)[0]
    assert all(it.date >= START for it in r.items)
    assert r.finish_date >= max(per_day)


@settings(max_examples=300, deadline=None)
@given(
    missions_st, policies, calendars(), st.integers(1, 120), st.sampled_from(["working", "free"])
)
def test_raising_a_target_never_makes_the_finish_later(
    ms: list[PlanMission], p: Policy, cal: Calendar, plus: int, which: str
) -> None:
    if not _study_days_exist(cal, p):
        return
    field = f"{which}_target_min"
    raised = dataclasses.replace(p, **{field: min(240, getattr(p, field) + plus)})
    assert run(ms, raised, cal).finish_date <= run(ms, p, cal).finish_date


@settings(max_examples=300, deadline=None)
@given(missions_st, policies, calendars(), st.integers(0, 60))
def test_a_holiday_never_changes_anything_before_its_date(
    ms: list[PlanMission], p: Policy, cal: Calendar, offset: int
) -> None:
    p = dataclasses.replace(p, assume_skips_used=False)  # skips look ahead within a period
    if not _study_days_exist(cal, p):
        return
    day = START + timedelta(offset)
    with_holiday = dataclasses.replace(cal, holidays={**cal.holidays, day: "leave"})
    before = [it for it in run(ms, p, cal).items if it.date < day]
    after = [it for it in run(ms, p, with_holiday).items if it.date < day]
    assert before == after
