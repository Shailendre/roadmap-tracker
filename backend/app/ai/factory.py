"""Builds the InstructorLLM chosen by LLM_ADAPTER: claude | null | fixture."""

import anthropic

from app.ai.claude_adapter import ClaudeAdapter
from app.ai.fixture_client import FixtureClient
from app.ai.null_adapter import NullLLM
from app.ai.port import InstructorLLM
from app.config import Settings


async def _no_sleep(_: float) -> None:
    return None


def build_llm(settings: Settings) -> InstructorLLM:
    if settings.llm_adapter == "claude":
        assert settings.anthropic_api_key is not None  # guaranteed by Settings validation
        client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key.get_secret_value())
        return ClaudeAdapter(client, settings.model_reasoning, settings.model_fast)
    if settings.llm_adapter == "fixture":
        return ClaudeAdapter(
            FixtureClient(settings.llm_fixtures_dir),  # type: ignore[arg-type]
            settings.model_reasoning,
            settings.model_fast,
            sleep=_no_sleep,
        )
    return NullLLM()
