"""T054: breakdown evals on three reference roadmaps (design §6, research R13).

Calls the real Claude API, so it runs only when asked:
    RUN_EVALS=1 ANTHROPIC_API_KEY=… uv run pytest tests/evals -m eval
Each run costs roughly $0.30 to $1. Pass = every rule check holds (100%) and the
LLM-judged rubric scores at least 4/5. Never part of CI."""

import os
from pathlib import Path

import anthropic
import pytest
from pydantic import BaseModel, Field

from app.ai.claude_adapter import ClaudeAdapter
from app.ai.port import Ok
from app.ai.schemas import RoadmapBreakdown
from app.domain.validation import validate
from app.services.structure import drafts_from_dicts

pytestmark = [
    pytest.mark.eval,
    pytest.mark.skipif(
        not (os.environ.get("RUN_EVALS") and os.environ.get("ANTHROPIC_API_KEY")),
        reason="evals call the real API: set RUN_EVALS=1 and ANTHROPIC_API_KEY",
    ),
]
INPUTS = Path(__file__).parent / "inputs"
CASES = [
    ("aieng.txt", "Ship an AI feature at work", "technical"),
    ("docs_only.txt", "Build and deploy a small web API", "technical"),
    ("other.txt", "Sketch people with confidence", "other"),
]
REASONING, FAST = "claude-sonnet-5-6", "claude-haiku-5-5"
JUDGE_PROMPT = """You review a study plan made from a learner's roadmap. Score 1-5:
- granularity: each mission fits one session of about an hour or less; nothing is lumped together.
- ten_min: each ten_min_version is a small but real action (not "watch/read for 10 minutes").
- projects: each station ends with a concrete project someone could look at.
Be strict: 5 is excellent, 4 is good with small issues, 3 or less needs work."""


class Rubric(BaseModel):
    granularity: int = Field(ge=1, le=5)
    ten_min: int = Field(ge=1, le=5)
    projects: int = Field(ge=1, le=5)
    notes: str


def rule_failures(raw: str, out: RoadmapBreakdown) -> list[str]:
    failures = validate(drafts_from_dicts(out.model_dump()["stations"]))
    for s in out.stations:
        for m in s.missions:
            lazy = m.ten_min_version.lower()
            if ("watch" in lazy or "read" in lazy) and "10 min" in lazy:
                failures.append(f"{m.title}: passive 10-minute version")
            failures += [
                f"{m.title}: source {ref!r} not quoted from the input"
                for ref in m.source_refs
                if ref not in raw
            ]
    return failures


@pytest.fixture(scope="module")
def client() -> anthropic.AsyncAnthropic:
    return anthropic.AsyncAnthropic()


@pytest.mark.parametrize(("file", "goal", "kind"), CASES)
async def test_breakdown_meets_the_rules_and_the_rubric(
    client: anthropic.AsyncAnthropic, file: str, goal: str, kind: str
) -> None:
    raw = (INPUTS / file).read_text()
    result = await ClaudeAdapter(client, REASONING, FAST).breakdown(
        raw_input=raw, goal=goal, kind=kind, context={}
    )
    assert isinstance(result, Ok), result
    out: RoadmapBreakdown = result.value
    assert rule_failures(raw, out) == []

    judged = await client.messages.parse(
        model=REASONING,
        max_tokens=1000,
        system=JUDGE_PROMPT,
        messages=[{"role": "user", "content": out.model_dump_json()}],
        output_format=Rubric,
    )
    rubric = judged.parsed_output
    assert rubric is not None
    score = min(rubric.granularity, rubric.ten_min, rubric.projects)
    assert score >= 4, rubric.notes
