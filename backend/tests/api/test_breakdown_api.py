"""T052: POST /roadmaps/{id}/breakdown end to end through the API (design §4.4, §4.5)."""

import time
import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from tests.integration.test_breakdown_job import fixture_llm
from tests.support.app import api_client, auth_headers
from tests.support.openapi import assert_conforms

ROADMAP = {
    "goal": "Ship an AI feature",
    "raw_input": "1. Python for AI\n2. RAG",
    "kind": "technical",
}


def client_with(db: str, *, worker: bool) -> Iterator[TestClient]:
    with api_client(db, worker=worker, llm=fixture_llm("aieng")) as c:
        c.headers.update(auth_headers(str(uuid.uuid4())))
        yield c


@pytest.fixture
def client(migrated_db: str, engine: AsyncEngine) -> Iterator[TestClient]:
    yield from client_with(migrated_db, worker=True)


@pytest.fixture
def idle(migrated_db: str, engine: AsyncEngine) -> Iterator[TestClient]:
    yield from client_with(migrated_db, worker=False)


def new_roadmap(c: TestClient) -> str:
    rid: str = c.post("/api/roadmaps", json=ROADMAP).json()["id"]
    return rid


def test_breakdown_runs_as_a_job_and_fills_the_structure(client: TestClient) -> None:
    rid = new_roadmap(client)
    r = client.post(f"/api/roadmaps/{rid}/breakdown")
    assert r.status_code == 202, r.text
    assert_conforms(r, "post", "/roadmaps/{id}/breakdown")
    job = r.json()
    assert job["kind"] == "breakdown" and job["est_cost_usd"] > 0
    for _ in range(100):
        job = client.get(f"/api/jobs/{job['id']}").json()
        if job["status"] in ("succeeded", "failed"):
            break
        time.sleep(0.05)
    assert job["status"] == "succeeded", job
    structure = client.get(f"/api/roadmaps/{rid}/structure").json()
    assert len(structure["stations"]) == 3
    assert client.get(f"/api/roadmaps/{rid}").json()["ai_spent_usd"] > 0


def test_a_double_tap_returns_the_same_job(idle: TestClient) -> None:
    rid = new_roadmap(idle)
    first = idle.post(f"/api/roadmaps/{rid}/breakdown").json()
    second = idle.post(f"/api/roadmaps/{rid}/breakdown").json()
    assert first["id"] == second["id"]


async def test_over_the_cap_is_402_with_the_manual_path(
    idle: TestClient, engine: AsyncEngine
) -> None:
    rid = new_roadmap(idle)
    async with engine.begin() as conn:
        await conn.execute(
            text("UPDATE roadmap SET ai_cap_usd = 0.001 WHERE id = :id"), {"id": rid}
        )
    r = idle.post(f"/api/roadmaps/{rid}/breakdown")
    assert r.status_code == 402
    assert r.json()["fallback"] == "manual"


async def test_only_a_draft_can_be_broken_down(idle: TestClient, engine: AsyncEngine) -> None:
    rid = new_roadmap(idle)
    async with engine.begin() as conn:
        await conn.execute(text("UPDATE roadmap SET state = 'active' WHERE id = :id"), {"id": rid})
    assert idle.post(f"/api/roadmaps/{rid}/breakdown").status_code == 409
    put = idle.put(f"/api/roadmaps/{rid}/structure", json={"stations": []})
    assert put.status_code == 409
