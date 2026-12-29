"""T018: cost from usage (D7, research R10). Prices per million tokens, checked 2026-12-28."""

from decimal import Decimal

import pytest

from app.ai.port import Usage
from app.ai.pricing import UnknownModelError, cost_usd, priced_models
from app.config import Settings


def test_sonnet_5_6_input_output() -> None:
    # 6k in * $2/M + 9k out * $10/M = 0.012 + 0.09
    assert cost_usd(Usage("claude-sonnet-5-6", 6_000, 9_000)) == Decimal("0.102")


def test_sonnet_cache_read_and_write() -> None:
    # 1M cache read * $0.10 + 1M 5-min cache write * $2.50
    u = Usage("claude-sonnet-5-6", cache_read_tokens=1_000_000, cache_write_tokens=1_000_000)
    assert cost_usd(u) == Decimal("2.60")


def test_haiku_5_5_short_prompt() -> None:
    # 25k in * $0.10/M + 1k out * $0.50/M
    assert cost_usd(Usage("claude-haiku-5-5", 25_000, 1_000)) == Decimal("0.003")


def test_haiku_5_5_long_prompt_tier_applies_to_the_whole_request() -> None:
    # Prompt over 100k (input + cache read + cache write) → $0.50 in / $2.50 out
    u = Usage(
        "claude-haiku-5-5", input_tokens=90_000, cache_read_tokens=20_000, output_tokens=1_000
    )
    assert cost_usd(u) == Decimal("0.045") + Decimal("0.001") + Decimal("0.0025")


def test_unknown_model_is_an_error_not_free() -> None:
    with pytest.raises(UnknownModelError):
        cost_usd(Usage("claude-made-up-9", 1, 1))


def test_every_configured_model_has_a_price() -> None:
    s = Settings(_env_file=None, allowed_email="me@example.com")  # type: ignore[call-arg]
    assert {s.model_reasoning, s.model_fast} <= priced_models()
