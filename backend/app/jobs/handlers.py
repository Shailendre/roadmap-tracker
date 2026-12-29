"""Job handlers: map a job kind to the AI step that serves it. Each feature (US3,
US6, US7, …) adds its own handler here. The LLM result maps onto the job like this:

- Ok          → succeeded, with the validated output as the result
- Unavailable → failed "ai_unavailable", with the manual fallback in the result
- Invalid     → failed "invalid_output", with the manual fallback in the result
"""

from typing import Any

from pydantic import BaseModel

from app.ai.port import InstructorLLM, Invalid, LLMResult, Ok, Unavailable
from app.jobs.queue import ClaimedJob
from app.jobs.worker import Handler, JobContext, JobFailed


def _outcome(result: LLMResult[Any], fallback: str) -> dict[str, Any]:
    match result:
        case Ok(value=BaseModel() as value):
            return value.model_dump(mode="json")
        case Ok(value=dict() as value):
            return value
        case Unavailable(fallback=fb):
            raise JobFailed("ai_unavailable", result={"fallback": fb})
        case Invalid():
            raise JobFailed("invalid_output", result={"fallback": fallback})
    raise AssertionError("unreachable")


def build_handlers(llm: InstructorLLM) -> dict[str, Handler]:
    async def instructor_names(job: ClaimedJob, ctx: JobContext) -> dict[str, Any]:
        p = job.payload
        return _outcome(await llm.instructor_names(goal=p["goal"], kind=p["kind"]), "type_name")

    return {"instructor_names": instructor_names}
