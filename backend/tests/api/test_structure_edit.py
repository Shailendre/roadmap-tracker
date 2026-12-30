"""T047: edits made in the structure editor are kept (US3-2, FR-004): rename, split,
merge, reorder and optional. Positions stay gapless; IDs survive edits."""

import uuid
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncEngine

from tests.api.test_structure_manual import HAND_ENTERED, ROADMAP, m
from tests.support.app import api_client, auth_headers


@pytest.fixture
def client(migrated_db: str, engine: AsyncEngine) -> Iterator[TestClient]:
    with api_client(migrated_db, worker=False) as c:
        c.headers.update(auth_headers(str(uuid.uuid4())))
        yield c


@pytest.fixture
def url(client: TestClient) -> str:
    rid = client.post("/api/roadmaps", json=ROADMAP).json()["id"]
    return f"/api/roadmaps/{rid}/structure"


def save(client: TestClient, url: str, body: dict[str, Any]) -> dict[str, Any]:
    r = client.put(url, json=body)
    assert r.status_code == 200, r.text
    out: dict[str, Any] = r.json()
    for s_pos, s in enumerate(out["stations"]):
        assert s["position"] == s_pos
        assert [x["position"] for x in s["missions"]] == list(range(len(s["missions"])))
    return out


def titles(body: dict[str, Any]) -> list[list[str]]:
    return [[x["title"] for x in s["missions"]] for s in body["stations"]]


def test_rename_keeps_the_mission(client: TestClient, url: str) -> None:
    s = save(client, url, HAND_ENTERED)
    first = s["stations"][0]["missions"][0]
    s["stations"][0]["missions"][0] = {**first, "title": "Lines, ghosted"}
    out = save(client, url, s)
    assert out["stations"][0]["missions"][0]["id"] == first["id"]
    assert out["stations"][0]["missions"][0]["title"] == "Lines, ghosted"


def test_reorder_missions_and_stations(client: TestClient, url: str) -> None:
    s = save(client, url, HAND_ENTERED)
    a = s["stations"][0]
    a["missions"] = list(reversed(a["missions"]))
    s["stations"] = list(reversed(s["stations"]))
    out = save(client, url, s)
    assert titles(out) == [
        ["Organic forms", "Texture"],
        ["Boxes", "Ellipses", "Superimposed lines"],
    ]


def test_split_a_mission_in_two(client: TestClient, url: str) -> None:
    s = save(client, url, HAND_ENTERED)
    boxes = s["stations"][0]["missions"][2]
    s["stations"][0]["missions"][2:3] = [
        {**boxes, "title": "Boxes, part 1", "est_minutes": 30},
        {**m("Boxes, part 2", 30)},
    ]
    out = save(client, url, s)
    assert titles(out)[0] == ["Superimposed lines", "Ellipses", "Boxes, part 1", "Boxes, part 2"]
    assert out["stations"][0]["missions"][2]["id"] == boxes["id"]


def test_merge_two_missions(client: TestClient, url: str) -> None:
    s = save(client, url, HAND_ENTERED)
    lines, ellipses = s["stations"][0]["missions"][:2]
    s["stations"][0]["missions"][:2] = [{**lines, "title": "Lines and ellipses", "est_minutes": 70}]
    out = save(client, url, s)
    assert titles(out)[0] == ["Lines and ellipses", "Boxes"]
    ids = {x["id"] for st in out["stations"] for x in st["missions"]}
    assert lines["id"] in ids and ellipses["id"] not in ids


def test_move_a_mission_to_another_station(client: TestClient, url: str) -> None:
    s = save(client, url, HAND_ENTERED)
    texture = s["stations"][1]["missions"].pop()
    s["stations"][0]["missions"].insert(0, texture)
    out = save(client, url, s)
    assert out["stations"][0]["missions"][0]["id"] == texture["id"]
    assert titles(out)[1] == ["Organic forms"]


def test_mark_optional_and_back(client: TestClient, url: str) -> None:
    s = save(client, url, HAND_ENTERED)
    s["stations"][0]["missions"][1]["optional"] = True
    out = save(client, url, s)
    assert out["stations"][0]["missions"][1]["optional"] is True
    out["stations"][0]["missions"][1]["optional"] = False
    assert save(client, url, out)["stations"][0]["missions"][1]["optional"] is False


def test_remove_a_station(client: TestClient, url: str) -> None:
    s = save(client, url, HAND_ENTERED)
    s["stations"].pop(0)
    assert titles(save(client, url, s)) == [["Organic forms", "Texture"]]


def test_a_stale_version_is_refused(client: TestClient, url: str) -> None:
    """Design §9: an optimistic lock, so two tabs can't silently overwrite each other."""
    first = save(client, url, HAND_ENTERED)
    save(client, url, first)  # version moves on
    r = client.put(url, json=first)  # still carries the old version
    assert r.status_code == 409


def test_ids_from_another_roadmap_are_refused(client: TestClient, url: str) -> None:
    s = save(client, url, HAND_ENTERED)
    other_rid = client.post("/api/roadmaps", json=ROADMAP).json()["id"]
    other_url = f"/api/roadmaps/{other_rid}/structure"
    stolen = {"stations": [s["stations"][0]]}
    assert client.put(other_url, json=stolen).status_code == 422
