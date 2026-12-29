"""T022: the job state machine in code is exactly the one in data-model.md."""

import re
from pathlib import Path

import pytest

from app.jobs.states import TERMINAL, TRANSITIONS, InvalidTransition, check_transition

DATA_MODEL = Path(__file__).resolve().parents[3] / "specs/000-roadmap-to-plan/data-model.md"


def diagram_edges() -> set[tuple[str, str]]:
    text = DATA_MODEL.read_text()
    block = text.split("### AI job", 1)[1].split("```mermaid", 1)[1].split("```", 1)[0]
    edges = set()
    for src, dst in re.findall(r"^\s*(\[\*\]|\w+)\s*-->\s*(\[\*\]|\w+)", block, re.M):
        if src != "[*]" and dst != "[*]":
            edges.add((src, dst))
    return edges


def test_code_transitions_match_the_diagram() -> None:
    assert {(a, b) for a, targets in TRANSITIONS.items() for b in targets} == diagram_edges()


def test_terminal_states_have_no_exits() -> None:
    assert TERMINAL == {"succeeded", "cancelled", "blocked_cap"}
    assert all(not TRANSITIONS.get(s) for s in TERMINAL)


def test_illegal_transition_raises() -> None:
    check_transition("queued", "running")
    with pytest.raises(InvalidTransition):
        check_transition("succeeded", "queued")
