"""T070: set the instructor, tone and teaching notes (US6-2, US6-3; IN-3, IN-5, MO-1)."""

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncEngine

from app.adapters.clock import FrozenClock
from tests.support.app import api_client, auth_headers
from tests.support.openapi import assert_conforms

CLOCK = FrozenClock(datetime(2027, 1, 3, 12, 0, tzinfo=UTC))


@pytest.fixture
def client(migrated_db: str, engine: AsyncEngine) -> Iterator[TestClient]:
    with api_client(migrated_db, CLOCK, worker=False) as c:
        c.headers.update(auth_headers(str(uuid.uuid4())))
        yield c


def roadmap(c: TestClient, **extra: Any) -> str:
    body = {"goal": "Ship an AI agent feature", "raw_input": "r", "kind": "technical", **extra}
    rid: str = c.post("/api/roadmaps", json=body).json()["id"]
    return rid


def test_no_instructor_yet(client: TestClient) -> None:
    rid = roadmap(client)
    r = client.get(f"/api/roadmaps/{rid}/instructor")
    assert r.status_code == 200
    assert_conforms(r, "get", "/roadmaps/{id}/instructor")
    assert r.json() == {"name": None, "tone": "balanced"}


def test_the_tone_defaults_to_balanced_and_can_be_gentle_or_strict(
    client: TestClient,
) -> None:  # US6-2
    rid = roadmap(client)
    r = client.put(f"/api/roadmaps/{rid}/instructor", json={"name": "Professor Agenty"})
    assert r.status_code == 200, r.text
    assert_conforms(r, "put", "/roadmaps/{id}/instructor")
    assert r.json() == {"name": "Professor Agenty", "tone": "balanced"}
    for tone in ("gentle", "strict"):
        body = {"name": "Professor Agenty", "tone": tone}
        assert client.put(f"/api/roadmaps/{rid}/instructor", json=body).json()["tone"] == tone
    assert client.get(f"/api/roadmaps/{rid}/instructor").json()["tone"] == "strict"
    bad = client.put(f"/api/roadmaps/{rid}/instructor", json={"name": "P", "tone": "harsh"})
    assert bad.status_code == 422


@pytest.mark.parametrize("name", ["", "   ", "x" * 61])
def test_a_name_is_needed_and_short(client: TestClient, name: str) -> None:
    rid = roadmap(client)
    assert client.put(f"/api/roadmaps/{rid}/instructor", json={"name": name}).status_code == 422


def test_teaching_notes_start_from_what_the_learner_wrote(client: TestClient) -> None:  # US6-3
    rid = roadmap(
        client,
        background="Backend developer, 6 years",
        why="So I can lead the AI work on my team",
        identity_statement="I am someone who ships AI features",
    )
    client.put(f"/api/roadmaps/{rid}/instructor", json={"name": "Professor Agenty"})
    r = client.get(f"/api/roadmaps/{rid}/teaching-notes")
    assert r.status_code == 200
    assert_conforms(r, "get", "/roadmaps/{id}/teaching-notes")
    notes = [(n["kind"], n["text"], n["source"]) for n in r.json()]
    assert notes == [
        ("goal", "Ship an AI agent feature", "learner"),
        ("background", "Backend developer, 6 years", "learner"),
        ("why", "So I can lead the AI work on my team", "learner"),
        ("identity", "I am someone who ships AI features", "learner"),
    ]


def test_only_the_notes_that_exist_and_never_twice(client: TestClient) -> None:
    rid = roadmap(client)  # no background, why or identity
    client.put(f"/api/roadmaps/{rid}/instructor", json={"name": "A"})
    client.patch(f"/api/roadmaps/{rid}", json={"why": "To change jobs"})
    client.put(f"/api/roadmaps/{rid}/instructor", json={"name": "B"})  # renamed: notes re-read
    kinds = [
        (n["kind"], n["text"]) for n in client.get(f"/api/roadmaps/{rid}/teaching-notes").json()
    ]
    assert kinds == [("goal", "Ship an AI agent feature"), ("why", "To change jobs")]


def test_no_notes_before_an_instructor(client: TestClient) -> None:
    rid = roadmap(client)
    assert client.get(f"/api/roadmaps/{rid}/teaching-notes").json() == []


def test_someone_elses_instructor_is_not_found(client: TestClient) -> None:
    rid = roadmap(client)
    other = auth_headers(str(uuid.uuid4()))
    assert client.get(f"/api/roadmaps/{rid}/instructor", headers=other).status_code == 404
    put = client.put(f"/api/roadmaps/{rid}/instructor", json={"name": "A"}, headers=other)
    assert put.status_code == 404
    assert client.get(f"/api/roadmaps/{rid}/teaching-notes", headers=other).status_code == 404
