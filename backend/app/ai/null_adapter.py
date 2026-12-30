"""T014: NullLLM, the no-AI adapter. Every step is Unavailable, so every flow
uses its manual path (FR-004, US3-3, constitution V)."""

from typing import Any

from app.ai.port import LLMResult, Repair, Unavailable


class NullLLM:
    available = False

    async def breakdown(
        self,
        *,
        raw_input: str,
        goal: str,
        kind: str,
        context: dict[str, Any],
        repair: Repair | None = None,
    ) -> LLMResult[Any]:
        return Unavailable(fallback="manual")

    async def instructor_names(self, *, goal: str, kind: str) -> LLMResult[Any]:
        return Unavailable(fallback="type_name")

    async def plan_change(self, *, request_text: str, structure: dict[str, Any]) -> LLMResult[Any]:
        return Unavailable(fallback="manual")
