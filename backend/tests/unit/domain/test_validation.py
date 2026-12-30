"""T043: structure validation (RM-5, RM-6, FR-004). The same rules apply to AI output
and to hand entry, so the manual path can never produce a plan the AI path could not."""

import dataclasses

import pytest

from app.domain.validation import (
    MAX_MISSIONS,
    MAX_TITLE,
    MissionDraft,
    StationDraft,
    validate,
)


def mission(**kw: object) -> MissionDraft:
    base = dict(
        title="Tokens and embeddings",
        full_version="Read the chapter and embed 20 sentences",
        ten_min_version="Embed 3 sentences and compare two of them",
        finish_criteria="A notebook printing 3 similarity scores",
        est_minutes=45,
    )
    return MissionDraft(**{**base, **kw})  # type: ignore[arg-type]


def station(*missions: MissionDraft, **kw: object) -> StationDraft:
    base = dict(
        title="Foundations",
        project_title="A semantic search demo",
        project_description="Search your own notes by meaning",
        missions=list(missions) or [mission()],
    )
    return StationDraft(**{**base, **kw})  # type: ignore[arg-type]


def test_a_complete_structure_is_valid() -> None:
    assert validate([station(mission(), mission(title="Chunking", optional=True))]) == []


def test_at_least_one_station() -> None:
    assert validate([]) == ["add at least one station"]


LABELS = {
    "ten_min_version": "10-minute version",
    "finish_criteria": "finish",
    "full_version": "full version",
    "title": "title",
}


@pytest.mark.parametrize("field", LABELS)
@pytest.mark.parametrize("blank", ["", "   \n"])
def test_mission_text_fields_are_required(field: str, blank: str) -> None:
    errors = validate([station(mission(**{field: blank}))])
    assert errors == [f"station 1, mission 1: {LABELS[field]} is required"]


@pytest.mark.parametrize(("minutes", "ok"), [(4, False), (5, True), (600, True), (601, False)])
def test_minutes_between_5_and_600(minutes: int, ok: bool) -> None:
    errors = validate([station(mission(est_minutes=minutes))])
    assert (errors == []) is ok
    if not ok:
        assert errors == ["station 1, mission 1: minutes must be between 5 and 600"]


def test_every_station_has_a_mission_and_a_project() -> None:
    empty = dataclasses.replace(station(), missions=[])
    errors = validate([station(), empty, station(project_title=" ")])
    assert errors == [
        "station 2: add at least one mission",
        "station 3: project title is required",
    ]


def test_titles_up_to_200_characters() -> None:
    long = "x" * (MAX_TITLE + 1)
    assert validate([station(mission(title="x" * MAX_TITLE), title="y" * MAX_TITLE)]) == []
    errors = validate([station(mission(title=long), title=long, project_title=long)])
    assert errors == [
        "station 1: title is longer than 200 characters",
        "station 1: project title is longer than 200 characters",
        "station 1, mission 1: title is longer than 200 characters",
    ]


def test_station_title_is_required() -> None:
    assert validate([station(title="")]) == ["station 1: title is required"]


def test_at_least_one_mission_is_not_optional() -> None:
    errors = validate([station(mission(optional=True))])
    assert errors == ["at least one mission must not be optional"]


def test_size_is_bounded() -> None:
    many = [mission(title=f"m{i}") for i in range(MAX_MISSIONS + 1)]
    assert f"no more than {MAX_MISSIONS} missions" in validate([station(*many)])


def test_errors_name_the_place_for_the_learner_and_the_repair_prompt() -> None:
    errors = validate([station(), station(mission(), mission(ten_min_version=""))])
    assert errors == ["station 2, mission 2: 10-minute version is required"]
