"""T032: slot suggestion (design §4.3, FR-002). Pure: no I/O, no clock, no zone.

The shift pattern is a circular timeline of `pattern_weeks * 7 * 1440` minutes. Busy
time (office, commute, late days, commitments) is subtracted from each day's waking
window [wake, quiet_start). Then:
- working day: start ≥ home (office end or late_until, plus commute) + gap
- free day:    start ≥ wake + 2 h
The first window that fits the day type's target is used, with the start rounded up to
:00 or :30. If none fits, the longest free window (≥ 10 min) is offered, flagged
`short` when it is shorter than the target. Identical suggestions are grouped by weekday.
A suggestion that holds in every week of the pattern has `week_index=None`.
"""

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import time

from app.domain.day_types import is_working_weekday
from app.domain.week import DayType, Routine, Week

DAY = 1440
FREE_DAY_START_AFTER_WAKE = 120
MIN_WINDOW = 10
DEFAULT_TARGETS: Mapping[DayType, int] = {"working": 30, "free": 60}  # D9

Interval = tuple[int, int]


@dataclass(frozen=True)
class SuggestedSlot:
    day_type: DayType
    weekdays: tuple[int, ...]
    start: time
    length_min: int
    short: bool = False
    week_index: int | None = None


def _m(t: time) -> int:
    return t.hour * 60 + t.minute


def _span(start: time, end: time) -> int:
    """Minutes from start to end; an end at or before the start is on the next day."""
    return (_m(end) - _m(start)) % DAY or DAY


def _busy(week: Week) -> list[Interval]:
    """Every busy interval on the circular pattern timeline, in absolute minutes."""
    out: list[Interval] = []
    for b in week.work_blocks:
        day0 = (b.week_index * 7 + b.weekday) * DAY
        start = day0 + _m(b.start)
        end = start + _span(b.start, b.late_until or b.end)
        if b.late_until is not None:
            end = max(end, start + _span(b.start, b.end))
        out.append((start - b.commute_before_min, end + b.commute_after_min))
    for c in week.commitments:
        weeks = range(week.pattern_weeks) if c.week_index is None else (c.week_index,)
        for w in weeks:
            start = (w * 7 + c.weekday) * DAY + _m(c.start)
            out.append((start, start + _span(c.start, c.end)))
    return out


def _home(week: Week, w: int, weekday: int) -> int:
    """When the learner is home on a working day (absolute minutes)."""
    homes = []
    for b in week.work_blocks:
        if b.week_index == w and b.weekday == weekday:
            start = (w * 7 + weekday) * DAY + _m(b.start)
            end = start + max(
                _span(b.start, b.end), _span(b.start, b.late_until) if b.late_until else 0
            )
            homes.append(end + b.commute_after_min)
    return max(homes)


def _subtract(window: Interval, busy: list[Interval], period: int) -> list[Interval]:
    free = [window]
    for b0, b1 in busy:
        for shift in (-period, 0, period):  # the timeline is circular
            s0, s1 = b0 + shift, b1 + shift
            nxt = []
            for f0, f1 in free:
                if s1 <= f0 or s0 >= f1:
                    nxt.append((f0, f1))
                    continue
                if f0 < s0:
                    nxt.append((f0, s0))
                if s1 < f1:
                    nxt.append((s1, f1))
            free = nxt
    return [f for f in free if f[1] > f[0]]


def _round_up(minute: int, day0: int) -> int:
    rel = minute - day0
    return day0 + -(-rel // 30) * 30


def _for_day(
    week: Week, routine: Routine, busy: list[Interval], w: int, weekday: int, target: int
) -> tuple[DayType, int, int, bool] | None:
    """(day_type, start minute of day, length, short) for one day of the pattern."""
    period = week.pattern_weeks * 7 * DAY
    day0 = (w * 7 + weekday) * DAY
    wake = day0 + _m(routine.wake)
    window = (wake, wake + _span(routine.wake, routine.quiet_start))
    working = is_working_weekday(week, w, weekday)
    kind: DayType = "working" if working else "free"
    if working:
        home = _home(week, w, weekday)
        earliest = home + routine.gap_min
        busy = [*busy, (home, earliest)]  # the gap after work is kept free, even in a fallback
    else:
        earliest = wake + FREE_DAY_START_AFTER_WAKE
    # A day's slot must start on that calendar day (it may run past midnight), or it
    # would be filed under the wrong weekday.
    free = [(f0, f1) for f0, f1 in _subtract(window, busy, period) if f0 < day0 + DAY]
    for f0, f1 in free:
        start = _round_up(max(f0, earliest), day0)
        if start < day0 + DAY and start + target <= f1:
            return kind, start - day0, target, False
    candidates = [f for f in free if f[1] - f[0] >= MIN_WINDOW]
    if not candidates:
        return None
    f0, f1 = max(candidates, key=lambda f: (f[1] - f[0], -f[0]))
    rounded = _round_up(f0, day0)
    fits = rounded < day0 + DAY and rounded + min(target, f1 - f0) <= f1
    start = rounded if fits else f0
    length = min(target, f1 - start)
    return kind, start - day0, length, length < target


def suggest(
    week: Week, routine: Routine, targets: Mapping[DayType, int] = DEFAULT_TARGETS
) -> list[SuggestedSlot]:
    busy = _busy(week)
    # (day_type, weekday) → {week index: (start, length, short)}
    per_week: dict[tuple[DayType, int], dict[int, tuple[int, int, bool]]] = defaultdict(dict)
    weeks_with: dict[tuple[DayType, int], int] = defaultdict(int)  # weeks of that day type
    for w in range(week.pattern_weeks):
        for weekday in range(7):
            kind: DayType = "working" if is_working_weekday(week, w, weekday) else "free"
            weeks_with[(kind, weekday)] += 1
            found = _for_day(week, routine, busy, w, weekday, targets[kind])
            if found is not None:
                per_week[(kind, weekday)][w] = found[1:]

    groups: dict[tuple[DayType, int, int, bool, int | None], list[int]] = defaultdict(list)
    for (kind, weekday), by_week in per_week.items():
        choices = set(by_week.values())
        if len(choices) == 1 and len(by_week) == weeks_with[(kind, weekday)]:
            start, length, short = choices.pop()
            groups[(kind, start, length, short, None)].append(weekday)
        else:
            for w, (start, length, short) in by_week.items():
                groups[(kind, start, length, short, w)].append(weekday)

    slots = [
        SuggestedSlot(
            kind, tuple(sorted(days)), time((start // 60) % 24, start % 60), length, short, w
        )
        for (kind, start, length, short, w), days in groups.items()
    ]
    return sorted(slots, key=lambda s: (s.day_type != "working", s.week_index or 0, s.weekdays))
