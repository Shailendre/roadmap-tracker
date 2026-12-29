"""T007: settings come from the environment, with safe defaults."""

import pytest
from pydantic import ValidationError

from app.config import Settings


def make(**env: str) -> Settings:
    return Settings(_env_file=None, **env)  # type: ignore[call-arg]


def test_defaults_are_safe_without_ai() -> None:
    s = make(allowed_email="me@example.com")
    assert s.llm_adapter == "null"
    assert s.model_reasoning == "claude-sonnet-5-6"
    assert s.model_fast == "claude-haiku-5-5"
    assert s.ai_cap_usd_default == 10


def test_claude_adapter_requires_an_api_key() -> None:
    with pytest.raises(ValidationError, match="ANTHROPIC_API_KEY"):
        make(allowed_email="me@example.com", llm_adapter="claude")


def test_unknown_adapter_is_rejected() -> None:
    with pytest.raises(ValidationError):
        make(allowed_email="me@example.com", llm_adapter="gpt")


def test_allowed_email_is_required_and_normalised() -> None:
    with pytest.raises(ValidationError):
        make()
    assert make(allowed_email="  Me@Example.COM ").allowed_email == "me@example.com"


def test_secrets_are_not_shown_in_repr() -> None:
    s = make(allowed_email="me@example.com", llm_adapter="claude", anthropic_api_key="sk-secret")
    assert "sk-secret" not in repr(s)
