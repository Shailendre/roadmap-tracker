"""Job handlers: map a job kind to the AI step that serves it. Each feature (US3,
US6, US7, …) adds its own handler here. The LLM result maps onto the job like this:

- Ok          → succeeded, with the validated output as the result
- Unavailable → failed "ai_unavailable", with the manual fallback in the result
- Invalid     → failed "invalid_output", with the manual fallback in the result

Every billed response is recorded against the roadmap's AI cap (D7), including ones
that fail validation: the call has already cost money.
"""

from decimal import Decimal
from typing import Any

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.adapters.clock import SystemClock
from app.ai.budget import BudgetService
from app.ai.port import InstructorLLM, Invalid, LLMResult, Ok, Repair, Unavailable
from app.db.budget_store import SqlBudgetStore
from app.db.models import Roadmap
from app.domain.time import Clock
from app.domain.validation import validate
from app.events import EventEmitter
from app.jobs.queue import ClaimedJob
from app.jobs.worker import Handler, JobContext, JobFailed
from app.services.structure import NotDraft, StructureService, drafts_from_dicts

BREAKDOWN_STEPS = 3  # reading → (repairing) → saving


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


class _NoCounter:
    """record_spend never counts tokens; preflight uses the adapter's counter."""

    async def count_input_tokens(self, *, model: str, system: str, user: str) -> int:
        raise NotImplementedError


def build_handlers(
    llm: InstructorLLM,
    *,
    sessionmaker: async_sessionmaker[AsyncSession] | None = None,
    clock: Clock | None = None,
) -> dict[str, Handler]:
    async def instructor_names(job: ClaimedJob, ctx: JobContext) -> dict[str, Any]:
        p = job.payload
        return _outcome(await llm.instructor_names(goal=p["goal"], kind=p["kind"]), "type_name")

    handlers: dict[str, Handler] = {"instructor_names": instructor_names}
    if sessionmaker is None:
        return handlers
    sm = sessionmaker
    clk = clock or SystemClock()
    budget = BudgetService(SqlBudgetStore(sm), _NoCounter(), confirm_above_usd=Decimal(1))

    async def breakdown(job: ClaimedJob, ctx: JobContext) -> dict[str, Any]:
        """T051 (RA-0, design §4.4, §6): run, bill, check the rules, repair once, save."""
        assert job.roadmap_id is not None
        async with sm() as s:
            rm = await s.get(Roadmap, job.roadmap_id)
            if rm is None or rm.learner_id != job.learner_id:
                raise JobFailed("roadmap_missing")
            if rm.state != "draft":
                raise JobFailed("roadmap_not_draft")
            # Only these fields reach the model: never the why, identity or email (IV).
            args: dict[str, Any] = {
                "raw_input": rm.raw_input,
                "goal": rm.goal,
                "kind": rm.kind,
                "context": {
                    "skills": rm.skills,
                    "background": rm.background,
                    "interests": rm.interests,
                },
            }
        cost = Decimal(0)

        async def call(repair: Repair | None) -> tuple[dict[str, Any], list[str]]:
            nonlocal cost
            result = await llm.breakdown(**args, repair=repair)
            usage = result.usage if isinstance(result, Ok | Invalid) else None
            if usage is not None:
                cost += (await budget.record_spend(job.roadmap_id, job.id, usage)).cost_usd  # type: ignore[arg-type]
            output = _outcome(result, "manual")
            return output, validate(drafts_from_dicts(output["stations"]))

        await ctx.progress(0, BREAKDOWN_STEPS, "reading")
        output, errors = await call(None)
        if errors:
            await ctx.progress(1, BREAKDOWN_STEPS, "repairing")
            output, errors = await call(Repair(previous=output, errors=errors))
            if errors:
                raise JobFailed("invalid_output", result={"fallback": "manual"})
        await ctx.progress(2, BREAKDOWN_STEPS, "saving")

        drafts = drafts_from_dicts(output["stations"])
        async with sm() as s:
            rm = await s.get(Roadmap, job.roadmap_id)
            assert rm is not None
            try:
                saved = await StructureService(s).replace(rm, drafts, expected_version=None)
            except NotDraft as exc:  # accepted while the job ran
                raise JobFailed("roadmap_not_draft") from exc
            missions = sum(len(v.missions) for v in saved.stations)
            await EventEmitter(s, clk).emit(
                job.learner_id, "breakdown.succeeded", missions=missions, cost=float(cost)
            )
            await s.commit()
        # Model notes may quote the learner's text: returned to the learner, never logged.
        return {
            "stations": len(saved.stations),
            "missions": missions,
            "structure_version": saved.version,
            "unsized_items": output["unsized_items"],
            "warnings": output["warnings"],
        }

    handlers["breakdown"] = breakdown
    return handlers
