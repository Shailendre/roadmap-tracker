"""Shared fixtures. DB tests (`@pytest.mark.db`) run against a throwaway `app_test`
database, created fresh each session and migrated with Alembic (so the migrations
themselves are under test). Locally they skip when no Postgres is reachable;
CI sets REQUIRE_DB=1 so they can never skip silently there."""

import asyncio
import os
from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import asyncpg
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

BACKEND = Path(__file__).resolve().parents[1]
ADMIN_URL = os.environ.get(
    "DATABASE_URL", "postgresql+asyncpg://postgres:postgres@127.0.0.1:54322/postgres"
)
TEST_DB = "app_test"


def _dsn(url: str) -> str:
    return make_url(url).set(drivername="postgresql").render_as_string(hide_password=False)


def test_db_url() -> str:
    return make_url(ADMIN_URL).set(database=TEST_DB).render_as_string(hide_password=False)


test_db_url.__test__ = False  # type: ignore[attr-defined]  # not a test


async def _recreate_test_db() -> None:
    conn = await asyncpg.connect(_dsn(ADMIN_URL), timeout=3)
    try:
        await conn.execute(f'DROP DATABASE IF EXISTS "{TEST_DB}" WITH (FORCE)')
        await conn.execute(f'CREATE DATABASE "{TEST_DB}"')
    finally:
        await conn.close()


def alembic_config(url: str) -> Config:
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "migrations"))
    cfg.attributes["database_url"] = url
    return cfg


@pytest.fixture(scope="session")
def migrated_db() -> Iterator[str]:
    try:
        asyncio.run(_recreate_test_db())
    except (OSError, asyncpg.PostgresError) as exc:
        if os.environ.get("REQUIRE_DB"):
            raise
        pytest.skip(f"no Postgres for DB tests ({type(exc).__name__}); run `supabase start`")
    url = test_db_url()
    command.upgrade(alembic_config(url), "head")
    yield url


@pytest.fixture
async def engine(migrated_db: str) -> AsyncIterator[AsyncEngine]:
    eng = create_async_engine(migrated_db, poolclass=NullPool)
    yield eng
    async with eng.begin() as conn:  # clean slate for the next test
        tables = (
            await conn.execute(
                text(
                    "SELECT tablename FROM pg_tables WHERE schemaname = 'public' "
                    "AND tablename <> 'alembic_version'"
                )
            )
        ).scalars()
        names = ", ".join(f'"{t}"' for t in tables)
        if names:
            await conn.execute(text(f"TRUNCATE {names} CASCADE"))
    await eng.dispose()


@pytest.fixture
def sessionmaker(engine: AsyncEngine) -> async_sessionmaker:  # type: ignore[type-arg]
    return async_sessionmaker(engine, expire_on_commit=False)


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        if "integration" in item.path.parts:
            item.add_marker(pytest.mark.db)
