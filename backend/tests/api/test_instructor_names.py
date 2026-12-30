"""T069: instructor name suggestions (US6-1; IN-1, FR-009, constitution V)."""

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.adapters.clock import FrozenClock
from tests.integration.test_breakdown_job import fixture_llm
from tests.support.app import api_client, auth_headers
from tests.support.openapi import assert_conforms

CLOCK = FrozenClock(datetime(2027, 1, 3, 12, 0, tzinfo=UTC))


def _client(db: str, llm: object | None) -> Iterator[TestClient]:
    with api_client(db, CLOCK, worker=False, llm=llm) as c:
        c.headers.update(auth_headers(str(uuid.uuid4())))
        yield c


@pytest.fixture
def ai(migrated_db: str, engine: AsyncEngine) -> Iterator[TestClient]:
    yield from _client(migrated_db, fixture_llm("aieng"))


@pytest.fixture
def no_ai(migrated_db: str, engine: AsyncEngine) -> Iterator[TestClient]:
    yield from _client(migrated_db, None)  # NullLLM


def roadmap(c: TestClient) -> str:
    body = {"goal": "Ship an AI agent feature", "raw_input": "r", "kind": "technical"}
    rid: str = c.post("/api/roadmaps", json=body).json()["id"]
    return rid


async def test_three_names_with_reasons_and_the_cost_is_recorded(
    ai: TestClient, engine: AsyncEngine
) -> None:
    rid = roadmap(ai)
    r = ai.post(f"/api/roadmaps/{rid}/instructor/suggestions")
    assert r.status_code == 200, r.text
    assert_conforms(r, "post", "/roadmaps/{id}/instructor/suggestions")
    names = r.json()["suggestions"]
    assert [n["name"] for n in names] == ["Professor Agenty", "Dr. Vector", "Coach Tensor"]
    assert all(n["reason"] for n in names)
    async with engine.connect() as conn:
        kind, status, model = (
            await conn.execute(
                text("SELECT kind, status, model FROM ai_job WHERE roadmap_id = :id"), {"id": rid}
            )
        ).one()
        assert (kind, status, model) == ("instructor_names", "succeeded", "claude-haiku-5-5")
        spent = await conn.scalar(
            text("SELECT ai_spent_usd FROM roadmap WHERE id = :id"), {"id": rid}
        )
        assert 0 < spent < 0.01


async def test_asking_again_returns_the_same_names_without_a_new_call(
    ai: TestClient, engine: AsyncEngine
) -> None:
    rid = roadmap(ai)
    first = ai.post(f"/api/roadmaps/{rid}/instructor/suggestions").json()
    assert ai.post(f"/api/roadmaps/{rid}/instructor/suggestions").json() == first
    async with engine.connect() as conn:
        jobs = await conn.scalar(
            text("SELECT count(*) FROM ai_job WHERE roadmap_id = :id"), {"id": rid}
        )
        assert jobs == 1


def test_without_ai_the_learner_types_a_name(no_ai: TestClient) -> None:
    rid = roadmap(no_ai)
    r = no_ai.post(f"/api/roadmaps/{rid}/instructor/suggestions")
    assert r.status_code == 503
    assert r.json()["fallback"] == "type_name"
    put = no_ai.put(f"/api/roadmaps/{rid}/instructor", json={"name": "  Ms. Patience "})
    assert put.status_code == 200, put.text
    assert put.json()["name"] == "Ms. Patience"


def test_not_exactly_three_names_also_falls_back_to_typing(
    migrated_db: str, engine: AsyncEngine
) -> None:
    for c in _client(migrated_db, fixture_llm("names_two")):
        rid = roadmap(c)
        r = c.post(f"/api/roadmaps/{rid}/instructor/suggestions")
        assert r.status_code == 503
        assert r.json()["fallback"] == "type_name"


async def test_a_spent_budget_falls_back_to_typing(ai: TestClient, engine: AsyncEngine) -> None:
    rid = roadmap(ai)
    async with engine.begin() as conn:
        await conn.execute(text("UPDATE roadmap SET ai_cap_usd = 0 WHERE id = :id"), {"id": rid})
    r = ai.post(f"/api/roadmaps/{rid}/instructor/suggestions")
    assert r.status_code == 503
    assert r.json()["fallback"] == "type_name"


def test_someone_elses_roadmap_is_not_found(ai: TestClient) -> None:
    rid = roadmap(ai)
    other = auth_headers(str(uuid.uuid4()))
    assert ai.post(f"/api/roadmaps/{rid}/instructor/suggestions", headers=other).status_code == 404
