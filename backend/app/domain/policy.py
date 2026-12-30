"""T057: the learning plan policy (FR-005, FR-006; PP-1 to PP-7).

The policy is the learner's own rules for a roadmap: daily targets by day type, the
skip allowance, the streak rule, the quiz floor and the learning-time factor. Slots
are not part of it (D23): the plan uses every confirmed slot.

Versions (PP-6): while the roadmap is a draft there is one version with no start date.
Once the roadmap is live, a change applies from tomorrow in the learner's zone, and
each date resolves to the version that applied then.
"""

from dataclasses import dataclass, replace
from datetime import date, timedelta
from typing import Literal

Kind = Literal["technical", "other"]
SkipPeriod = Literal["week", "month", "roadmap"]
StreakRule = Literal["a_allowance_holds", "b_every_miss_resets", "c_no_allowance"]

MIN_TARGET, MAX_TARGET = 10, 240  # the same range as a slot's length
MAX_SKIPS: dict[SkipPeriod, int] = {"week": 7, "month": 31, "roadmap": 365}
MIN_FACTOR, MAX_FACTOR = 1.0, 3.0


@dataclass(frozen=True)
class Policy:
    working_target_min: int = 30  # D2
    free_target_min: int = 60
    skip_allowance: int = 2  # PP-5
    skip_period: SkipPeriod = "month"
    streak_rule: StreakRule = "a_allowance_holds"  # PP-7 (a) preselected
    quiz_floor: bool = True
    learning_factor: float = 1.5  # R11
    assume_skips_used: bool = True


@dataclass(frozen=True)
class PolicyVersion:
    version: int
    effective_from: date | None  # None: a draft's policy, which applies from the start
    policy: Policy


def defaults_for(kind: Kind) -> Policy:
    """The quiz floor is on for technical roadmaps and off for other ones (US2-3)."""
    return Policy(quiz_floor=kind == "technical")


def normalise(p: Policy) -> Policy:
    """Rule (c) has no allowance: whatever was typed, it stores 0."""
    if p.streak_rule == "c_no_allowance" and p.skip_allowance != 0:
        return replace(p, skip_allowance=0)
    return p


def validate_policy(p: Policy) -> list[str]:
    errors: list[str] = []
    for label, value in (("working-day", p.working_target_min), ("free-day", p.free_target_min)):
        if not MIN_TARGET <= value <= MAX_TARGET:
            errors.append(f"{label} target must be between {MIN_TARGET} and {MAX_TARGET} minutes")
    if p.skip_allowance < 0:
        errors.append("skips must be 0 or more")
    elif p.skip_allowance > (most := MAX_SKIPS[p.skip_period]):
        where = "for one roadmap" if p.skip_period == "roadmap" else f"a {p.skip_period}"
        errors.append(f"no more than {most} skips {where}")
    if not MIN_FACTOR <= p.learning_factor <= MAX_FACTOR:
        errors.append("learning-time factor must be between 1 and 3")
    return errors


def effective_from_for_save(roadmap_state: str, *, today: date) -> date | None:
    """PP-6: a draft's policy has no start yet (accept sets it); a live roadmap's change
    applies from tomorrow, so today keeps the rules it started with."""
    return None if roadmap_state == "draft" else today + timedelta(days=1)


def policy_on(day: date, versions: list[PolicyVersion]) -> Policy:
    """The highest version whose start is on or before `day` (no start = from the start)."""
    applying = [v for v in versions if v.effective_from is None or v.effective_from <= day]
    if not applying:
        raise LookupError(f"no policy applies on {day}")
    return max(applying, key=lambda v: v.version).policy


_PERIOD = {"week": "a week", "month": "a month", "roadmap": "for this whole roadmap"}
_KEPT = "Your best streak is always kept."


def streak_sentence(p: Policy) -> str:
    """US4-2: the chosen rule said back plainly (constitution I: no shaming)."""
    if p.streak_rule == "b_every_miss_resets":
        return f"Every missed day restarts your streak. {_KEPT}"
    if p.streak_rule == "c_no_allowance":
        return f"There are no skips: every missed day restarts your streak. {_KEPT}"
    if p.skip_allowance == 0:
        return f"If you miss a day, your streak restarts. {_KEPT}"
    skips = "1 skip" if p.skip_allowance == 1 else f"{p.skip_allowance} skips"
    return (
        f"You have {skips} {_PERIOD[p.skip_period]}. "
        f"If you miss a day without using a skip, your streak restarts. {_KEPT}"
    )
