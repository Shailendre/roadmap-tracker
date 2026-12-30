"""T040: the SQL BudgetStore. The cap and running total live on the roadmap row (D7);
the ledger row and the total change in one transaction, so they never disagree."""

import uuid

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.ai.budget import BudgetState, LedgerEntry
from app.db.models import AiSpend, Roadmap

_COLS = (Roadmap.ai_cap_usd, Roadmap.ai_spent_usd, Roadmap.ai_warned_80)


class SqlBudgetStore:
    def __init__(self, sessionmaker: async_sessionmaker[AsyncSession]) -> None:
        self._sm = sessionmaker

    async def get(self, roadmap_id: uuid.UUID) -> BudgetState:
        async with self._sm() as s:
            row = (await s.execute(select(*_COLS).where(Roadmap.id == roadmap_id))).one_or_none()
        if row is None:
            raise KeyError(roadmap_id)
        return BudgetState(*row)

    async def add_spend(self, entry: LedgerEntry, *, mark_warned: bool) -> BudgetState:
        u = entry.usage
        async with self._sm.begin() as s:
            s.add(
                AiSpend(
                    job_id=entry.job_id,
                    roadmap_id=entry.roadmap_id,
                    model=u.model,
                    input_tokens=u.input_tokens,
                    output_tokens=u.output_tokens,
                    cache_read_tokens=u.cache_read_tokens,
                    cache_write_tokens=u.cache_write_tokens,
                    cost_usd=entry.cost_usd,
                )
            )
            row = (
                await s.execute(
                    update(Roadmap)
                    .where(Roadmap.id == entry.roadmap_id)
                    .values(
                        ai_spent_usd=Roadmap.ai_spent_usd + entry.cost_usd,
                        ai_warned_80=Roadmap.ai_warned_80 | mark_warned,
                    )
                    .returning(*_COLS)
                )
            ).one_or_none()
            if row is None:
                raise KeyError(entry.roadmap_id)
        return BudgetState(*row)
