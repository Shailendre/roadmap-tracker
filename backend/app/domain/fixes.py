"""T065: fixes when the finish is later than the target date (design §5.2; RM-7, FR-007).

Each candidate is re-estimated; the three earliest that actually help are offered, each
with its date and the change to apply. When none reaches the target, "move the target
date" is always offered last, so the learner is never left without a way forward.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import date
from typing import Any, Literal

from app.domain.estimator import Calendar, PlanMission, estimate, planned_minutes
from app.domain.policy import Policy

FixKind = Literal["raise_working_target", "raise_free_target", "mark_optional", "move_target_date"]
MAX_RAISED_TARGET = 120
MAX_OPTIONAL_SHARE = 0.2
MAX_FIXES = 3


@dataclass(frozen=True)
class Fix:
    kind: FixKind
    label: str
    finish_date: date
    patch: dict[str, Any]


def _optional_candidates(missions: Sequence[PlanMission], policy: Policy) -> list[PlanMission]:
    """The longest missions whose minutes together stay within a fifth of the total."""
    budget = MAX_OPTIONAL_SHARE * sum(planned_minutes(m, policy) for m in missions)
    chosen: list[PlanMission] = []
    used = 0
    for m in sorted(missions, key=lambda m: -planned_minutes(m, policy)):
        size = planned_minutes(m, policy)
        if used + size <= budget and len(chosen) < len(missions) - 1:
            chosen.append(m)
            used += size
    return chosen


def fixes(
    missions: Sequence[PlanMission],
    policy: Policy,
    cal: Calendar,
    *,
    start: date,
    target: date | None,
) -> list[Fix]:
    if target is None or not missions:
        return []
    base = estimate(missions, policy, cal, start=start).finish_date
    if base <= target:
        return []

    def finish(p: Policy, ms: Sequence[PlanMission] = missions) -> date:
        return estimate(ms, p, cal, start=start).finish_date

    candidates: list[Fix] = []
    for plus in (15, 30):
        raised = min(MAX_RAISED_TARGET, policy.working_target_min + plus)
        if raised > policy.working_target_min:
            p = replace(policy, working_target_min=raised)
            label = f"+{raised - policy.working_target_min} min on working days"
            candidates.append(
                Fix(
                    "raise_working_target",
                    label,
                    finish(p),
                    {"policy": {"working_target_min": raised}},
                )
            )
    raised_free = min(240, policy.free_target_min + 30)
    if raised_free > policy.free_target_min:
        p = replace(policy, free_target_min=raised_free)
        candidates.append(
            Fix(
                "raise_free_target",
                f"+{raised_free - policy.free_target_min} min on free days",
                finish(p),
                {"policy": {"free_target_min": raised_free}},
            )
        )
    if dropped := _optional_candidates(missions, policy):
        ids = {m.id for m in dropped}
        label = (
            f"Mark \u201c{dropped[0].title}\u201d optional"
            if len(dropped) == 1 and dropped[0].title
            else f"Mark {len(dropped)} missions optional"
        )
        rest = [m for m in missions if m.id not in ids]
        candidates.append(
            Fix("mark_optional", label, finish(policy, rest), {"optional_mission_ids": sorted(ids)})
        )

    # Only changes that help, earliest first; duplicates by label are impossible by construction.
    helpful = sorted((c for c in candidates if c.finish_date < base), key=lambda c: c.finish_date)
    if any(c.finish_date <= target for c in helpful):
        return helpful[:MAX_FIXES]
    move = Fix(
        "move_target_date",
        f"Move the target date to {base:%-d %b}",
        base,
        {"target_date": base},
    )
    return [*helpful[: MAX_FIXES - 1], move]
