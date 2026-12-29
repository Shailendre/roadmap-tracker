"""T026: tone check for everything the instructor says (constitution I, IN-8, IN-9).

Two layers:
1. `check_banned`: a fast, deterministic lint run in CI on every template and string.
   It catches shaming language and claims of having observed the learner.
2. `judge_all`: runs an LLM judge (any async callable) over the copy, in evals.
   With no judge configured it reports `skipped` and never fails silently as a pass.
"""

import re
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass, field
from typing import Literal

Kind = Literal["shaming", "false_observation"]

_PATTERNS: list[tuple[Kind, str]] = [
    ("shaming", r"\byou (?:failed|let (?:me|yourself) down)\b"),
    ("shaming", r"\bno excuses?\b"),
    ("shaming", r"\blazy\b"),
    ("shaming", r"\bwhy didn'?t you\b"),
    ("shaming", r"\bdisappoint(?:ed|ing)\b"),
    ("shaming", r"\bagain\b.{0,3}[!?]|\bAGAIN\b"),
    ("shaming", r"\byou should have\b"),
    ("shaming", r"\bshame\b|\bpathetic\b|\bwasted?\b"),
    ("false_observation", r"\bI (?:saw|watched|noticed|could see) you\b"),
    ("false_observation", r"\bI (?:know|can tell) you (?:studied|worked|didn'?t)\b"),
]
_RULES = [(kind, re.compile(p, re.IGNORECASE)) for kind, p in _PATTERNS]


@dataclass(frozen=True)
class ToneHit:
    kind: Kind
    match: str


def check_banned(text: str) -> list[ToneHit]:
    hits: list[ToneHit] = []
    for kind, pattern in _RULES:
        if m := pattern.search(text):
            hits.append(ToneHit(kind, m.group(0)))
    return hits


@dataclass(frozen=True)
class JudgeVerdict:
    ok: bool
    reason: str = ""


@dataclass(frozen=True)
class JudgedText:
    text: str
    reason: str


@dataclass
class JudgeReport:
    skipped: bool = False
    failures: list[JudgedText] = field(default_factory=list)


async def judge_all(
    texts: Iterable[str], judge: Callable[[str], Awaitable[JudgeVerdict]] | None
) -> JudgeReport:
    if judge is None:
        return JudgeReport(skipped=True)
    report = JudgeReport()
    for text in texts:
        verdict = await judge(text)
        if not verdict.ok:
            report.failures.append(JudgedText(text, verdict.reason))
    return report
