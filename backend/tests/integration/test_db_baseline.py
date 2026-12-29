"""T008: the baseline migration, its sync with the models, and the session/repo base."""

import uuid

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from app.db.base import Base
from app.db.models import Learner
from app.db.repo import LearnerRepo
from app.db.session import make_engine, make_sessionmaker
from tests.conftest import alembic_config

BASELINE_TABLES = {"learner", "ai_job", "ai_spend", "event"}


async def test_baseline_tables_exist(engine: AsyncEngine) -> None:
    async with engine.connect() as conn:
        names = await conn.run_sync(lambda c: set(inspect(c).get_table_names()))
    assert names >= BASELINE_TABLES


async def test_models_and_migrations_are_in_sync(engine: AsyncEngine) -> None:
    async with engine.connect() as conn:
        diff = await conn.run_sync(
            lambda c: compare_metadata(MigrationContext.configure(c), Base.metadata)
        )
    assert diff == []


async def test_deleting_a_learner_cascades(sessionmaker: async_sessionmaker) -> None:  # type: ignore[type-arg]
    async with sessionmaker() as s:
        learner = Learner(auth_user_id=uuid.uuid4())
        s.add(learner)
        await s.flush()
        await s.execute(
            text("INSERT INTO event (learner_id, type, ts) VALUES (:l, 'x', now())"),
            {"l": learner.id},
        )
        await s.delete(learner)
        await s.commit()
        assert (await s.execute(text("SELECT count(*) FROM event"))).scalar_one() == 0


async def test_learner_repo_get_or_create_is_idempotent(sessionmaker: async_sessionmaker) -> None:  # type: ignore[type-arg]
    auth_id = uuid.uuid4()
    async with sessionmaker() as s:
        first = await LearnerRepo(s).get_or_create(auth_id)
        second = await LearnerRepo(s).get_or_create(auth_id)
        await s.commit()
    assert first.id == second.id
    async with sessionmaker() as s:
        assert (await s.execute(text("SELECT count(*) FROM learner"))).scalar_one() == 1


async def test_make_engine_and_sessionmaker_work(migrated_db: str) -> None:
    eng = make_engine(migrated_db)
    try:
        async with make_sessionmaker(eng)() as s:
            assert (await s.execute(text("SELECT 1"))).scalar_one() == 1
    finally:
        await eng.dispose()


@pytest.mark.parametrize("target", ["base"])
def test_downgrade_then_upgrade_round_trips(migrated_db: str, target: str) -> None:
    cfg = alembic_config(migrated_db)
    command.downgrade(cfg, target)
    command.upgrade(cfg, "head")
