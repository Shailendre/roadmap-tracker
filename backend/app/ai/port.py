"""T014: the InstructorLLM port (constitution V).

Every AI step returns one of three results, so callers must handle failure:
- Ok:          validated output, plus the usage to bill (research R10)
- Unavailable: no AI (NullLLM, outage, budget cap) → the UI switches to manual entry
- Invalid:     the model answered but the output failed validation
"""

from dataclasses import dataclass, field
from typing import Any, Literal, Protocol, runtime_checkable


@dataclass(frozen=True)
class Usage:
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0


@dataclass(frozen=True)
class Ok[T]:
    value: T
    usage: Usage | None


@dataclass(frozen=True)
class Unavailable:
    reason: str = "ai_unavailable"
    fallback: Literal["manual", "type_name"] = "manual"


@dataclass(frozen=True)
class Invalid:
    errors: list[str] = field(default_factory=list)
    usage: Usage | None = None


type LLMResult[T] = Ok[T] | Unavailable | Invalid


@dataclass(frozen=True)
class Repair:
    """The single repair attempt (design §6): the rejected output and the rule errors."""

    previous: dict[str, Any]
    errors: list[str]


@runtime_checkable
class InstructorLLM(Protocol):
    available: bool  # False means every step is Unavailable (NullLLM): skip straight to manual

    async def breakdown(
        self,
        *,
        raw_input: str,
        goal: str,
        kind: str,
        context: dict[str, Any],
        repair: Repair | None = None,
    ) -> LLMResult[Any]: ...

    async def instructor_names(self, *, goal: str, kind: str) -> LLMResult[Any]: ...

    async def plan_change(
        self, *, request_text: str, structure: dict[str, Any]
    ) -> LLMResult[Any]: ...
