"""T032: day type resolver (design §5.1). Working days are office days of the shift
pattern; every other day, and any holiday or leave, is a free day (SC-2, LJ-2)."""

from collections.abc import Mapping
from datetime import date

from app.domain.week import DayType, HolidayKind, Week


def week_index(d: date, week: Week) -> int:
    return ((d - week.pattern_anchor).days // 7) % week.pattern_weeks


def is_working_weekday(week: Week, w: int, weekday: int) -> bool:
    return any(b.week_index == w and b.weekday == weekday for b in week.work_blocks)


def day_type(d: date, week: Week, holidays: Mapping[date, HolidayKind] | None = None) -> DayType:
    if holidays and d in holidays:
        return "free"
    return "working" if is_working_weekday(week, week_index(d, week), d.weekday()) else "free"
