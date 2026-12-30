"""T048: structure validation (RM-5, RM-6, FR-004).

One rule set for AI output and hand entry alike. Errors are plain sentences that name
the place ("station 2, mission 1: …"), because they are shown to the learner and also
sent back to the model in the single repair attempt (design §6)."""

from dataclasses import dataclass, field

MAX_TITLE = 200
MAX_TEXT = 2000
MAX_STATIONS = 50
MAX_MISSIONS = 300  # the estimator's tested size (SC-006)
MIN_MINUTES, MAX_MINUTES = 5, 600

_MISSION_TEXT = (
    ("title", "title"),
    ("full_version", "full version"),
    ("ten_min_version", "10-minute version"),
    ("finish_criteria", "finish"),
)


@dataclass(frozen=True)
class MissionDraft:
    title: str
    full_version: str
    ten_min_version: str
    finish_criteria: str
    est_minutes: int
    optional: bool = False
    id: str | None = None


@dataclass(frozen=True)
class StationDraft:
    title: str
    project_title: str
    project_description: str = ""
    missions: list[MissionDraft] = field(default_factory=list)
    id: str | None = None


def _text(errors: list[str], where: str, label: str, value: str, limit: int) -> None:
    if not value.strip():
        errors.append(f"{where}: {label} is required")
    elif len(value) > limit:
        errors.append(f"{where}: {label} is longer than {limit} characters")


def validate(stations: list[StationDraft]) -> list[str]:
    if not stations:
        return ["add at least one station"]
    errors: list[str] = []
    if len(stations) > MAX_STATIONS:
        errors.append(f"no more than {MAX_STATIONS} stations")
    for s_no, st in enumerate(stations, 1):
        where = f"station {s_no}"
        _text(errors, where, "title", st.title, MAX_TITLE)
        _text(errors, where, "project title", st.project_title, MAX_TITLE)
        if len(st.project_description) > MAX_TEXT:
            errors.append(f"{where}: project description is longer than {MAX_TEXT} characters")
        if not st.missions:
            errors.append(f"{where}: add at least one mission")
        for m_no, mi in enumerate(st.missions, 1):
            at = f"{where}, mission {m_no}"
            for attr, label in _MISSION_TEXT:
                _text(
                    errors, at, label, getattr(mi, attr), MAX_TITLE if attr == "title" else MAX_TEXT
                )
            if not MIN_MINUTES <= mi.est_minutes <= MAX_MINUTES:
                errors.append(f"{at}: minutes must be between {MIN_MINUTES} and {MAX_MINUTES}")
    missions = [mi for st in stations for mi in st.missions]
    if len(missions) > MAX_MISSIONS:
        errors.append(f"no more than {MAX_MISSIONS} missions")
    if missions and all(mi.optional for mi in missions):
        errors.append("at least one mission must not be optional")
    return errors
