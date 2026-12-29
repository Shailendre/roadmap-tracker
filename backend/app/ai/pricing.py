"""T019: price table and cost function (D7, research R10).

USD per million tokens, from Anthropic's pricing page (checked 2026-12-28).
Cache writes use the 5-minute rate. Decimal avoids float drift in the ledger.
An unknown model raises: a missing price must never be billed as free.
"""

from dataclasses import dataclass
from decimal import Decimal

from app.ai.port import Usage

_M = Decimal(1_000_000)


@dataclass(frozen=True)
class Rate:
    input: Decimal
    output: Decimal
    cache_read: Decimal
    cache_write: Decimal


@dataclass(frozen=True)
class ModelPrice:
    base: Rate
    long_prompt: Rate | None = None  # applies to the whole request above the threshold
    long_prompt_threshold: int = 0


PRICES: dict[str, ModelPrice] = {
    "claude-sonnet-5-6": ModelPrice(
        Rate(Decimal("2"), Decimal("10"), Decimal("0.10"), Decimal("2.50"))
    ),
    "claude-sonnet-5-5": ModelPrice(
        Rate(Decimal("2"), Decimal("10"), Decimal("0.10"), Decimal("2.50"))
    ),
    "claude-haiku-5-5": ModelPrice(
        base=Rate(Decimal("0.10"), Decimal("0.50"), Decimal("0.01"), Decimal("0.125")),
        long_prompt=Rate(Decimal("0.50"), Decimal("2.50"), Decimal("0.05"), Decimal("0.625")),
        long_prompt_threshold=100_000,
    ),
}


class UnknownModelError(KeyError):
    pass


def priced_models() -> set[str]:
    return set(PRICES)


def cost_usd(usage: Usage) -> Decimal:
    try:
        price = PRICES[usage.model]
    except KeyError as exc:
        raise UnknownModelError(usage.model) from exc
    prompt = usage.input_tokens + usage.cache_read_tokens + usage.cache_write_tokens
    rate = price.base
    if price.long_prompt is not None and prompt > price.long_prompt_threshold:
        rate = price.long_prompt
    total = (
        usage.input_tokens * rate.input
        + usage.output_tokens * rate.output
        + usage.cache_read_tokens * rate.cache_read
        + usage.cache_write_tokens * rate.cache_write
    ) / _M
    return total.normalize() if total else Decimal(0)
