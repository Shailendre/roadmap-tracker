"""T055: the learning plan policy (US4-1, US4-3; PP-1 to PP-7, FR-005)."""

import dataclasses
from datetime import date

import pytest

from app.domain.policy import (
    Policy,
    PolicyVersion,
    defaults_for,
    effective_from_for_save,
    normalise,
    policy_on,
    validate_policy,
)


def test_defaults_30_60_two_a_month_rule_a() -> None:  # US4-1
    p = defaults_for("technical")
    assert (p.working_target_min, p.free_target_min) == (30, 60)
    assert (p.skip_allowance, p.skip_period) == (2, "month")
    assert p.streak_rule == "a_allowance_holds"
    assert (p.learning_factor, p.assume_skips_used) == (1.5, True)


@pytest.mark.parametrize(("kind", "floor"), [("technical", True), ("other", False)])
def test_quiz_floor_follows_the_kind(kind: str, floor: bool) -> None:  # GN-1
    assert defaults_for(kind).quiz_floor is floor  # type: ignore[arg-type]


def test_rule_c_means_no_allowance() -> None:  # PP-7 (c)
    p = normalise(dataclasses.replace(defaults_for("technical"), streak_rule="c_no_allowance"))
    assert p.skip_allowance == 0
    kept = normalise(
        dataclasses.replace(defaults_for("technical"), streak_rule="b_every_miss_resets")
    )
    assert kept.skip_allowance == 2  # rule b keeps the allowance as a planning budget


def test_a_valid_policy_has_no_errors() -> None:
    assert validate_policy(defaults_for("other")) == []


@pytest.mark.parametrize(
    ("change", "error"),
    [
        ({"working_target_min": 5}, "working-day target must be between 10 and 240 minutes"),
        ({"free_target_min": 241}, "free-day target must be between 10 and 240 minutes"),
        ({"skip_allowance": -1}, "skips must be 0 or more"),
        ({"skip_allowance": 8, "skip_period": "week"}, "no more than 7 skips a week"),
        ({"skip_allowance": 32}, "no more than 31 skips a month"),
        ({"learning_factor": 0.9}, "learning-time factor must be between 1 and 3"),
        ({"learning_factor": 3.1}, "learning-time factor must be between 1 and 3"),
    ],
)
def test_invalid_values_are_explained(change: dict[str, object], error: str) -> None:
    p = dataclasses.replace(defaults_for("technical"), **change)  # type: ignore[arg-type]
    assert validate_policy(p) == [error]


# PP-6 / US4-3: a change applies from tomorrow; the past keeps its rules.
def test_a_draft_policy_has_no_start_date_yet() -> None:
    assert effective_from_for_save("draft", today=date(2027, 1, 6)) is None


@pytest.mark.parametrize("state", ["active", "inactive"])
def test_a_change_to_a_live_roadmap_applies_from_tomorrow(state: str) -> None:
    assert effective_from_for_save(state, today=date(2027, 1, 6)) == date(2027, 1, 7)


def test_each_date_resolves_to_the_policy_that_applied_then() -> None:
    v1 = PolicyVersion(1, date(2027, 1, 1), defaults_for("technical"))
    v2 = PolicyVersion(2, date(2027, 1, 7), dataclasses.replace(v1.policy, working_target_min=45))
    versions = [v2, v1]  # order doesn't matter
    assert policy_on(date(2027, 1, 6), versions).working_target_min == 30
    assert policy_on(date(2027, 1, 7), versions).working_target_min == 45
    assert policy_on(date(2027, 3, 1), versions).working_target_min == 45


def test_a_draft_version_applies_from_the_start() -> None:
    v1 = PolicyVersion(1, None, defaults_for("other"))
    assert policy_on(date(2000, 1, 1), [v1]) is v1.policy


def test_a_date_before_any_version_is_an_error() -> None:
    with pytest.raises(LookupError):
        policy_on(date(2026, 12, 31), [PolicyVersion(1, date(2027, 1, 1), Policy())])
