"""The learner's tentative week (FR-001, IN-4): pure value objects.

Times are local wall times, read in the learner's zone (constitution VI). A block whose
end is not after its start crosses midnight (a night shift). Weekday: Monday = 0.
"""

from dataclasses import dataclass, field
from datetime import date, time
from typing import Literal

DayType = Literal["working", "free"]
HolidayKind = Literal["holiday", "leave"]


@dataclass(frozen=True)
class WorkBlock:
    week_index: int
    weekday: int
    start: time
    end: time
    commute_before_min: int = 0
    commute_after_min: int = 0
    late_until: time | None = None  # a regular late day: work runs until this time


@dataclass(frozen=True)
class Commitment:
    weekday: int
    start: time
    end: time
    week_index: int | None = None  # None = every week of the pattern
    label: str | None = None  # optional, never required (PQ-1)


@dataclass(frozen=True)
class Week:
    pattern_anchor: date
    pattern_weeks: int = 1  # 1..4, rotating shifts (G8)
    work_blocks: tuple[WorkBlock, ...] = field(default_factory=tuple)
    commitments: tuple[Commitment, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not 1 <= self.pattern_weeks <= 4:
            raise ValueError("pattern_weeks must be 1 to 4")
        for b in self.work_blocks:
            if not (0 <= b.week_index < self.pattern_weeks and 0 <= b.weekday <= 6):
                raise ValueError("work block outside the pattern")
            if b.start == b.end:
                raise ValueError("a work block needs a length")
        for c in self.commitments:
            in_pattern = c.week_index is None or 0 <= c.week_index < self.pattern_weeks
            if not (in_pattern and 0 <= c.weekday <= 6) or c.start == c.end:
                raise ValueError("commitment outside the pattern or without a length")


@dataclass(frozen=True)
class Routine:
    wake: time = time(7, 0)
    quiet_start: time = time(22, 30)  # Q3 default
    gap_min: int = 30  # after getting home (G1)

    def __post_init__(self) -> None:
        if self.wake == self.quiet_start:
            raise ValueError("wake and quiet time must differ")
        if not 0 <= self.gap_min <= 240:
            raise ValueError("gap must be 0 to 240 minutes")
