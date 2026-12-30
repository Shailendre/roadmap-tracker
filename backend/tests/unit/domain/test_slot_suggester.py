"""T030: slot suggestions (SC-5, FR-002, design §4.3)."""

from datetime import date, time

from app.domain.slot_suggester import SuggestedSlot, suggest
from app.domain.week import Commitment, Routine, Week, WorkBlock

MON = date(2027, 1, 4)
WEEKDAYS = (0, 1, 2, 3, 4)


def office_week(*extra: Commitment, late: dict[int, time] | None = None) -> Week:
    late = late or {}
    return Week(
        pattern_anchor=MON,
        work_blocks=tuple(
            WorkBlock(0, d, time(9, 30), time(18, 30), 60, 60, late.get(d)) for d in WEEKDAYS
        ),
        commitments=extra,
    )


def working(slots: list[SuggestedSlot]) -> list[SuggestedSlot]:
    return [s for s in slots if s.day_type == "working"]


def test_1_office_930_to_1830_with_one_hour_commute() -> None:
    """Test 1, word for word: "Office hours are 9:30 am to 6:30 pm with a one-hour commute.
    The app suggests no slot before 7:30 pm and sends no nudge during work."
    With the default 30-min gap (G1), the first suggested working-day slot is 8:00 pm."""
    slots = working(suggest(office_week(), Routine()))
    assert slots == [SuggestedSlot("working", WEEKDAYS, time(20, 0), 30)]
    assert all(s.start >= time(19, 30) for s in slots)


def test_free_days_start_two_hours_after_waking() -> None:
    free = [s for s in suggest(office_week(), Routine(wake=time(7))) if s.day_type == "free"]
    assert free == [SuggestedSlot("free", (5, 6), time(9, 0), 60)]


def test_a_late_day_pushes_that_days_slot_later() -> None:
    slots = working(suggest(office_week(late={2: time(20, 0)}), Routine()))
    assert SuggestedSlot("working", (0, 1, 3, 4), time(20, 0), 30) in slots
    assert SuggestedSlot("working", (2,), time(21, 30), 30) in slots  # home 21:00 + 30


def test_a_commitment_moves_the_slot_without_needing_a_label() -> None:
    gym = [Commitment(d, time(20), time(21)) for d in (1, 3)]  # no label (PQ-1)
    slots = working(suggest(office_week(*gym), Routine()))
    assert SuggestedSlot("working", (0, 2, 4), time(20, 0), 30) in slots
    assert SuggestedSlot("working", (1, 3), time(21, 0), 30) in slots


def test_the_gap_is_configurable_and_starts_round_up_to_half_hours() -> None:
    slots = working(suggest(office_week(), Routine(gap_min=45)))
    assert slots == [SuggestedSlot("working", WEEKDAYS, time(20, 30), 30)]


def test_no_evening_room_falls_back_to_the_longest_free_window() -> None:
    # Bedtime 20:10: the evening has only 19:30-20:10, and 20:00 + 30 does not fit.
    slots = working(suggest(office_week(), Routine(quiet_start=time(20, 10))))
    assert slots == [SuggestedSlot("working", WEEKDAYS, time(7, 0), 30)]  # 07:00-08:30 free


def test_too_little_room_anywhere_is_flagged_short() -> None:
    week = Week(
        pattern_anchor=MON,
        work_blocks=tuple(WorkBlock(0, d, time(7, 20), time(19, 0)) for d in WEEKDAYS),
    )
    slots = working(suggest(week, Routine(wake=time(7), quiet_start=time(19, 20))))
    assert slots == [SuggestedSlot("working", WEEKDAYS, time(7, 0), 20, short=True)]


def test_targets_follow_the_day_type() -> None:
    slots = suggest(office_week(), Routine(), targets={"working": 45, "free": 90})
    assert {(s.day_type, s.length_min) for s in slots} == {("working", 45), ("free", 90)}


def test_rotating_shift_slots_carry_their_week_when_weeks_differ() -> None:
    # Week 0: office Mon-Fri. Week 1: office Mon-Fri but Wednesday runs late.
    blocks = tuple(WorkBlock(0, d, time(9, 30), time(18, 30), 60, 60) for d in WEEKDAYS) + tuple(
        WorkBlock(1, d, time(9, 30), time(18, 30), 60, 60, time(20) if d == 2 else None)
        for d in WEEKDAYS
    )
    week = Week(pattern_weeks=2, pattern_anchor=MON, work_blocks=blocks)
    slots = working(suggest(week, Routine()))
    assert SuggestedSlot("working", (0, 1, 3, 4), time(20, 0), 30) in slots  # every week
    assert SuggestedSlot("working", (2,), time(20, 0), 30, week_index=0) in slots
    assert SuggestedSlot("working", (2,), time(21, 30), 30, week_index=1) in slots
