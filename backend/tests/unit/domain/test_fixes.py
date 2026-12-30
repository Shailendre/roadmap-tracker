"""T062: fixes when the target date is missed (US5-2; RM-7, FR-007, design §5.2)."""

from datetime import date

from app.domain.estimator import PlanMission, estimate
from app.domain.fixes import fixes
from app.domain.policy import Policy
from tests.unit.domain.test_estimator import CAL, MON

POLICY = Policy(assume_skips_used=False)
MISSIONS = [PlanMission(f"m{i}", 45, title=f"Mission {i}") for i in range(30)]


def base() -> date:
    return estimate(MISSIONS, POLICY, CAL, start=MON).finish_date


def test_no_fixes_when_the_target_is_met() -> None:
    assert fixes(MISSIONS, POLICY, CAL, start=MON, target=base()) == []
    assert fixes(MISSIONS, POLICY, CAL, start=MON, target=None) == []


def test_up_to_three_fixes_each_with_its_date_earliest_first() -> None:
    finish = base()
    target = date.fromordinal(finish.toordinal() - 7)
    out = fixes(MISSIONS, POLICY, CAL, start=MON, target=target)
    assert 1 <= len(out) <= 3
    assert all(f.finish_date < finish for f in out if f.kind != "move_target_date")
    dates = [f.finish_date for f in out if f.kind != "move_target_date"]
    assert dates == sorted(dates)
    labels = [f.label for f in out]
    assert "+15 min on working days" in labels or "+30 min on working days" in labels


def test_each_fix_carries_the_change_to_apply() -> None:
    target = date.fromordinal(base().toordinal() - 7)
    for f in fixes(MISSIONS, POLICY, CAL, start=MON, target=target):
        if f.kind == "raise_working_target":
            assert f.patch["policy"]["working_target_min"] in (45, 60)
        elif f.kind == "raise_free_target":
            assert f.patch["policy"]["free_target_min"] == 90
        elif f.kind == "mark_optional":
            ids = f.patch["optional_mission_ids"]
            assert ids and set(ids) <= {m.id for m in MISSIONS}
            assert f.label.startswith("Mark")
        elif f.kind == "move_target_date":
            assert f.patch["target_date"] == f.finish_date


def test_moving_the_target_is_offered_last_when_nothing_reaches_it() -> None:
    impossible = MON  # no change can finish on the first day
    out = fixes(MISSIONS, POLICY, CAL, start=MON, target=impossible)
    assert out[-1].kind == "move_target_date"
    assert out[-1].finish_date == base()
    assert out[-1].label == f"Move the target date to {base():%-d %b}"
    assert len(out) <= 3


def test_optional_never_drops_more_than_a_fifth_of_the_minutes() -> None:
    target = date.fromordinal(base().toordinal() - 3)
    for f in fixes(MISSIONS, POLICY, CAL, start=MON, target=target):
        if f.kind == "mark_optional":
            dropped = sum(m.minutes for m in MISSIONS if m.id in f.patch["optional_mission_ids"])
            assert dropped <= 0.2 * sum(m.minutes for m in MISSIONS)
