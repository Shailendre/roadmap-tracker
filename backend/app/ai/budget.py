"""T021: BudgetService, the per-roadmap AI cap (D7, FR-012, research R10).

- `preflight` projects the cost before any call: input tokens via `count_tokens`
  (falling back to chars/3 if that fails) plus the caller's expected output tokens.
  If the projection exceeds the remaining cap → `blocked_cap`. Else if it exceeds
  the confirm threshold ($1) → `awaiting_confirm`. Otherwise → `allowed`.
- `record_spend` writes the ledger and the roadmap's running total in one step, and
  reports crossing 80% exactly once. Spend is always recorded, even past the cap,
  because the API call has already happened.
"""

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal, Protocol

from app.ai.port import Usage
from app.ai.pricing import cost_usd

Status = Literal["allowed", "awaiting_confirm", "blocked_cap"]
WARN_AT = Decimal("0.8")
_CHARS_PER_TOKEN = 3  # conservative: real text is closer to 4


@dataclass(frozen=True)
class BudgetState:
    cap_usd: Decimal
    spent_usd: Decimal
    warned_80: bool

    @property
    def remaining_usd(self) -> Decimal:
        return max(Decimal(0), self.cap_usd - self.spent_usd)


@dataclass(frozen=True)
class LedgerEntry:
    roadmap_id: uuid.UUID
    job_id: uuid.UUID
    usage: Usage
    cost_usd: Decimal
    at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass(frozen=True)
class Decision:
    status: Status
    projected_usd: Decimal
    remaining_usd: Decimal


@dataclass(frozen=True)
class SpendRecord:
    cost_usd: Decimal
    state: BudgetState
    crossed_80: bool


class BudgetStore(Protocol):
    async def get(self, roadmap_id: uuid.UUID) -> BudgetState: ...

    async def add_spend(self, entry: LedgerEntry, *, mark_warned: bool) -> BudgetState:
        """Append the ledger row and add to the running total atomically."""
        ...


class TokenCounter(Protocol):
    async def count_input_tokens(self, *, model: str, system: str, user: str) -> int: ...


class InMemoryBudgetStore:
    """For unit tests and the no-DB demo; the SQL store arrives with the roadmap table."""

    def __init__(self, states: dict[uuid.UUID, BudgetState]) -> None:
        self.states = dict(states)
        self.ledger: list[LedgerEntry] = []

    async def get(self, roadmap_id: uuid.UUID) -> BudgetState:
        return self.states[roadmap_id]

    async def add_spend(self, entry: LedgerEntry, *, mark_warned: bool) -> BudgetState:
        old = self.states[entry.roadmap_id]
        new = BudgetState(old.cap_usd, old.spent_usd + entry.cost_usd, old.warned_80 or mark_warned)
        self.states[entry.roadmap_id] = new
        self.ledger.append(entry)
        return new


class BudgetService:
    def __init__(
        self, store: BudgetStore, counter: TokenCounter, *, confirm_above_usd: Decimal
    ) -> None:
        self.store = store
        self._counter = counter
        self._confirm_above = confirm_above_usd

    async def state(self, roadmap_id: uuid.UUID) -> BudgetState:
        return await self.store.get(roadmap_id)

    async def preflight(
        self,
        roadmap_id: uuid.UUID,
        *,
        model: str,
        system: str,
        user: str,
        expected_output_tokens: int,
    ) -> Decision:
        try:
            input_tokens = await self._counter.count_input_tokens(
                model=model, system=system, user=user
            )
        except Exception:  # counting is an estimate: never block on it
            input_tokens = -(-(len(system) + len(user)) // _CHARS_PER_TOKEN)
        projected = cost_usd(Usage(model, input_tokens, expected_output_tokens))
        remaining = (await self.store.get(roadmap_id)).remaining_usd
        status: Status = "allowed"
        if projected > remaining:
            status = "blocked_cap"
        elif projected > self._confirm_above:
            status = "awaiting_confirm"
        return Decision(status, projected, remaining)

    async def record_spend(
        self, roadmap_id: uuid.UUID, job_id: uuid.UUID, usage: Usage
    ) -> SpendRecord:
        cost = cost_usd(usage)
        before = await self.store.get(roadmap_id)
        crosses = not before.warned_80 and before.spent_usd + cost >= before.cap_usd * WARN_AT
        after = await self.store.add_spend(
            LedgerEntry(roadmap_id, job_id, usage, cost), mark_warned=crosses
        )
        return SpendRecord(cost, after, crosses)
