"""T012: personal content never reaches the logs (constitution IV, PQ-5)."""

import io
import json
from collections.abc import Iterator

import pytest

from app.logging import configure_logging, get_logger

SECRET = "MY-ROADMAP-TEXT-and-why-I-want-this"


@pytest.fixture
def captured() -> Iterator[io.StringIO]:
    buf = io.StringIO()
    configure_logging(stream=buf)
    yield buf
    configure_logging()  # back to stderr


def lines(buf: io.StringIO) -> list[dict[str, object]]:
    return [json.loads(x) for x in buf.getvalue().splitlines() if x.strip()]


def test_disallowed_extra_fields_are_dropped(captured: io.StringIO) -> None:
    get_logger("t").info(
        "roadmap.created", extra={"roadmap_id": "r1", "raw_input": SECRET, "why": SECRET}
    )
    (rec,) = lines(captured)
    assert rec["event"] == "roadmap.created"
    assert rec["roadmap_id"] == "r1"
    assert SECRET not in captured.getvalue()


def test_message_arguments_are_never_interpolated(captured: io.StringIO) -> None:
    get_logger("t").info("note saved: %s", SECRET)
    assert SECRET not in captured.getvalue()
    assert lines(captured)[0]["event"] == "note saved: %s"


def test_exception_messages_are_dropped_but_type_is_kept(captured: io.StringIO) -> None:
    try:
        raise ValueError(f"bad input {SECRET}")
    except ValueError:
        get_logger("t").exception("job.failed", extra={"job_id": "j1"})
    out = captured.getvalue()
    assert SECRET not in out
    rec = lines(captured)[0]
    assert rec["exc_type"] == "ValueError"
    assert rec["job_id"] == "j1"


@pytest.mark.parametrize(
    "field", ["chat_id", "external_chat_id", "text", "note", "identity_statement", "email"]
)
def test_sensitive_field_names_are_never_allowed(captured: io.StringIO, field: str) -> None:
    get_logger("t").info("x", extra={field: SECRET})
    assert SECRET not in captured.getvalue()
