"""T035: confirming slots as implementation intentions (SC-5, MO-2), and holidays (LJ-2)."""

import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from app.db.repo import LearnerRepo
from app.services.availability import AvailabilityService
from tests.support.app import api_client, auth_headers
from tests.support.openapi import assert_conforms

ME = uuid.uuid4()
EVENING = {
    "day_type": "working",
    "weekdays": [0, 1, 2, 3, 4],
    "start_local": "20:30",
    "length_min": 30,
    "cue": "After dinner",
    "place": "at my desk",
    "state": "confirmed",
}


@pytest.fixture
def client(migrated_db: str, engine: AsyncEngine) -> Iterator[TestClient]:
    with api_client(migrated_db, worker=False) as c:
        c.headers.update(auth_headers(str(ME)))
        yield c


def test_confirming_a_slot_returns_the_intention(client: TestClient) -> None:
    r = client.post("/api/slots", json=EVENING)
    assert r.status_code == 201, r.text
    assert_conforms(r, "post", "/slots")
    body = r.json()
    assert body["intention"] == "After dinner, at 8:30 pm, I will study at my desk"
    assert (body["state"], body["cue"], body["place"]) == (
        "confirmed",
        "After dinner",
        "at my desk",
    )
    listed = client.get("/api/slots")
    assert_conforms(listed, "get", "/slots")
    assert [s["id"] for s in listed.json()] == [body["id"]]


def test_cue_and_place_are_optional(client: TestClient) -> None:
    r = client.post("/api/slots", json={**EVENING, "cue": None, "place": None})
    assert r.json()["intention"] == "At 8:30 pm, I will study"


def test_edit_confirm_and_retire(client: TestClient) -> None:
    slot = client.post("/api/slots", json={**EVENING, "state": "suggested"}).json()
    r = client.patch(
        f"/api/slots/{slot['id']}", json={"state": "confirmed", "start_local": "21:00"}
    )
    assert r.status_code == 200
    assert_conforms(r, "patch", "/slots/{id}")
    assert (r.json()["state"], r.json()["start_local"]) == ("confirmed", "21:00")
    client.patch(f"/api/slots/{slot['id']}", json={"state": "retired"})
    assert client.get("/api/slots").json() == []
    again = client.patch(f"/api/slots/{slot['id']}", json={"state": "confirmed"})
    assert again.status_code == 409  # retired is final; make a new slot instead


async def test_only_confirmed_slots_are_ever_used(
    client: TestClient,
    sessionmaker: async_sessionmaker,  # type: ignore[type-arg]
) -> None:
    confirmed = client.post("/api/slots", json=EVENING).json()
    client.post("/api/slots", json={**EVENING, "state": "suggested", "start_local": "21:00"})
    retired = client.post("/api/slots", json={**EVENING, "start_local": "22:00"}).json()
    client.patch(f"/api/slots/{retired['id']}", json={"state": "retired"})
    async with sessionmaker() as s:
        learner = await LearnerRepo(s).get_or_create(ME)
        used = await AvailabilityService(s).confirmed_slots(learner.id)
    assert [str(x.id) for x in used] == [confirmed["id"]]


@pytest.mark.parametrize(
    "bad",
    [
        {"weekdays": []},
        {"weekdays": [0, 0]},
        {"weekdays": [7]},
        {"length_min": 5},
        {"start_local": "25:00"},
        {"state": "retired"},
        {"week_index": 4},
        {"cue": "x" * 121},
    ],
)
def test_bad_slots_are_rejected(client: TestClient, bad: dict[str, object]) -> None:
    assert client.post("/api/slots", json={**EVENING, **bad}).status_code == 422


def test_someone_elses_slot_is_404(client: TestClient) -> None:
    mine = client.post("/api/slots", json=EVENING).json()
    other = auth_headers(str(uuid.uuid4()))  # overrides the client's own token
    r = client.patch(f"/api/slots/{mine['id']}", json={"state": "retired"}, headers=other)
    assert r.status_code == 404


def test_marking_a_holiday_twice_updates_its_kind(client: TestClient) -> None:
    r = client.post("/api/holidays", json={"date": "2027-01-26", "kind": "holiday"})
    assert r.status_code == 201
    assert_conforms(r, "post", "/holidays")
    client.post("/api/holidays", json={"date": "2027-01-26", "kind": "leave"})
    listed = client.get("/api/holidays")
    assert_conforms(listed, "get", "/holidays")
    assert listed.json() == [{"date": "2027-01-26", "kind": "leave"}]
