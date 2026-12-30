"""T058: GET/PUT /roadmaps/{id}/policy (US4; PP-1 to PP-7, FR-005, D23)."""

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.adapters.clock import FrozenClock
from tests.support.app import api_client, auth_headers
from tests.support.openapi import assert_conforms

# Wednesday 2027-01-06 (the learner's zone defaults to UTC).
CLOCK = FrozenClock(datetime(2027, 1, 6, 12, 0, tzinfo=UTC))


@pytest.fixture
def client(migrated_db: str, engine: AsyncEngine) -> Iterator[TestClient]:
    with api_client(migrated_db, CLOCK, worker=False) as c:
        c.headers.update(auth_headers(str(uuid.uuid4())))
        yield c


def roadmap(c: TestClient, kind: str = "technical") -> str:
    rid: str = c.post("/api/roadmaps", json={"goal": "g", "raw_input": "r", "kind": kind}).json()[
        "id"
    ]
    return rid


def test_a_new_roadmap_shows_the_defaults_unsaved(client: TestClient) -> None:
    rid = roadmap(client, "other")
    r = client.get(f"/api/roadmaps/{rid}/policy")
    assert r.status_code == 200
    assert_conforms(r, "get", "/roadmaps/{id}/policy")
    body = r.json()
    assert (body["version"], body["effective_from"]) == (0, None)
    assert (body["working_target_min"], body["free_target_min"]) == (30, 60)
    assert (body["skip_allowance"], body["skip_period"], body["streak_rule"]) == (
        2,
        "month",
        "a_allowance_holds",
    )
    assert body["quiz_floor"] is False
    assert body["streak_rule_sentence"].startswith("You have 2 skips a month.")


def test_saving_on_a_draft_keeps_one_version_without_a_start(client: TestClient) -> None:
    rid = roadmap(client)
    url = f"/api/roadmaps/{rid}/policy"
    r = client.put(url, json={"working_target_min": 45, "streak_rule": "b_every_miss_resets"})
    assert r.status_code == 200, r.text
    assert_conforms(r, "put", "/roadmaps/{id}/policy")
    assert (r.json()["version"], r.json()["effective_from"]) == (1, None)
    assert (
        r.json()["streak_rule_sentence"]
        == "Every missed day restarts your streak. Your best streak is always kept."
    )
    again = client.put(url, json={**r.json(), "free_target_min": 90}).json()
    assert (again["version"], again["working_target_min"], again["free_target_min"]) == (1, 45, 90)
    assert client.get(url).json() == again


def test_fields_left_out_keep_their_value(client: TestClient) -> None:
    rid = roadmap(client)
    url = f"/api/roadmaps/{rid}/policy"
    client.put(url, json={"skip_allowance": 4, "skip_period": "week"})
    body = client.put(url, json={"quiz_floor": False}).json()
    assert (body["skip_allowance"], body["skip_period"], body["quiz_floor"]) == (4, "week", False)


def test_rule_c_stores_no_allowance(client: TestClient) -> None:
    rid = roadmap(client)
    body = client.put(f"/api/roadmaps/{rid}/policy", json={"streak_rule": "c_no_allowance"}).json()
    assert body["skip_allowance"] == 0


def test_invalid_values_list_what_to_fix(client: TestClient) -> None:
    rid = roadmap(client)
    r = client.put(
        f"/api/roadmaps/{rid}/policy", json={"working_target_min": 5, "learning_factor": 4}
    )
    assert r.status_code == 422
    assert r.json()["errors"] == [
        "working-day target must be between 10 and 240 minutes",
        "learning-time factor must be between 1 and 3",
    ]


async def test_a_change_to_an_active_roadmap_applies_from_tomorrow(
    client: TestClient, engine: AsyncEngine
) -> None:  # US4-3, PP-6
    rid = roadmap(client)
    url = f"/api/roadmaps/{rid}/policy"
    client.put(url, json={"working_target_min": 30})
    async with engine.begin() as conn:  # stands in for accept (Phase 7), which sets the start
        await conn.execute(text("UPDATE roadmap SET state = 'active' WHERE id = :id"), {"id": rid})
        await conn.execute(
            text("UPDATE policy SET effective_from = '2027-01-01' WHERE roadmap_id = :id"),
            {"id": rid},
        )
    first = client.put(url, json={"working_target_min": 45}).json()
    assert (first["version"], first["effective_from"]) == (2, "2027-01-07")
    second = client.put(url, json={"working_target_min": 50}).json()  # same day: same version
    assert (second["version"], second["effective_from"], second["working_target_min"]) == (
        2,
        "2027-01-07",
        50,
    )
    async with engine.connect() as conn:
        rows = (
            await conn.execute(
                text(
                    "SELECT version, effective_from, working_target_min FROM policy "
                    "WHERE roadmap_id = :id ORDER BY version"
                ),
                {"id": rid},
            )
        ).all()
    assert [(v, str(d), m) for v, d, m in rows] == [(1, "2027-01-01", 30), (2, "2027-01-07", 50)]


async def test_an_archived_roadmap_policy_cannot_change(
    client: TestClient, engine: AsyncEngine
) -> None:
    rid = roadmap(client)
    async with engine.begin() as conn:
        await conn.execute(
            text("UPDATE roadmap SET state = 'archived' WHERE id = :id"), {"id": rid}
        )
    assert client.put(f"/api/roadmaps/{rid}/policy", json={}).status_code == 409


def test_someone_elses_policy_is_not_found(client: TestClient) -> None:
    rid = roadmap(client)
    other = auth_headers(str(uuid.uuid4()))
    assert client.get(f"/api/roadmaps/{rid}/policy", headers=other).status_code == 404
    assert client.put(f"/api/roadmaps/{rid}/policy", headers=other, json={}).status_code == 404
