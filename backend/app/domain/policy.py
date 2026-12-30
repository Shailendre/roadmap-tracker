"""The learning plan policy (FR-005). Phase 4 holds only what the roadmap's kind implies
(GN-1: the kind only sets defaults); versions, validation and the streak sentence arrive
with US4 (T057)."""

from dataclasses import dataclass
from typing import Literal

Kind = Literal["technical", "other"]
SkipPeriod = Literal["week", "month", "roadmap"]
StreakRule = Literal["a_allowance_holds", "b_every_miss_resets", "c_no_allowance"]


@dataclass(frozen=True)
class PolicyDefaults:
    working_target_min: int = 30  # D2
    free_target_min: int = 60
    skip_allowance: int = 2  # PP-5
    skip_period: SkipPeriod = "month"
    streak_rule: StreakRule = "a_allowance_holds"  # PP-7 (a) preselected
    quiz_floor: bool = True
    learning_factor: float = 1.5  # R11
    assume_skips_used: bool = True


def defaults_for(kind: Kind) -> PolicyDefaults:
    """The quiz floor is on for technical roadmaps and off for other ones (US2-3)."""
    return PolicyDefaults(quiz_floor=kind == "technical")
