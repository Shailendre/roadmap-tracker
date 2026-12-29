"""T015: Pydantic models for LLM structured outputs.

These mirror `specs/000-roadmap-to-plan/contracts/llm/*.schema.json` exactly; T016 enforces
it. Every field is required (nullable ones included), as structured outputs need.
Lengths and ranges the API does not enforce are checked again in `domain/validation.py`.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# --- breakdown.v1 (RA-0) ---------------------------------------------------------------
class BreakdownMission(_Strict):
    title: str
    full_version: str
    ten_min_version: str
    finish_criteria: str
    est_minutes: int
    optional: bool
    source_refs: list[str]


class BreakdownStation(_Strict):
    title: str
    project_title: str
    project_description: str
    missions: list[BreakdownMission]


class RoadmapBreakdown(_Strict):
    stations: list[BreakdownStation]
    unsized_items: list[str]
    warnings: list[str]


# --- instructor_names.v1 (IN-1) --------------------------------------------------------
class NameSuggestion(_Strict):
    name: str
    reason: str


class InstructorNames(_Strict):
    suggestions: list[NameSuggestion]


# --- plan_change.v1 (RM-8) -------------------------------------------------------------
PlanOp = Literal[
    "add_mission",
    "edit_mission",
    "remove_mission",
    "move_mission",
    "add_station",
    "edit_station",
    "remove_station",
    "move_station",
    "set_optional",
]


class OpMission(_Strict):
    title: str
    full_version: str
    ten_min_version: str
    finish_criteria: str
    est_minutes: int
    optional: bool


class OpStation(_Strict):
    title: str
    project_title: str
    project_description: str


class PlanOperation(_Strict):
    op: PlanOp
    target_id: str | None
    after_id: str | None
    station_id: str | None
    mission: OpMission | None
    station: OpStation | None


class PlanChangeOperations(_Strict):
    summary: str
    needs_clarification: str | None
    operations: list[PlanOperation]


# --- link_analysis.v1 (RA-1, P3) -------------------------------------------------------
class LinkModule(_Strict):
    title: str
    minutes: int | None


class Price(_Strict):
    amount: float
    currency: str


class LinkAnalysis(_Strict):
    url: str
    readable: bool
    unreadable_reason: Literal["none", "broken", "login_required", "no_length_found", "other"]
    title: str | None
    kind: Literal[
        "course", "video", "playlist", "docs", "book", "paper", "repo", "project", "other"
    ]
    content_minutes: int | None
    modules: list[LinkModule]
    price: Price | None
