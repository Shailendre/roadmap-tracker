"""T071: InstructorService: name suggestions, name and tone, teaching notes (FR-009; IN-1 to IN-5).

Suggestions are asked for once per roadmap (≈ $0.001, claude-haiku-5-5) and kept, so a
second tap costs nothing. Without AI, or when the answer isn't exactly three names, or
when the roadmap's AI budget is spent, the learner types a name (constitution V).

Teaching notes start from what the learner wrote: goal, background, why and identity
(MO-1), only the ones that exist. They are re-read from the roadmap each time the
instructor is set, so they never duplicate. Notes are free text: never logged.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.budget import BudgetService
from app.ai.claude_adapter import load_prompt
from app.ai.port import InstructorLLM, Invalid, Ok
from app.db.models import AiJob, Instructor, Learner, Roadmap, TeachingNote

NAMES_OUTPUT_TOKENS = 300
SEEDED = (
    ("goal", "goal"),
    ("background", "background"),
    ("why", "why"),
    ("identity", "identity_statement"),
)


class TypeAName(Exception):
    """No AI names this time: the learner types one."""


class InstructorLocked(Exception):
    """An archived roadmap's instructor no longer changes."""


@dataclass(frozen=True)
class Suggestion:
    name: str
    reason: str


class InstructorService:
    def __init__(self, session: AsyncSession) -> None:
        self.s = session

    async def get(self, rm: Roadmap) -> Instructor | None:
        return await self.s.scalar(select(Instructor).where(Instructor.roadmap_id == rm.id))

    async def suggest(
        self,
        learner: Learner,
        rm: Roadmap,
        *,
        llm: InstructorLLM,
        budget: BudgetService,
        model: str,
        now: datetime,
    ) -> list[Suggestion]:
        current = await self.get(rm)
        if current is not None and current.suggestions:
            return [Suggestion(**s) for s in current.suggestions]
        if not llm.available:
            raise TypeAName
        decision = await budget.preflight(
            rm.id,
            model=model,
            system=load_prompt("instructor_names"),
            user=f"Goal: {rm.goal}\nKind: {rm.kind}",
            expected_output_tokens=NAMES_OUTPUT_TOKENS,
        )
        if decision.status == "blocked_cap":
            raise TypeAName
        job = AiJob(
            learner_id=learner.id,
            roadmap_id=rm.id,
            kind="instructor_names",
            status="running",
            model=model,
            schema_version="instructor_names.v1",
            est_cost_usd=decision.projected_usd,
            started_at=now,
        )
        self.s.add(job)
        await self.s.commit()  # the spend ledger (own session) refers to this job

        result = await llm.instructor_names(goal=rm.goal, kind=rm.kind)
        usage = result.usage if isinstance(result, Ok | Invalid) else None
        if usage is not None:
            await budget.record_spend(rm.id, job.id, usage)
        job.finished_at = now
        if not isinstance(result, Ok):
            job.status = "failed"
            job.error = "unavailable" if usage is None else "invalid"
            await self.s.commit()
            raise TypeAName
        names = [Suggestion(n.name.strip(), n.reason.strip()) for n in result.value.suggestions]
        job.status = "succeeded"
        job.result = {"count": len(names)}  # the names themselves live on the instructor
        if current is None:
            current = Instructor(roadmap_id=rm.id)
            self.s.add(current)
        current.suggestions = [s.__dict__ for s in names]
        await self.s.commit()
        return names

    async def set(self, rm: Roadmap, *, name: str, tone: str | None) -> Instructor:
        if rm.state == "archived":
            raise InstructorLocked
        current = await self.get(rm)
        if current is None:
            current = Instructor(roadmap_id=rm.id)
            self.s.add(current)
        current.name = name
        if tone is not None:
            current.tone = tone
        await self.s.flush()
        await self._seed_notes(rm, current.id)
        await self.s.refresh(current)
        return current

    async def _seed_notes(self, rm: Roadmap, instructor_id: uuid.UUID) -> None:
        kinds = [k for k, _ in SEEDED]
        await self.s.execute(
            delete(TeachingNote).where(
                TeachingNote.instructor_id == instructor_id,
                TeachingNote.source == "learner",
                TeachingNote.kind.in_(kinds),
            )
        )
        for kind, field in SEEDED:
            value = (getattr(rm, field) or "").strip()
            if value:
                self.s.add(
                    TeachingNote(
                        instructor_id=instructor_id, kind=kind, text=value, source="learner"
                    )
                )
                await self.s.flush()  # keeps created_at order = seeding order

    async def notes(self, rm: Roadmap) -> list[TeachingNote]:
        current = await self.get(rm)
        if current is None:
            return []
        order = {k: i for i, (k, _) in enumerate(SEEDED)}
        rows = list(
            await self.s.scalars(
                select(TeachingNote).where(TeachingNote.instructor_id == current.id)
            )
        )
        return sorted(rows, key=lambda n: (order.get(n.kind, len(order)), n.created_at))
