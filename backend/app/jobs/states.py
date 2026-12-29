"""The AI job state machine (data-model.md, "AI job"). A unit test keeps this table
identical to the diagram."""

from typing import Final

TRANSITIONS: Final[dict[str, frozenset[str]]] = {
    "estimating": frozenset({"blocked_cap", "awaiting_confirm", "queued"}),
    "awaiting_confirm": frozenset({"queued", "cancelled"}),
    "queued": frozenset({"running"}),
    "running": frozenset({"running", "succeeded", "failed", "blocked_cap"}),
    "failed": frozenset({"queued"}),
    "succeeded": frozenset(),
    "cancelled": frozenset(),
    "blocked_cap": frozenset(),
}
TERMINAL: Final = frozenset(s for s, targets in TRANSITIONS.items() if not targets)


class InvalidTransition(Exception):
    def __init__(self, current: str, target: str) -> None:
        super().__init__(f"job cannot go from {current} to {target}")
        self.current = current
        self.target = target


def check_transition(current: str, target: str) -> None:
    if target not in TRANSITIONS[current]:
        raise InvalidTransition(current, target)
