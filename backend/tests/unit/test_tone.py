"""T026: tone check for instructor copy (constitution I, IN-8, IN-9)."""

import pytest

from app.copy.tone import JudgeVerdict, check_banned, judge_all

KIND = [
    "Professor Agenty: time for tonight's session.",
    "No problem. Rest well, and we'll pick it up tomorrow.",
    "Your streak restarts today. Your best streak of 12 days is still yours.",
    "Fresh start: tonight is a good night for 10 minutes.",
    "If you miss a day without using a skip, your streak restarts. "
    "Your best streak is always kept.",
]

SHAMING = [
    ("You failed to study again.", "shaming"),
    ("No excuses tonight!", "shaming"),
    ("Don't be lazy, open the course.", "shaming"),
    ("Why didn't you finish yesterday?", "shaming"),
    ("I'm disappointed in you.", "shaming"),
    ("You broke your streak AGAIN.", "shaming"),
    ("I saw you studied for 30 minutes.", "false_observation"),
    ("I watched you work through the lesson.", "false_observation"),
]


@pytest.mark.parametrize("text", KIND)
def test_kind_copy_passes(text: str) -> None:
    assert check_banned(text) == []


@pytest.mark.parametrize(("text", "kind"), SHAMING)
def test_shaming_or_false_observation_is_flagged(text: str, kind: str) -> None:
    hits = check_banned(text)
    assert hits, text
    assert hits[0].kind == kind


async def test_judge_runner_collects_failures_and_skips_without_a_judge() -> None:
    async def judge(text: str) -> JudgeVerdict:
        return JudgeVerdict(ok="guilt" not in text, reason="guilt trip")

    report = await judge_all(["Kind words.", "A small guilt trip."], judge)
    assert [r.text for r in report.failures] == ["A small guilt trip."]
    assert (await judge_all(["x"], None)).skipped is True
