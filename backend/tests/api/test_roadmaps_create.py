"""T039: bring my roadmap, my goal and my why (US2-1 to US2-4; RM-1, RM-2, GN-1, MO-1)."""

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncEngine

from app.adapters.clock import FrozenClock
from tests.support.app import api_client, auth_headers
from tests.support.openapi import assert_conforms

# Wednesday 2027-01-06 in UTC (the learner's zone defaults to UTC).
CLOCK = FrozenClock(datetime(2027, 1, 6, 4, 0, tzinfo=UTC))

# A shortened AIENG1000x-style paste: text and links mixed, kept exactly as given.
PASTE = (
    "AI Engineering roadmap\n"
    "1. Python for AI  https://example.org/python-ai\n"
    "2. Prompt engineering (docs) https://docs.example.org/prompts\n"
    "   - notes: do the exercises!\n"
    "3. RAG — https://example.org/rag?x=1&y=2\n"
)
MINIMAL = {"goal": "Ship an AI feature at work", "raw_input": PASTE, "kind": "technical"}


@pytest.fixture
def client(migrated_db: str, engine: AsyncEngine) -> Iterator[TestClient]:
    with api_client(migrated_db, CLOCK, worker=False) as c:
        c.headers.update(auth_headers(str(uuid.uuid4())))
        yield c


def create(client: TestClient, **fields: object) -> dict[str, object]:
    r = client.post("/api/roadmaps", json={**MINIMAL, **fields})
    assert r.status_code == 201, r.text
    assert_conforms(r, "post", "/roadmaps")
    body: dict[str, object] = r.json()
    return body


# US2-1: the goal and the roadmap are required; the details are optional.
@pytest.mark.parametrize("missing", ["goal", "raw_input", "kind"])
def test_goal_roadmap_and_kind_are_required(client: TestClient, missing: str) -> None:
    body = {k: v for k, v in MINIMAL.items() if k != missing}
    r = client.post("/api/roadmaps", json=body)
    assert r.status_code == 422
    assert r.headers["content-type"].startswith("application/problem+json")


@pytest.mark.parametrize("field", ["goal", "raw_input"])
def test_blank_goal_or_roadmap_is_refused(client: TestClient, field: str) -> None:
    assert client.post("/api/roadmaps", json={**MINIMAL, field: "  \n "}).status_code == 422


def test_minimal_roadmap_is_a_draft_with_the_default_ai_cap(client: TestClient) -> None:
    rm = create(client)
    assert rm["state"] == "draft"
    assert (rm["ai_cap_usd"], rm["ai_spent_usd"]) == (10.0, 0.0)  # D7
    for optional in ("skills", "background", "interests", "budget_amount", "target_date"):
        assert rm[optional] is None
    assert rm["why"] is None and rm["identity_statement"] is None


def test_optional_details_are_kept(client: TestClient) -> None:
    rm = create(
        client,
        title="AI engineering",
        skills="Python, SQL",
        background="Backend developer, 6 years",
        interests="agents, evals",
        budget_amount=120,
        budget_currency="USD",
        target_date="2027-06-30",
    )
    got = client.get(f"/api/roadmaps/{rm['id']}")
    assert got.status_code == 200
    assert_conforms(got, "get", "/roadmaps/{id}")
    body = got.json()
    assert body["title"] == "AI engineering"
    assert (body["skills"], body["background"], body["interests"]) == (
        "Python, SQL",
        "Backend developer, 6 years",
        "agents, evals",
    )
    assert (body["budget_amount"], body["budget_currency"]) == (120.0, "USD")
    assert body["target_date"] == "2027-06-30"


@pytest.mark.parametrize(
    "bad",
    [
        {"budget_amount": 50},  # an amount needs its currency
        {"budget_amount": -1, "budget_currency": "USD"},
        {"budget_amount": 10, "budget_currency": "dollars"},
        {"target_date": "2027-01-05"},  # yesterday, in the learner's zone
        {"goal": "g" * 501},
    ],
)
def test_invalid_details_are_refused(client: TestClient, bad: dict[str, object]) -> None:
    assert client.post("/api/roadmaps", json={**MINIMAL, **bad}).status_code == 422


# US2-2: text, links or both, accepted as they are, up to 50k characters.
def test_text_with_links_is_stored_exactly(client: TestClient) -> None:
    rm = create(client)
    assert client.get(f"/api/roadmaps/{rm['id']}").json()["raw_input"] == PASTE


def test_links_only_paste_is_accepted(client: TestClient) -> None:
    links = "https://example.org/a\nhttps://example.org/b"
    assert create(client, raw_input=links)["raw_input"] == links


def test_up_to_50k_characters_is_accepted_and_more_is_refused(client: TestClient) -> None:
    big = ("https://example.org/course " * 2000)[:50_000]
    assert len(create(client, raw_input=big)["raw_input"]) == 50_000  # type: ignore[arg-type]
    assert client.post("/api/roadmaps", json={**MINIMAL, "raw_input": big + "x"}).status_code == 422


def test_text_that_cannot_be_stored_is_refused_not_a_server_error(client: TestClient) -> None:
    assert client.post("/api/roadmaps", json={**MINIMAL, "raw_input": "a\x00b"}).status_code == 422


# US2-3: the kind only sets defaults; quiz floor on for technical, off for other.
@pytest.mark.parametrize(("kind", "floor"), [("technical", True), ("other", False)])
def test_kind_sets_the_quiz_floor_default(client: TestClient, kind: str, floor: bool) -> None:
    rm = create(client, kind=kind)
    assert rm["kind"] == kind
    defaults = rm["policy_defaults"]
    assert isinstance(defaults, dict)
    assert defaults["quiz_floor"] is floor
    assert (defaults["working_target_min"], defaults["free_target_min"]) == (30, 60)
    assert (defaults["skip_allowance"], defaults["skip_period"]) == (2, "month")
    assert defaults["streak_rule"] == "a_allowance_holds"


def test_changing_the_kind_changes_only_the_default(client: TestClient) -> None:
    rm = create(client, kind="technical")
    r = client.patch(f"/api/roadmaps/{rm['id']}", json={"kind": "other"})
    assert r.status_code == 200, r.text
    assert_conforms(r, "patch", "/roadmaps/{id}")
    assert r.json()["policy_defaults"]["quiz_floor"] is False
    assert r.json()["raw_input"] == PASTE


# US2-4: why and identity are optional, editable later, and stored exactly as given.
def test_why_and_identity_are_stored_exactly(client: TestClient) -> None:
    why = "  So I can lead the AI work on my team.\nAnd stop feeling behind. "
    rm = create(client, why=why, identity_statement="an AI engineer who ships")
    body = client.get(f"/api/roadmaps/{rm['id']}").json()
    assert body["why"] == why
    assert body["identity_statement"] == "an AI engineer who ships"


def test_blank_why_means_not_given(client: TestClient) -> None:
    rm = create(client, why="   ", identity_statement="")
    assert rm["why"] is None and rm["identity_statement"] is None


def test_why_and_identity_can_be_added_changed_and_cleared_later(client: TestClient) -> None:
    rm = create(client)
    url = f"/api/roadmaps/{rm['id']}"
    assert client.patch(url, json={"why": "For my family"}).json()["why"] == "For my family"
    r = client.patch(url, json={"identity_statement": "someone who finishes"})
    assert (r.json()["why"], r.json()["identity_statement"]) == (
        "For my family",
        "someone who finishes",
    )
    cleared = client.patch(url, json={"why": None}).json()
    assert cleared["why"] is None and cleared["identity_statement"] == "someone who finishes"


def test_patch_cannot_blank_the_goal(client: TestClient) -> None:
    rm = create(client)
    url = f"/api/roadmaps/{rm['id']}"
    assert client.patch(url, json={"goal": None}).status_code == 422
    assert client.patch(url, json={"goal": " "}).status_code == 422
    assert client.patch(url, json={"state": "active"}).status_code == 422  # not editable here


# Listing and ownership.
def test_list_shows_my_roadmaps_newest_first(client: TestClient) -> None:
    first = create(client, goal="First")
    second = create(client, goal="Second")
    r = client.get("/api/roadmaps")
    assert r.status_code == 200
    assert_conforms(r, "get", "/roadmaps")
    assert [x["id"] for x in r.json()] == [second["id"], first["id"]]


def test_someone_elses_roadmap_is_not_found(client: TestClient) -> None:
    rm = create(client)
    other = auth_headers(str(uuid.uuid4()))
    assert client.get(f"/api/roadmaps/{rm['id']}", headers=other).status_code == 404
    assert (
        client.patch(f"/api/roadmaps/{rm['id']}", headers=other, json={"why": "x"}).status_code
        == 404
    )
    assert client.get("/api/roadmaps", headers=other).json() == []
