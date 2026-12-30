"""T060: estimator examples (US5-1, US5-5; RA-3, RM-7, R11, D23, D24, D25)."""

import dataclasses
from datetime import date, time, timedelta

import pytest

from app.domain.estimator import (
    Calendar,
    NoCapacity,
    PlanMission,
    PlanTooLong,
    StudySlot,
    estimate,
    planned_minutes,
)
from app.domain.policy import Policy
from app.domain.week import Week, WorkBlock

MON = date(2027, 1, 4)  # a Monday
OFFICE = Week(
    pattern_anchor=MON,
    work_blocks=tuple(WorkBlock(0, d, time(9, 30), time(18, 30)) for d in range(5)),
)
EVENINGS = StudySlot("working", frozenset(range(5)), time(20, 0), 30)
WEEKENDS = StudySlot("free", frozenset({5, 6}), time(9, 0), 60)
CAL = Calendar(OFFICE, (EVENINGS, WEEKENDS))
NO_SKIPS = Policy(assume_skips_used=False)


def ms(*minutes: int) -> list[PlanMission]:
    return [PlanMission(f"m{i + 1}", m) for i, m in enumerate(minutes)]


def by_day(result: object) -> dict[date, list[tuple[str, int]]]:
    out: dict[date, list[tuple[str, int]]] = {}
    for it in result.items:  # type: ignore[attr-defined]
        out.setdefault(it.date, []).append((it.mission_id, it.minutes))
    return out


def test_a_known_week_gives_totals_sessions_and_finish() -> None:  # US5-1
    r = estimate(ms(60, 30, 45), NO_SKIPS, CAL, start=MON)
    assert by_day(r) == {
        MON: [("m1", 30)],
        MON + timedelta(1): [("m1", 30)],  # a mission longer than the day spans days
        MON + timedelta(2): [("m2", 30)],
        MON + timedelta(3): [("m3", 30)],
        MON + timedelta(4): [("m3", 15)],
    }
    assert (r.start_date, r.finish_date) == (MON, date(2027, 1, 8))
    assert (r.total_minutes, r.session_count) == (135, 5)
    assert {it.day_type for it in r.items} == {"working"}


def test_two_missions_share_a_day_when_10_minutes_or_more_remain() -> None:
    sat = date(2027, 1, 9)
    r = estimate(ms(20, 30, 40), NO_SKIPS, CAL, start=sat)
    assert by_day(r) == {
        sat: [("m1", 20), ("m2", 30), ("m3", 10)],
        sat + timedelta(1): [("m3", 30)],
    }
    assert r.items[0].day_type == "free"


def test_less_than_10_minutes_left_waits_for_the_next_day() -> None:
    sat = date(2027, 1, 9)
    r = estimate(ms(55, 30), NO_SKIPS, CAL, start=sat)
    assert by_day(r) == {sat: [("m1", 55)], sat + timedelta(1): [("m2", 30)]}


def test_raising_a_target_moves_the_finish_earlier() -> None:
    slow = estimate(ms(*[45] * 10), NO_SKIPS, CAL, start=MON)
    fast = estimate(
        ms(*[45] * 10), dataclasses.replace(NO_SKIPS, working_target_min=45), CAL, start=MON
    )
    assert fast.finish_date < slow.finish_date


def test_assume_skips_removes_the_last_agreed_days_of_each_month() -> None:  # R11
    jan = date(2027, 1, 1)
    r = estimate(ms(*[60] * 40), Policy(), CAL, start=jan)  # 2 skips a month
    used = {it.date for it in r.items}
    assert date(2027, 1, 30) not in used and date(2027, 1, 31) not in used  # Sat, Sun: the last two
    assert date(2027, 1, 29) in used
    assert date(2027, 2, 27) not in used and date(2027, 2, 28) not in used
    without = estimate(ms(*[60] * 40), NO_SKIPS, CAL, start=jan)
    assert r.finish_date > without.finish_date


def test_weekly_skips_remove_the_last_agreed_days_of_each_week() -> None:
    p = Policy(skip_allowance=1, skip_period="week")
    used = {it.date for it in estimate(ms(*[30] * 20), p, CAL, start=MON).items}
    assert date(2027, 1, 10) not in used  # Sunday, the last agreed day of the first week
    assert date(2027, 1, 9) in used


def test_skips_for_the_whole_roadmap_push_the_finish_by_that_many_study_days() -> None:
    base = estimate(ms(30, 30), NO_SKIPS, CAL, start=MON)
    r = estimate(ms(30, 30), Policy(skip_allowance=2, skip_period="roadmap"), CAL, start=MON)
    assert base.finish_date == MON + timedelta(1)
    assert r.finish_date == MON + timedelta(3)  # two more agreed days


def test_rule_c_assumes_no_skips() -> None:
    p = Policy(streak_rule="c_no_allowance", skip_allowance=0)
    assert estimate(ms(30), p, CAL, start=MON).finish_date == MON


def test_a_holiday_is_a_free_day_using_the_free_day_routine() -> None:  # D25
    cal = dataclasses.replace(CAL, holidays={MON: "holiday"})
    r = estimate(ms(60), NO_SKIPS, cal, start=MON)
    assert by_day(r) == {MON: [("m1", 60)]}
    assert r.items[0].day_type == "free"


def test_each_weekday_uses_its_own_slot_and_days_without_one_are_skipped() -> None:  # D23
    wed_only = Calendar(OFFICE, (StudySlot("working", frozenset({2}), time(21, 30), 30),))
    r = estimate(ms(30, 30), NO_SKIPS, wed_only, start=MON)
    assert [it.date for it in r.items] == [date(2027, 1, 6), date(2027, 1, 13)]


def test_a_slot_for_one_shift_week_applies_only_in_that_week() -> None:
    rotating = Week(
        MON, 2, tuple(WorkBlock(w, d, time(9), time(17)) for w in (0, 1) for d in range(5))
    )
    week2 = StudySlot("working", frozenset(range(5)), time(21, 0), 30, week_index=1)
    r = estimate(ms(30), NO_SKIPS, Calendar(rotating, (week2,)), start=MON)
    assert r.items[0].date == MON + timedelta(7)


def test_no_study_day_at_all_is_an_error() -> None:
    with pytest.raises(NoCapacity):
        estimate(ms(30), NO_SKIPS, Calendar(OFFICE, ()), start=MON)


def test_minutes_come_from_the_mission_unless_content_is_measured() -> None:  # D24, US5-5
    p = Policy()
    assert planned_minutes(PlanMission("a", 40), p) == 40
    assert planned_minutes(PlanMission("a", 40, content_minutes=40), p) == 60  # 1.5 times 40
    assert (
        planned_minutes(
            PlanMission("a", 40, content_minutes=40), dataclasses.replace(p, learning_factor=2)
        )
        == 80
    )


def test_the_estimate_is_labelled_estimated_until_measured() -> None:  # IN-9
    assert estimate(ms(30), NO_SKIPS, CAL, start=MON).basis == "estimated"
    measured = [PlanMission("a", 30, content_minutes=20)]
    assert estimate(measured, NO_SKIPS, CAL, start=MON).basis == "measured"
    mixed = [PlanMission("a", 30, content_minutes=20), PlanMission("b", 30)]
    assert estimate(mixed, NO_SKIPS, CAL, start=MON).basis == "mixed"


def test_weekly_load_is_the_average_minutes_a_week() -> None:
    r = estimate(ms(*[30] * 10), NO_SKIPS, CAL, start=MON)  # Mon-Fri 30, then Sat/Sun 60
    assert r.weekly_load_min == round(r.total_minutes * 7 / ((r.finish_date - MON).days + 1))


def test_skips_never_take_every_study_day_of_a_period() -> None:
    """Found by Hypothesis: one study day a week and one skip a week left no study at all."""
    wed_only = Calendar(OFFICE, (StudySlot("working", frozenset({2}), time(21, 30), 30),))
    p = Policy(skip_allowance=1, skip_period="week")
    r = estimate(ms(30, 30), p, wed_only, start=MON)
    assert [it.date for it in r.items] == [date(2027, 1, 6), date(2027, 1, 13)]


def test_a_single_study_day_is_reported_quickly_as_no_plan() -> None:
    """Found by Hypothesis: the only study day was a holiday; the search ran for 10 years."""
    import time as clock

    cal = Calendar(OFFICE, (StudySlot("free", frozenset({0}), time(9), 60),), {MON: "holiday"})
    t0 = clock.perf_counter()
    with pytest.raises(NoCapacity):
        estimate(ms(61, 30), NO_SKIPS, cal, start=MON)
    assert clock.perf_counter() - t0 < 0.5


def test_a_plan_past_ten_years_is_reported_as_too_long() -> None:
    """Found by Hypothesis: 10 min one day a week for a big roadmap was called "no study days"."""
    sundays = Calendar(OFFICE, (StudySlot("free", frozenset({6}), time(9), 60),))
    p = Policy(free_target_min=10, assume_skips_used=False)
    with pytest.raises(PlanTooLong):
        estimate(ms(*[600] * 10), p, sundays, start=MON)
