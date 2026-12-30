"""T064 (+ T067): estimate and accept through the API (US5-1, US5-2, US5-4; FR-007, FR-008)."""

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.adapters.clock import FrozenClock
from tests.support.app import api_client, auth_headers
from tests.support.openapi import assert_conforms

# Sunday 2027-01-03, noon UTC: the plan starts tomorrow, Monday 2027-01-04.
CLOCK = FrozenClock(datetime(2027, 1, 3, 12, 0, tzinfo=UTC))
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
EVENINGS = {
    "day_type": "working",
    "weekdays": [0, 1, 2, 3, 4],
    "start_local": "20:00",
    "length_min": 30,
    "cue": "dinner",
    "place": "my desk",
    "state": "confirmed",
}
WEEKENDS = {
    "day_type": "free",
    "weekdays": [5, 6],
    "start_local": "09:00",
    "length_min": 60,
    "state": "confirmed",
}


def mission(title: str, minutes: int = 45, **kw: Any) -> dict[str, Any]:
    return {
        "title": title,
        "full_version": f"{title} fully",
        "ten_min_version": f"{title} in 10",
        "finish_criteria": f"{title} done",
        "est_minutes": minutes,
        **kw,
    }


STRUCTURE = {
    "stations": [
        {
            "title": "Basics",
            "project_title": "CLI chat",
            "missions": [mission("Python", 60), mission("APIs", 30), mission("Prompts", 45)],
        },
        {
            "title": "RAG",
            "project_title": "Ask your notes",
            "missions": [mission("Embeddings"), mission("Vector DBs", 30, optional=True)],
        },
    ]
}


@pytest.fixture
def client(migrated_db: str, engine: AsyncEngine) -> Iterator[TestClient]:
    with api_client(migrated_db, CLOCK, worker=False) as c:
        c.headers.update(auth_headers(str(uuid.uuid4())))
        yield c


def ready_roadmap(
    c: TestClient,
    *,
    slots: bool = True,
    structure: bool = True,
    policy: bool = True,
    **roadmap: Any,
) -> str:
    c.put(
        "/api/availability",
        json={
            "pattern_weeks": 1,
            "pattern_anchor": "2027-01-04",
            "work_blocks": OFFICE,
            "commitments": [],
        },
    )
    if slots:
        c.post("/api/slots", json=EVENINGS)
        c.post("/api/slots", json=WEEKENDS)
    rid: str = c.post(
        "/api/roadmaps",
        json={"goal": "Ship an AI feature", "raw_input": "r", "kind": "technical", **roadmap},
    ).json()["id"]
    if structure:
        assert c.put(f"/api/roadmaps/{rid}/structure", json=STRUCTURE).status_code == 200
    if policy:
        c.put(f"/api/roadmaps/{rid}/policy", json={"assume_skips_used": False})
    return rid


# --- estimate (T067, US5-1) -------------------------------------------------------------
def test_the_estimate_places_the_missions_and_says_it_is_an_estimate(client: TestClient) -> None:
    rid = ready_roadmap(client)
    r = client.post(f"/api/roadmaps/{rid}/estimate")
    assert r.status_code == 200, r.text
    assert_conforms(r, "post", "/roadmaps/{id}/estimate")
    e = r.json()
    # 60+30+45+45 = 180 min at 30 on weekdays: Mon, Tue (Python), Wed (APIs), Thu-Fri (Prompts);
    # 15 min are left on Friday, so Embeddings starts there and ends on Saturday (free day, 60).
    # The optional mission is left out.
    assert (e["start_date"], e["finish_date"]) == ("2027-01-04", "2027-01-09")
    assert (e["total_minutes"], e["session_count"], e["basis"]) == (180, 6, "estimated")
    assert (e["target_date"], e["achievable"], e["fixes"]) == (None, None, [])
    assert len(e["first_days"]) == 14
    assert e["first_days"][0] == {
        "date": "2027-01-04",
        "day_type": "working",
        "missions": ["Python"],
        "minutes": 30,
    }
    assert e["first_days"][6]["minutes"] == 0  # Sunday: nothing left to do


def test_a_what_if_changes_the_estimate_but_saves_nothing(client: TestClient) -> None:
    rid = ready_roadmap(client)
    faster = client.post(f"/api/roadmaps/{rid}/estimate", json={"working_target_min": 60}).json()
    assert faster["finish_date"] < "2027-01-09"
    assert client.get(f"/api/roadmaps/{rid}/policy").json()["working_target_min"] == 30


def test_a_missed_target_is_said_plainly_with_fixes(client: TestClient) -> None:  # US5-2
    rid = ready_roadmap(client, target_date="2027-01-07")
    e = client.post(f"/api/roadmaps/{rid}/estimate").json()
    assert (e["target_date"], e["achievable"]) == ("2027-01-07", False)
    assert 1 <= len(e["fixes"]) <= 3
    assert all(f["finish_date"] and f["label"] and f["patch"] for f in e["fixes"])


def test_no_study_days_is_explained(client: TestClient) -> None:
    rid = ready_roadmap(client, slots=False)
    r = client.post(f"/api/roadmaps/{rid}/estimate")
    assert r.status_code == 409
    assert r.json()["reasons"] == ["Confirm at least one study slot (step 1)."]


# --- accept (T064, US5-4) ----------------------------------------------------------------
@pytest.mark.parametrize(
    ("setup", "reason"),
    [
        ({"slots": False}, "Confirm at least one study slot (step 1)."),
        ({"structure": False}, "Add at least one mission that isn't optional (step 3)."),
        ({"policy": False}, "Review and save your plan rules (step 4)."),
    ],
)
def test_accept_refuses_with_the_reasons(
    client: TestClient, setup: dict[str, bool], reason: str
) -> None:
    rid = ready_roadmap(client, **setup)
    r = client.post(f"/api/roadmaps/{rid}/accept")
    assert r.status_code == 409
    assert r.json()["reasons"] == [reason]
    assert client.get(f"/api/roadmaps/{rid}").json()["state"] == "draft"


async def test_accept_fixes_the_plan_and_activates_the_roadmap(
    client: TestClient, engine: AsyncEngine
) -> None:
    rid = ready_roadmap(client)
    r = client.post(f"/api/roadmaps/{rid}/accept")
    assert r.status_code == 200, r.text
    assert_conforms(r, "post", "/roadmaps/{id}/accept")
    plan = r.json()
    assert (plan["start_date"], plan["finish_date"], plan["total_minutes"]) == (
        "2027-01-04",
        "2027-01-09",
        180,
    )
    assert plan["first_session"] == {
        "date": "2027-01-04",
        "start_local": "20:00",
        "intention": "After dinner, at 8:00 pm, I will study at my desk",
    }
    assert client.get(f"/api/roadmaps/{rid}").json()["state"] == "active"
    pol = client.get(f"/api/roadmaps/{rid}/policy").json()
    assert pol["effective_from"] == "2027-01-04"  # the draft policy now starts with the plan
    async with engine.connect() as conn:
        items = (
            await conn.execute(
                text(
                    "SELECT pi.date, pi.seq, m.title, pi.minutes, pi.day_type FROM plan_item pi "
                    "JOIN plan p ON p.id = pi.plan_id JOIN mission m ON m.id = pi.mission_id "
                    "WHERE p.roadmap_id = :id ORDER BY pi.date, pi.seq"
                ),
                {"id": rid},
            )
        ).all()
        assert [(str(d), t, mins) for d, _, t, mins, _ in items] == [
            ("2027-01-04", "Python", 30),
            ("2027-01-05", "Python", 30),
            ("2027-01-06", "APIs", 30),
            ("2027-01-07", "Prompts", 30),
            ("2027-01-08", "Prompts", 15),
            ("2027-01-08", "Embeddings", 15),
            ("2027-01-09", "Embeddings", 30),
        ]
        status, accepted = (
            await conn.execute(
                text(
                    "SELECT p.status, r.accepted_plan_id = p.id FROM plan p "
                    "JOIN roadmap r ON r.id = p.roadmap_id "
                    "WHERE p.roadmap_id = :id"
                ),
                {"id": rid},
            )
        ).one()
        assert (status, accepted) == ("accepted", True)
        attrs = (
            await conn.execute(
                text(
                    "SELECT e.attrs FROM event e JOIN roadmap r ON r.learner_id = e.learner_id "
                    "WHERE r.id = :id AND e.type = 'plan.accepted'"
                ),
                {"id": rid},
            )
        ).scalar_one()
        assert attrs == {"finish_date": "2027-01-09", "total_min": 180}


def test_an_accepted_plan_is_not_accepted_twice(client: TestClient) -> None:
    rid = ready_roadmap(client)
    assert client.post(f"/api/roadmaps/{rid}/accept").status_code == 200
    assert client.post(f"/api/roadmaps/{rid}/accept").status_code == 409


def test_accepting_a_second_roadmap_makes_the_first_inactive(client: TestClient) -> None:  # RM-9
    first = ready_roadmap(client)
    client.post(f"/api/roadmaps/{first}/accept")
    second = ready_roadmap(client, slots=False)  # reuses the same week and slots (IN-4)
    assert client.post(f"/api/roadmaps/{second}/accept").status_code == 200
    states = {r["id"]: r["state"] for r in client.get("/api/roadmaps").json()}
    assert (states[first], states[second]) == ("inactive", "active")


def test_someone_elses_roadmap_is_not_found(client: TestClient) -> None:
    rid = ready_roadmap(client)
    other = auth_headers(str(uuid.uuid4()))
    assert client.post(f"/api/roadmaps/{rid}/estimate", headers=other).status_code == 404
    assert client.post(f"/api/roadmaps/{rid}/accept", headers=other).status_code == 404
