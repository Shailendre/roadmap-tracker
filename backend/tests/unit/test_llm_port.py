"""T014: the InstructorLLM port and the NullLLM adapter (constitution V)."""

import pytest

from app.ai.null_adapter import NullLLM
from app.ai.port import InstructorLLM, Invalid, Ok, Unavailable


def test_null_llm_satisfies_the_port() -> None:
    llm: InstructorLLM = NullLLM()
    assert isinstance(llm, InstructorLLM)


@pytest.mark.parametrize(
    ("call", "fallback"),
    [
        (
            lambda llm: llm.breakdown(raw_input="x", goal="g", kind="technical", context={}),
            "manual",
        ),
        (lambda llm: llm.instructor_names(goal="g", kind="technical"), "type_name"),
        (lambda llm: llm.plan_change(request_text="x", structure={}), "manual"),
    ],
)
async def test_every_ai_step_is_unavailable_with_its_manual_path(call, fallback) -> None:  # type: ignore[no-untyped-def]
    result = await call(NullLLM())
    assert isinstance(result, Unavailable)
    assert result.fallback == fallback  # design 4.8: names fall back to typing a name


def test_result_types_carry_value_usage_or_errors() -> None:
    ok = Ok(value={"a": 1}, usage=None)
    assert ok.value == {"a": 1}
    bad = Invalid(errors=["ten_min_version is empty"], usage=None)
    assert bad.errors == ["ten_min_version is empty"]
