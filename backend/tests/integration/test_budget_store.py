"""T040: the SQL BudgetStore: the roadmap row holds the cap and running total (D7, FR-012);
the ledger row and the total change together."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.ai.budget import LedgerEntry
from app.ai.port import Usage
from app.db.budget_store import SqlBudgetStore
from app.db.models import AiJob, AiSpend, Learner, Roadmap

pytestmark = pytest.mark.db


async def _roadmap(sm: async_sessionmaker[AsyncSession]) -> tuple[uuid.UUID, uuid.UUID]:
    async with sm() as s:
        learner = Learner(auth_user_id=uuid.uuid4())
        s.add(learner)
        await s.flush()
        rm = Roadmap(learner_id=learner.id, goal="g", raw_input="r", kind="technical")
        s.add(rm)
        await s.flush()
        job = AiJob(learner_id=learner.id, roadmap_id=rm.id, kind="breakdown", status="running")
        s.add(job)
        await s.commit()
        return rm.id, job.id


async def test_new_roadmap_has_the_default_cap(engine: AsyncEngine) -> None:
    sm = async_sessionmaker(engine, expire_on_commit=False)
    rm, _ = await _roadmap(sm)
    state = await SqlBudgetStore(sm).get(rm)
    assert (state.cap_usd, state.spent_usd, state.warned_80) == (Decimal(10), Decimal(0), False)


async def test_add_spend_writes_the_ledger_and_the_total(engine: AsyncEngine) -> None:
    sm = async_sessionmaker(engine, expire_on_commit=False)
    rm, job = await _roadmap(sm)
    store = SqlBudgetStore(sm)
    usage = Usage("claude-sonnet-5-6", 1000, 2000)
    await store.add_spend(LedgerEntry(rm, job, usage, Decimal("0.25")), mark_warned=False)
    after = await store.add_spend(LedgerEntry(rm, job, usage, Decimal("0.5")), mark_warned=True)
    assert (after.spent_usd, after.warned_80) == (Decimal("0.75"), True)
    # Warned stays warned.
    again = await store.add_spend(LedgerEntry(rm, job, usage, Decimal(0)), mark_warned=False)
    assert again.warned_80 is True
    async with sm() as s:
        rows = (await s.scalars(select(AiSpend).where(AiSpend.roadmap_id == rm))).all()
    assert sorted(r.cost_usd for r in rows) == [Decimal(0), Decimal("0.25"), Decimal("0.5")]
    assert {(r.model, r.input_tokens, r.output_tokens) for r in rows} == {
        ("claude-sonnet-5-6", 1000, 2000)
    }


async def test_unknown_roadmap_is_an_error(engine: AsyncEngine) -> None:
    with pytest.raises(KeyError):
        await SqlBudgetStore(async_sessionmaker(engine)).get(uuid.uuid4())
