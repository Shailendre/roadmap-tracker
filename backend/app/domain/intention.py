"""MO-2: "After ⟨cue⟩, at ⟨time⟩, I will study at ⟨place⟩". Cue and place are optional."""

from datetime import time

_CUE_STARTS = ("after ", "when ", "once ", "as soon as ", "before ", "while ")
_PLACE_STARTS = ("at ", "in ", "on ", "from ", "by ", "near ")


def clock_12h(t: time) -> str:
    hour = t.hour % 12 or 12
    return f"{hour}:{t.minute:02d} {'am' if t.hour < 12 else 'pm'}"


def intention(cue: str | None, at: time, place: str | None) -> str:
    cue = (cue or "").strip()
    place = (place or "").strip()
    when = f"at {clock_12h(at)}"
    if cue:
        if not cue.lower().startswith(_CUE_STARTS):
            cue = f"after {cue}"
        head = f"{cue[0].upper()}{cue[1:]}, {when}"
    else:
        head = when[0].upper() + when[1:]
    if place and not place.lower().startswith(_PLACE_STARTS):
        place = f"at {place}"
    return f"{head}, I will study{' ' + place if place else ''}"
