"""T020: the per-roadmap AI budget (D7: $10 for the roadmap's lifetime; FR-012)."""

import uuid
from decimal import Decimal

import pytest

from app.ai.budget import BudgetService, BudgetState, InMemoryBudgetStore
from app.ai.port import Usage

ROADMAP = uuid.uuid4()
JOB = uuid.uuid4()


class FixedCounter:
    def __init__(self, tokens: int) -> None:
        self.tokens = tokens

    async def count_input_tokens(self, *, model: str, system: str, user: str) -> int:
        return self.tokens


class BrokenCounter:
    async def count_input_tokens(self, *, model: str, system: str, user: str) -> int:
        raise RuntimeError("count_tokens unavailable")


def service(spent: str = "0", cap: str = "10", tokens: int = 6_000, counter=None) -> BudgetService:  # type: ignore[no-untyped-def]
    store = InMemoryBudgetStore({ROADMAP: BudgetState(Decimal(cap), Decimal(spent), False)})
    return BudgetService(store, counter or FixedCounter(tokens), confirm_above_usd=Decimal("1"))


async def preflight(svc: BudgetService, output_tokens: int = 9_000):  # type: ignore[no-untyped-def]
    return await svc.preflight(
        ROADMAP,
        model="claude-sonnet-5-6",
        system="s",
        user="u",
        expected_output_tokens=output_tokens,
    )


async def test_projected_within_remaining_is_allowed() -> None:
    d = await preflight(service())  # 6k in + 9k out on sonnet = $0.102
    assert d.status == "allowed"
    assert d.projected_usd == Decimal("0.102")
    assert d.remaining_usd == Decimal("10")


async def test_projected_over_remaining_is_blocked_cap() -> None:
    d = await preflight(service(spent="9.95"))
    assert d.status == "blocked_cap"


async def test_projected_over_one_dollar_awaits_confirmation() -> None:
    d = await preflight(service(tokens=200_000), output_tokens=60_000)  # 0.4 + 0.6 = $1.00
    assert d.status == "allowed"  # exactly $1 is not "more than $1"
    d = await preflight(service(tokens=200_000), output_tokens=61_000)
    assert d.status == "awaiting_confirm"


async def test_cap_is_checked_before_the_confirm_threshold() -> None:
    d = await preflight(service(spent="9.50", tokens=200_000), output_tokens=100_000)
    assert d.status == "blocked_cap"


async def test_token_count_failure_falls_back_to_a_conservative_estimate() -> None:
    svc = service(counter=BrokenCounter())
    d = await svc.preflight(
        ROADMAP,
        model="claude-sonnet-5-6",
        system="x" * 300,
        user="y" * 2_700,
        expected_output_tokens=0,
    )
    assert d.status == "allowed"
    assert d.projected_usd == Decimal("0.002")  # 3000 chars / 3 = 1000 tokens * $2/M


async def test_record_spend_updates_ledger_and_spent() -> None:
    svc = service(spent="1")
    rec = await svc.record_spend(ROADMAP, JOB, Usage("claude-sonnet-5-6", 6_000, 9_000))
    assert rec.cost_usd == Decimal("0.102")
    assert rec.state.spent_usd == Decimal("1.102")
    assert rec.crossed_80 is False
    store = svc.store
    assert isinstance(store, InMemoryBudgetStore)
    assert [(e.job_id, e.cost_usd) for e in store.ledger] == [(JOB, Decimal("0.102"))]


async def test_crossing_80_percent_warns_exactly_once() -> None:
    svc = service(spent="7.95")
    first = await svc.record_spend(ROADMAP, JOB, Usage("claude-sonnet-5-6", 6_000, 9_000))
    second = await svc.record_spend(ROADMAP, JOB, Usage("claude-sonnet-5-6", 6_000, 9_000))
    assert (first.crossed_80, second.crossed_80) == (True, False)


async def test_spend_is_recorded_even_past_the_cap() -> None:
    # The API call already happened: the ledger must tell the truth (D7).
    svc = service(spent="9.99")
    rec = await svc.record_spend(ROADMAP, JOB, Usage("claude-sonnet-5-6", 6_000, 9_000))
    assert rec.state.spent_usd == Decimal("10.092")
    assert rec.state.remaining_usd == Decimal("0")


async def test_unknown_roadmap_is_an_error() -> None:
    with pytest.raises(KeyError):
        await service().state(uuid.uuid4())
