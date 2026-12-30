"""US1-5 / MO-2: the implementation-intention sentence."""

from datetime import time

import pytest

from app.domain.intention import intention


@pytest.mark.parametrize(
    ("cue", "at", "place", "sentence"),
    [
        (
            "After dinner",
            time(20, 30),
            "at my desk",
            "After dinner, at 8:30 pm, I will study at my desk",
        ),
        ("dinner", time(20, 0), "my desk", "After dinner, at 8:00 pm, I will study at my desk"),
        (
            "When I get home",
            time(19, 45),
            "in the library",
            "When I get home, at 7:45 pm, I will study in the library",
        ),
        (None, time(9, 0), "at the café", "At 9:00 am, I will study at the café"),
        ("After my run", time(12, 0), None, "After my run, at 12:00 pm, I will study"),
        ("  ", time(0, 30), " ", "At 12:30 am, I will study"),
    ],
)
def test_sentence(cue: str | None, at: time, place: str | None, sentence: str) -> None:
    assert intention(cue, at, place) == sentence
