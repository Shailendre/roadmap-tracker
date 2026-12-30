"""T017: ClaudeAdapter, the InstructorLLM port on the Claude API (research R2, R3).

- structured outputs via `messages.parse(output_format=PydanticModel)`
- output is parsed only when stop_reason == "end_turn"; anything else is Invalid (still billed)
- usage is captured for the cost ledger (R10)
- transient errors (429, 5xx, timeouts, connection) are retried with backoff, up to 3
  attempts in total, and then reported as Unavailable; client errors are Invalid, not retried
- only allow-listed learner fields are sent (constitution IV); pasted text is wrapped as data
"""

import asyncio
import json
from collections.abc import Awaitable, Callable
from functools import cache
from importlib import resources
from typing import Any

import anthropic
from pydantic import BaseModel

from app.ai.port import Invalid, LLMResult, Ok, Repair, Unavailable, Usage
from app.ai.schemas import InstructorNames, PlanChangeOperations, RoadmapBreakdown

MAX_ATTEMPTS = 3
_BREAKDOWN_CONTEXT_FIELDS = ("skills", "background", "interests")  # never why, identity, email
_TRANSIENT = (
    anthropic.RateLimitError,
    anthropic.InternalServerError,
    anthropic.APITimeoutError,
    anthropic.APIConnectionError,
)


def breakdown_message(*, raw_input: str, goal: str, kind: str, context: dict[str, Any]) -> str:
    """The user turn for a breakdown; also what BudgetService.preflight counts."""
    extras = "\n".join(f"{k}: {context[k]}" for k in _BREAKDOWN_CONTEXT_FIELDS if context.get(k))
    return f"Goal: {goal}\nKind: {kind}\n{extras}\n\n<roadmap>\n{raw_input}\n</roadmap>"


def repair_message(errors: list[str]) -> str:
    rules = "\n".join(f"- {e}" for e in errors)
    return (
        "Your breakdown broke these rules:\n"
        f"{rules}\n\n"
        "Return the whole breakdown again with these fixed. Keep everything else the same."
    )


@cache
def load_prompt(name: str) -> str:
    return (resources.files("app.ai") / "prompts" / f"{name}.md").read_text(encoding="utf-8")


def _usage(model: str, raw: Any) -> Usage:
    return Usage(
        model=model,
        input_tokens=raw.input_tokens or 0,
        output_tokens=raw.output_tokens or 0,
        cache_read_tokens=raw.cache_read_input_tokens or 0,
        cache_write_tokens=raw.cache_creation_input_tokens or 0,
    )


class ClaudeAdapter:
    available = True

    def __init__(
        self,
        client: anthropic.AsyncAnthropic,
        model_reasoning: str,
        model_fast: str,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self._client = client
        self._reasoning = model_reasoning
        self._fast = model_fast
        self._sleep = sleep

    async def _structured[M: BaseModel](
        self,
        *,
        model: str,
        prompt: str,
        user: str,
        schema: type[M],
        max_tokens: int,
        history: list[dict[str, str]] | None = None,
    ) -> LLMResult[M]:
        messages = [{"role": "user", "content": user}, *(history or [])]
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                response = await self._client.messages.parse(
                    model=model,
                    max_tokens=max_tokens,
                    system=load_prompt(prompt),
                    messages=messages,  # type: ignore[arg-type]
                    output_format=schema,
                )
            except _TRANSIENT:
                if attempt == MAX_ATTEMPTS:
                    return Unavailable(reason="ai_error", fallback="manual")
                await self._sleep(0.5 * 2 ** (attempt - 1))
                continue
            except anthropic.APIStatusError as exc:
                return Invalid(errors=[f"api_error:{exc.status_code}"])
            usage = _usage(model, response.usage)
            if response.stop_reason != "end_turn" or response.parsed_output is None:
                return Invalid(errors=[f"stop_reason:{response.stop_reason}"], usage=usage)
            return Ok(value=response.parsed_output, usage=usage)
        raise AssertionError("unreachable")  # pragma: no cover

    async def count_input_tokens(self, *, model: str, system: str, user: str) -> int:
        """TokenCounter for BudgetService.preflight (R10). Errors propagate: the
        budget falls back to a conservative character estimate."""
        response = await self._client.messages.count_tokens(
            model=model, system=system, messages=[{"role": "user", "content": user}]
        )
        return response.input_tokens

    async def breakdown(
        self,
        *,
        raw_input: str,
        goal: str,
        kind: str,
        context: dict[str, Any],
        repair: Repair | None = None,
    ) -> LLMResult[RoadmapBreakdown]:
        user = breakdown_message(raw_input=raw_input, goal=goal, kind=kind, context=context)
        history = (
            [
                {"role": "assistant", "content": json.dumps(repair.previous)},
                {"role": "user", "content": repair_message(repair.errors)},
            ]
            if repair
            else None
        )
        return await self._structured(
            model=self._reasoning,
            prompt="breakdown",
            user=user,
            schema=RoadmapBreakdown,
            max_tokens=16_000,
            history=history,
        )

    async def instructor_names(self, *, goal: str, kind: str) -> LLMResult[InstructorNames]:
        result = await self._structured(
            model=self._fast,
            prompt="instructor_names",
            user=f"Goal: {goal}\nKind: {kind}",
            schema=InstructorNames,
            max_tokens=300,
        )
        if isinstance(result, Ok) and len(result.value.suggestions) != 3:
            return Invalid(errors=["expected exactly 3 suggestions"], usage=result.usage)
        return result

    async def plan_change(
        self, *, request_text: str, structure: dict[str, Any]
    ) -> LLMResult[PlanChangeOperations]:
        user = (
            f"<structure>\n{json.dumps(structure)}\n</structure>\n\n"
            f"<request>\n{request_text}\n</request>"
        )
        return await self._structured(
            model=self._reasoning,
            prompt="plan_change",
            user=user,
            schema=PlanChangeOperations,
            max_tokens=4_000,
        )
