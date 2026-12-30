"""T017: recorded-fixture mode (LLM_ADAPTER=fixture) for deterministic tests and E2E.

A stand-in for `AsyncAnthropic` that replays `<fixtures_dir>/<prompt>.json` through the
real ClaudeAdapter, so validation, the stop_reason guard and usage capture are all
exercised. A file may hold `{"replies": [...]}` to replay several calls in order (for
the repair path); the last reply repeats. A step without a recording raises a
connection error, so the adapter returns Unavailable, just as it would in an outage.
"""

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import anthropic
import httpx2  # the HTTP client the anthropic SDK is built on

# The requested output schema identifies the step and so its recording file.
_STEP_BY_SCHEMA = {
    "RoadmapBreakdown": "breakdown",
    "InstructorNames": "instructor_names",
    "PlanChangeOperations": "plan_change",
    "LinkAnalysis": "link_analysis",
}


class _FixtureMessages:
    def __init__(self, root: Path) -> None:
        self._root = root
        self._calls: dict[str, int] = {}

    async def parse(self, *, output_format: Any, **_: Any) -> Any:
        step = _STEP_BY_SCHEMA[output_format.__name__]
        path = self._root / f"{step}.json"
        if not path.is_file():
            raise anthropic.APIConnectionError(
                request=httpx2.Request("POST", "https://fixture.invalid/v1/messages")
            )
        data = json.loads(path.read_text())
        if "replies" in data:
            n = self._calls.get(step, 0)
            self._calls[step] = n + 1
            data = data["replies"][min(n, len(data["replies"]) - 1)]
        usage = data.get("usage", {})
        return SimpleNamespace(
            stop_reason=data.get("stop_reason", "end_turn"),
            parsed_output=output_format.model_validate(data["output"]),
            usage=SimpleNamespace(
                input_tokens=usage.get("input_tokens", 0),
                output_tokens=usage.get("output_tokens", 0),
                cache_read_input_tokens=usage.get("cache_read_input_tokens"),
                cache_creation_input_tokens=usage.get("cache_creation_input_tokens"),
            ),
        )


class FixtureClient:
    def __init__(self, root: str | Path) -> None:
        self.messages = _FixtureMessages(Path(root))
