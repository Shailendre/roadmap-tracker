"""T031: slot suggester properties (constitution VI, SC-002).

The oracle marks every busy or asleep minute of the pattern independently of the
suggester's interval maths, then checks each suggestion against it."""

from datetime import date, time, timedelta
from zoneinfo import ZoneInfo

from hypothesis import given, settings
from hypothesis import strategies as st

from app.domain.slot_suggester import DAY, SuggestedSlot, suggest
from app.domain.time import local_date, local_to_instant
from app.domain.week import Commitment, Routine, Week, WorkBlock

MON = date(2027, 1, 4)
half_hours = st.integers(0, 47).map(lambda i: time(i // 2, (i % 2) * 30))
quarter_minutes = st.integers(0, 6).map(lambda i: i * 15)


@st.composite
def weeks(draw: st.DrawFn) -> tuple[Week, Routine]:
    n = draw(st.integers(1, 2))
    blocks = []
    for w in range(n):
        for d in draw(st.sets(st.integers(0, 6), max_size=6)):
            start, end = draw(half_hours), draw(half_hours)
            if start == end:
                continue
            late = draw(st.one_of(st.none(), half_hours))
            blocks.append(
                WorkBlock(w, d, start, end, draw(quarter_minutes), draw(quarter_minutes), late)
            )
    commitments = []
    for _ in range(draw(st.integers(0, 4))):
        start, end = draw(half_hours), draw(half_hours)
        if start != end:
            wi = draw(st.one_of(st.none(), st.integers(0, n - 1)))
            commitments.append(Commitment(draw(st.integers(0, 6)), start, end, wi))
    wake = draw(half_hours)
    awake_h = draw(st.integers(8, 20))
    quiet_m = (wake.hour * 60 + wake.minute + awake_h * 60) % DAY
    routine = Routine(wake, time(quiet_m // 60, quiet_m % 60), draw(st.sampled_from([0, 30, 45])))
    week = Week(MON, n, tuple(blocks), tuple(commitments))
    return week, routine


def m(t: time) -> int:
    return t.hour * 60 + t.minute


def span(a: time, b: time) -> int:
    return (m(b) - m(a)) % DAY or DAY


def unavailable_minutes(week: Week, routine: Routine) -> set[int]:
    period = week.pattern_weeks * 7 * DAY
    out: set[int] = set()

    def mark(start: int, length: int) -> None:
        out.update((start + i) % period for i in range(length))

    for b in week.work_blocks:
        s = (b.week_index * 7 + b.weekday) * DAY + m(b.start)
        length = max(span(b.start, b.end), span(b.start, b.late_until) if b.late_until else 0)
        mark(s - b.commute_before_min, b.commute_before_min + length + b.commute_after_min)
    for c in week.commitments:
        for w in range(week.pattern_weeks) if c.week_index is None else [c.week_index]:
            mark((w * 7 + c.weekday) * DAY + m(c.start), span(c.start, c.end))
    for day in range(week.pattern_weeks * 7):  # asleep: quiet_start → wake
        mark(day * DAY + m(routine.quiet_start), span(routine.quiet_start, routine.wake))
    return out


def occurrences(week: Week, slot: SuggestedSlot) -> list[int]:
    """Absolute start minutes of every day this slot applies to."""
    working = {(b.week_index, b.weekday) for b in week.work_blocks}
    starts = []
    for w in range(week.pattern_weeks) if slot.week_index is None else [slot.week_index]:
        for d in slot.weekdays:
            if ((w, d) in working) == (slot.day_type == "working"):
                starts.append((w * 7 + d) * DAY + m(slot.start))
    return starts


@settings(max_examples=300, deadline=None)
@given(weeks())
def test_no_suggestion_overlaps_busy_time_or_sleep(case: tuple[Week, Routine]) -> None:
    week, routine = case
    blocked = unavailable_minutes(week, routine)
    period = week.pattern_weeks * 7 * DAY
    for slot in suggest(week, routine):
        assert slot.length_min >= 10
        for start in occurrences(week, slot):
            minutes = {(start + i) % period for i in range(slot.length_min)}
            assert not minutes & blocked, slot


@settings(max_examples=300, deadline=None)
@given(weeks())
def test_working_day_slots_avoid_work_and_the_gap_after_it(case: tuple[Week, Routine]) -> None:
    """Test 1 in general: from leaving for work until home + gap, nothing is suggested.
    (A slot before work is allowed: it is the fallback when evenings have no room.)"""
    week, routine = case
    period = week.pattern_weeks * 7 * DAY
    for slot in suggest(week, routine):
        if slot.day_type != "working":
            continue
        for start in occurrences(week, slot):
            w, d = divmod(start // DAY, 7)
            for b in week.work_blocks:
                if (b.week_index, b.weekday) != (w, d):
                    continue
                begin = (w * 7 + d) * DAY + m(b.start) - b.commute_before_min
                length = max(
                    span(b.start, b.end), span(b.start, b.late_until) if b.late_until else 0
                )
                home_plus_gap = begin + b.commute_before_min + length + b.commute_after_min
                home_plus_gap += routine.gap_min
                no_go = {(begin + i) % period for i in range(home_plus_gap - begin)}
                used = {(start + i) % period for i in range(slot.length_min)}
                assert not used & no_go, slot


@settings(max_examples=300, deadline=None)
@given(weeks())
def test_each_day_gets_at_most_one_slot(case: tuple[Week, Routine]) -> None:
    week, routine = case
    seen: set[int] = set()
    for slot in suggest(week, routine):
        for start in occurrences(week, slot):
            day = start // DAY
            assert day not in seen
            seen.add(day)


ZONES = [
    "Asia/Kolkata",
    "Europe/London",
    "America/New_York",
    "America/Santiago",  # DST change at midnight
    "Australia/Lord_Howe",  # 30-minute DST shift
]


@settings(max_examples=500, deadline=None)
@given(
    st.sampled_from(ZONES),
    st.dates(date(2026, 1, 1), date(2028, 12, 31)),
    half_hours,
)
def test_a_slot_time_lands_on_its_own_date_in_any_zone(tz: str, d: date, start: time) -> None:
    instant = local_to_instant(d, start, tz)
    landed = local_date(instant, tz)
    # A DST gap can only push a time just before midnight onto the next day.
    assert landed == d or (start >= time(23) and landed == d + timedelta(days=1))
    # Never earlier than the wall time asked for: gaps move forward, never back.
    wall = instant.astimezone(ZoneInfo(tz))
    assert (wall.date(), wall.time()) >= (d, start)
