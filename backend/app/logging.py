"""T011/T012: structured JSON logs with an allow-list of fields (constitution IV).

Guarantees:
- message arguments are never interpolated: the message is a constant event name;
- only allow-listed `extra` fields are written, and everything else is dropped;
- exception messages are dropped (they can quote input); the exception type is kept.
"""

import json
import logging
import sys
from datetime import UTC, datetime
from typing import IO, Any

ALLOWED_FIELDS = frozenset(
    {
        "request_id",
        "method",
        "route",
        "status",
        "duration_ms",
        "learner_id",
        "roadmap_id",
        "job_id",
        "job_kind",
        "session_id",
        "model",
        "input_tokens",
        "output_tokens",
        "cost_usd",
        "attempt",
        "count",
        "reason",
    }
)


class JsonAllowListFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        out: dict[str, Any] = {
            "ts": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname.lower(),
            "logger": record.name,
            "event": str(record.msg),  # never record.getMessage(): no interpolation
        }
        for key in ALLOWED_FIELDS:
            if key in record.__dict__:
                out[key] = record.__dict__[key]
        if record.exc_info and record.exc_info[0] is not None:
            out["exc_type"] = record.exc_info[0].__name__
        return json.dumps(out, default=str)


def configure_logging(stream: IO[str] | None = None, level: int = logging.INFO) -> None:
    handler = logging.StreamHandler(stream or sys.stderr)
    handler.setFormatter(JsonAllowListFormatter())
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level)
    # uvicorn's access log prints raw paths (which can carry the webhook secret): off.
    logging.getLogger("uvicorn.access").disabled = True
    for name in ("uvicorn", "uvicorn.error"):
        logging.getLogger(name).handlers[:] = []
        logging.getLogger(name).propagate = True


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
