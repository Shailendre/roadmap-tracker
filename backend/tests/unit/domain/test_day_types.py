"""T029: working vs free days (SC-2, FR-001, design §5.1)."""

from datetime import date, time

from app.domain.day_types import day_type, week_index
from app.domain.week import Commitment, Week, WorkBlock

MON = date(2027, 1, 4)  # a Monday


def office(*weekdays: int, week: int = 0) -> tuple[WorkBlock, ...]:
    return tuple(WorkBlock(week, d, time(9, 30), time(18, 30), 60, 60) for d in weekdays)


OFFICE_WEEK = Week(pattern_anchor=MON, work_blocks=office(0, 1, 2, 3, 4))


def test_office_days_are_working_and_the_rest_free() -> None:
    assert day_type(MON, OFFICE_WEEK) == "working"
    assert day_type(date(2027, 1, 8), OFFICE_WEEK) == "working"  # Friday
    assert day_type(date(2027, 1, 9), OFFICE_WEEK) == "free"  # Saturday
    assert day_type(date(2027, 1, 10), OFFICE_WEEK) == "free"  # Sunday


def test_holiday_or_leave_makes_an_office_day_free() -> None:
    assert day_type(MON, OFFICE_WEEK, holidays={MON: "holiday"}) == "free"
    assert day_type(MON, OFFICE_WEEK, holidays={MON: "leave"}) == "free"
    assert day_type(date(2027, 1, 5), OFFICE_WEEK, holidays={MON: "leave"}) == "working"


def test_a_student_with_only_commitments_has_only_free_days() -> None:
    student = Week(pattern_anchor=MON, commitments=(Commitment(0, time(10), time(13), label=None),))
    assert {day_type(date(2027, 1, d), student) for d in range(4, 11)} == {"free"}


def test_shift_pattern_week_index_counts_from_the_anchor() -> None:
    # Two-week rotation: week 0 Mon-Fri, week 1 Wed-Sun.
    shifts = Week(
        pattern_weeks=2,
        pattern_anchor=MON,
        work_blocks=office(0, 1, 2, 3, 4) + office(2, 3, 4, 5, 6, week=1),
    )
    assert week_index(MON, shifts) == 0
    assert week_index(date(2027, 1, 11), shifts) == 1
    assert week_index(date(2027, 1, 18), shifts) == 0
    assert week_index(date(2026, 12, 28), shifts) == 1  # before the anchor still cycles
    assert day_type(date(2027, 1, 11), shifts) == "free"  # Monday, week 1
    assert day_type(date(2027, 1, 16), shifts) == "working"  # Saturday, week 1
    assert day_type(date(2027, 1, 18), shifts) == "working"  # Monday, week 0 again
