"""T056: the streak rule, said back in one plain sentence (US4-2, PP-7, FR-006, SC-007)."""

import dataclasses

import pytest

from app.copy.tone import check_banned
from app.domain.policy import Policy, streak_sentence

KEPT = "Your best streak is always kept."
MISS = "If you miss a day without using a skip, your streak restarts."


def p(rule: str, n: int = 2, period: str = "month") -> Policy:
    return dataclasses.replace(Policy(), streak_rule=rule, skip_allowance=n, skip_period=period)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("policy", "sentence"),
    [
        (
            p("a_allowance_holds"),
            f"You have 2 skips a month. {MISS} {KEPT}",
        ),
        (
            p("a_allowance_holds", 1, "week"),
            f"You have 1 skip a week. {MISS} {KEPT}",
        ),
        (
            p("a_allowance_holds", 5, "roadmap"),
            f"You have 5 skips for this whole roadmap. {MISS} {KEPT}",
        ),
        (p("a_allowance_holds", 0), f"If you miss a day, your streak restarts. {KEPT}"),
        (
            p("b_every_miss_resets"),
            f"Every missed day restarts your streak. {KEPT}",
        ),  # quickstart row 5
        (
            p("c_no_allowance", 0),
            f"There are no skips: every missed day restarts your streak. {KEPT}",
        ),
    ],
)
def test_each_rule_reads_as_one_plain_sentence(policy: Policy, sentence: str) -> None:
    assert streak_sentence(policy) == sentence


@pytest.mark.parametrize("rule", ["a_allowance_holds", "b_every_miss_resets", "c_no_allowance"])
@pytest.mark.parametrize("period", ["week", "month", "roadmap"])
@pytest.mark.parametrize("n", [0, 1, 3])
def test_every_sentence_passes_the_tone_check(rule: str, period: str, n: int) -> None:
    text = streak_sentence(p(rule, n, period))
    assert check_banned(text) == []
    assert text.endswith(KEPT)
