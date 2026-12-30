"""T034: profile, versioned availability and slot suggestions (SC-1, SC-2, SC-4, PQ-1)."""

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

# Wednesday 2027-01-06, 09:30 in Kolkata (04:00 UTC).
CLOCK = FrozenClock(datetime(2027, 1, 6, 4, 0, tzinfo=UTC))
OFFICE = [
    {
        "week_index": 0,
        "weekday": d,
        "start_local": "09:30",
        "end_local": "18:30",
        "commute_before_min": 60,
        "commute_after_min": 60,
    }
    for d in range(5)
]
GYM = [  # no label: the learner never has to say why (PQ-1)
    {"weekday": d, "start_local": "07:00", "end_local": "08:00", "label": None} for d in (1, 3)
]


@pytest.fixture
def client(migrated_db: str, engine: AsyncEngine) -> Iterator[TestClient]:
    with api_client(migrated_db, CLOCK, worker=False) as c:
        c.headers.update(auth_headers(str(uuid.uuid4())))
        yield c


def save_week(client: TestClient, **extra: object) -> dict[str, object]:
    body = {"pattern_weeks": 1, "pattern_anchor": "2027-01-04", "work_blocks": OFFICE}
    r = client.put("/api/availability", json={**body, "commitments": GYM, **extra})
    assert r.status_code == 200, r.text
    assert_conforms(r, "put", "/availability")
    return r.json()  # type: ignore[no-any-return]


def test_profile_starts_with_defaults(client: TestClient) -> None:
    r = client.get("/api/me")
    assert_conforms(r, "get", "/me")
    assert r.json() == {
        "tz": "UTC",
        "learner_type": None,
        "wake_local": "07:00",
        "quiet_start_local": "22:30",
        "after_work_gap_min": 30,
    }


def test_profile_update_stores_learner_type_and_keeps_other_fields(client: TestClient) -> None:
    r = client.put("/api/me", json={"tz": "Asia/Kolkata", "learner_type": "professional"})
    assert r.status_code == 200
    assert_conforms(r, "put", "/me")
    me = client.get("/api/me").json()
    assert (me["tz"], me["learner_type"], me["wake_local"]) == (
        "Asia/Kolkata",
        "professional",
        "07:00",
    )


@pytest.mark.parametrize(
    "bad",
    [
        {"tz": "Mars/Olympus"},
        {"learner_type": "robot"},
        {"after_work_gap_min": 500},
        {"wake_local": "25:00"},
        {"wake_local": "22:30", "quiet_start_local": "22:30"},
    ],
)
def test_profile_rejects_bad_values(client: TestClient, bad: dict[str, object]) -> None:
    assert client.put("/api/me", json=bad).status_code == 422


def test_empty_availability_before_the_first_save(client: TestClient) -> None:
    r = client.get("/api/availability")
    assert_conforms(r, "get", "/availability")
    body = r.json()
    assert (body["version"], body["work_blocks"], body["commitments"]) == (0, [], [])


async def test_each_save_is_a_new_version(client: TestClient, engine: AsyncEngine) -> None:
    client.put("/api/me", json={"tz": "Asia/Kolkata"})
    first = save_week(client)
    assert (first["version"], first["effective_from"]) == (1, "2027-01-06")  # local date
    assert first["commitments"][0]["label"] is None
    second = save_week(client, commitments=[])
    assert second["version"] == 2
    assert client.get("/api/availability").json()["commitments"] == []
    async with engine.connect() as conn:
        versions = (await conn.execute(text("SELECT count(*) FROM availability"))).scalar_one()
    assert versions == 2  # the old week is kept for plans made with it


@pytest.mark.parametrize(
    "bad",
    [
        {"work_blocks": [{**OFFICE[0], "weekday": 7}]},
        {"work_blocks": [{**OFFICE[0], "week_index": 1}]},  # outside a 1-week pattern
        {"work_blocks": [{**OFFICE[0], "end_local": "09:30"}]},  # no length
        {"pattern_weeks": 5},
        {"commitments": [{"weekday": 0, "start_local": "7:00", "end_local": "08:00"}]},
        {"work_blocks": [{**OFFICE[0], "commute_after_min": -5}]},
    ],
)
def test_availability_rejects_bad_weeks(client: TestClient, bad: dict[str, object]) -> None:
    body = {"pattern_weeks": 1, "pattern_anchor": "2027-01-04", "work_blocks": OFFICE, **bad}
    assert client.put("/api/availability", json=body).status_code == 422


def test_suggestions_follow_test_1(client: TestClient) -> None:
    save_week(client)
    r = client.post("/api/availability/suggest-slots")
    assert r.status_code == 200
    assert_conforms(r, "post", "/availability/suggest-slots")
    slots = {
        (s["day_type"], tuple(s["weekdays"]), s["start_local"], s["length_min"]) for s in r.json()
    }
    assert slots == {("working", (0, 1, 2, 3, 4), "20:00", 30), ("free", (5, 6), "09:00", 60)}
    assert {s["state"] for s in r.json()} == {"suggested"}
    assert r.json()[0]["intention"] == "At 8:00 pm, I will study"


def test_the_gap_from_the_profile_is_used(client: TestClient) -> None:
    client.put("/api/me", json={"after_work_gap_min": 60})
    save_week(client)
    working = [
        s
        for s in client.post("/api/availability/suggest-slots").json()
        if s["day_type"] == "working"
    ]
    assert working[0]["start_local"] == "20:30"


def test_a_student_gives_only_commitments_and_gets_free_day_slots(client: TestClient) -> None:
    client.put("/api/me", json={"learner_type": "student"})
    classes = [{"weekday": d, "start_local": "10:00", "end_local": "16:00"} for d in range(5)]
    r = client.put(
        "/api/availability",
        json={"pattern_weeks": 1, "pattern_anchor": "2027-01-04", "commitments": classes},
    )
    assert r.status_code == 200
    kinds = {s["day_type"] for s in client.post("/api/availability/suggest-slots").json()}
    assert kinds == {"free"}
