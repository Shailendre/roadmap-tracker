"""T017: adapter selection by LLM_ADAPTER, and the recorded-fixture mode."""

from pathlib import Path

from app.ai.claude_adapter import ClaudeAdapter
from app.ai.factory import build_llm
from app.ai.null_adapter import NullLLM
from app.ai.port import Ok, Unavailable
from app.ai.schemas import RoadmapBreakdown
from app.config import Settings

FIXTURES = Path(__file__).resolve().parents[1] / "llm_fixtures"


def settings(**kw: str) -> Settings:
    return Settings(_env_file=None, allowed_email="me@example.com", **kw)  # type: ignore[call-arg]


def test_null_is_the_default() -> None:
    assert isinstance(build_llm(settings()), NullLLM)


def test_claude_adapter_when_configured() -> None:
    llm = build_llm(settings(llm_adapter="claude", anthropic_api_key="sk-test"))
    assert isinstance(llm, ClaudeAdapter)


async def test_fixture_mode_replays_recorded_outputs_with_usage() -> None:
    llm = build_llm(settings(llm_adapter="fixture", llm_fixtures_dir=str(FIXTURES)))
    result = await llm.breakdown(raw_input="x", goal="g", kind="technical", context={})
    assert isinstance(result, Ok)
    assert isinstance(result.value, RoadmapBreakdown)
    assert len(result.value.stations) == 2
    assert result.usage is not None and result.usage.output_tokens == 9140


async def test_fixture_mode_without_a_recording_is_unavailable() -> None:
    llm = build_llm(settings(llm_adapter="fixture", llm_fixtures_dir=str(FIXTURES)))
    result = await llm.plan_change(request_text="x", structure={})
    assert isinstance(result, Unavailable)
