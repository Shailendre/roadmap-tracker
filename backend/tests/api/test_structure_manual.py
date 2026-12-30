"""T046: with no AI, the breakdown offers the manual path, and hand entry works (US3-3, PQ-8)."""

import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncEngine

from tests.support.app import api_client, auth_headers
from tests.support.openapi import assert_conforms

ROADMAP = {"goal": "Learn to draw", "raw_input": "Drawabox lessons 1-7", "kind": "other"}


def m(title: str, minutes: int = 30, **kw: object) -> dict[str, object]:
    return {
        "title": title,
        "full_version": f"Do {title} fully",
        "ten_min_version": f"Ten minutes of {title}",
        "finish_criteria": f"{title} page finished",
        "est_minutes": minutes,
        **kw,
    }


HAND_ENTERED = {
    "stations": [
        {
            "title": "Lines and boxes",
            "project_title": "A page of 50 boxes",
            "project_description": "Post it for critique",
            "missions": [m("Superimposed lines"), m("Ellipses", 40), m("Boxes", 60)],
        },
        {
            "title": "Organic forms",
            "project_title": "A sausage study",
            "missions": [m("Organic forms", 45), m("Texture", 50, optional=True)],
        },
    ]
}


@pytest.fixture
def client(migrated_db: str, engine: AsyncEngine) -> Iterator[TestClient]:
    with api_client(migrated_db, worker=False) as c:  # NullLLM: no AI
        c.headers.update(auth_headers(str(uuid.uuid4())))
        yield c


@pytest.fixture
def roadmap_id(client: TestClient) -> str:
    rid: str = client.post("/api/roadmaps", json=ROADMAP).json()["id"]
    return rid


def test_breakdown_without_ai_offers_the_manual_path(client: TestClient, roadmap_id: str) -> None:
    r = client.post(f"/api/roadmaps/{roadmap_id}/breakdown")
    assert r.status_code == 503
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["fallback"] == "manual"


def test_a_new_roadmap_has_an_empty_structure(client: TestClient, roadmap_id: str) -> None:
    r = client.get(f"/api/roadmaps/{roadmap_id}/structure")
    assert r.status_code == 200
    assert_conforms(r, "get", "/roadmaps/{id}/structure")
    assert r.json() == {"stations": [], "structure_version": 0}


def test_hand_entered_stations_and_missions_are_saved(client: TestClient, roadmap_id: str) -> None:
    r = client.put(f"/api/roadmaps/{roadmap_id}/structure", json=HAND_ENTERED)
    assert r.status_code == 200, r.text
    assert_conforms(r, "put", "/roadmaps/{id}/structure")
    body = r.json()
    assert body["structure_version"] == 1
    assert [s["title"] for s in body["stations"]] == ["Lines and boxes", "Organic forms"]
    missions = [x for s in body["stations"] for x in s["missions"]]
    assert [x["title"] for x in missions] == [
        "Superimposed lines",
        "Ellipses",
        "Boxes",
        "Organic forms",
        "Texture",
    ]
    assert all(x["id"] and x["state"] == "planned" for x in missions)
    assert {x["duration_basis"] for x in missions} == {"estimated"}  # IN-9: hand entry too
    assert missions[-1]["optional"] is True
    assert body["stations"][1]["project_description"] == ""
    assert client.get(f"/api/roadmaps/{roadmap_id}/structure").json() == body


def test_hand_entry_follows_the_same_rules_as_the_ai(client: TestClient, roadmap_id: str) -> None:
    bad = {
        "stations": [{**HAND_ENTERED["stations"][0], "missions": [m("Lines", ten_min_version=" ")]}]
    }  # type: ignore[dict-item]
    r = client.put(f"/api/roadmaps/{roadmap_id}/structure", json=bad)
    assert r.status_code == 422
    assert r.json()["errors"] == ["station 1, mission 1: 10-minute version is required"]
    too_long = {"stations": [{**HAND_ENTERED["stations"][0], "missions": [m("Lines", 601)]}]}  # type: ignore[dict-item]
    assert client.put(f"/api/roadmaps/{roadmap_id}/structure", json=too_long).status_code == 422


def test_a_client_cannot_claim_a_measured_duration(client: TestClient, roadmap_id: str) -> None:
    sneaky = {
        "stations": [
            {**HAND_ENTERED["stations"][0], "missions": [m("Lines", duration_basis="measured")]}
        ]
    }  # type: ignore[dict-item]
    r = client.put(f"/api/roadmaps/{roadmap_id}/structure", json=sneaky)
    assert r.status_code == 200
    assert r.json()["stations"][0]["missions"][0]["duration_basis"] == "estimated"


def test_someone_elses_structure_is_not_found(client: TestClient, roadmap_id: str) -> None:
    other = auth_headers(str(uuid.uuid4()))
    assert client.get(f"/api/roadmaps/{roadmap_id}/structure", headers=other).status_code == 404
    r = client.put(f"/api/roadmaps/{roadmap_id}/structure", headers=other, json=HAND_ENTERED)
    assert r.status_code == 404
    assert client.post(f"/api/roadmaps/{roadmap_id}/breakdown", headers=other).status_code == 404
