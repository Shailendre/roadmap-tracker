"""T044 + T045: the breakdown job with recorded fixtures (RA-0, IN-9, design §4.4, §6).

Runs the real ClaudeAdapter over the fixture client, the real worker, the SQL budget
store and the real database."""

import uuid
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.adapters.clock import SystemClock
from app.ai.claude_adapter import ClaudeAdapter
from app.ai.fixture_client import FixtureClient
from app.ai.port import Unavailable
from app.db.models import AiJob, AiSpend, Learner, Roadmap, Station
from app.jobs.handlers import build_handlers
from app.jobs.queue import JobQueue
from app.jobs.worker import Worker

pytestmark = pytest.mark.db
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "llm"


async def _no_sleep(_: float) -> None:
    return None


def fixture_llm(name: str) -> ClaudeAdapter:
    return ClaudeAdapter(
        FixtureClient(FIXTURES / name),  # type: ignore[arg-type]
        "claude-sonnet-5-6",
        "claude-haiku-5-5",
        sleep=_no_sleep,
    )


async def _roadmap(sm: async_sessionmaker[AsyncSession], **kw: Any) -> Roadmap:
    async with sm() as s:
        learner = Learner(auth_user_id=uuid.uuid4())
        s.add(learner)
        await s.flush()
        rm = Roadmap(
            learner_id=learner.id,
            goal="Ship an AI feature",
            raw_input="1. Python for AI\n2. RAG from scratch https://example.org/rag",
            kind="technical",
            **kw,
        )
        s.add(rm)
        await s.commit()
        return rm


async def run_breakdown(sm: async_sessionmaker[AsyncSession], llm: Any, rm: Roadmap) -> AiJob:
    queue = JobQueue(sm, SystemClock())
    job_id = await queue.enqueue(rm.learner_id, "breakdown", {}, roadmap_id=rm.id)
    worker = Worker(queue, build_handlers(llm, sessionmaker=sm), worker_id="t")
    assert await worker.run_once()
    return await queue.get(job_id)


async def _structure(sm: async_sessionmaker[AsyncSession], rm: Roadmap) -> list[Station]:
    async with sm() as s:
        stations = (
            await s.scalars(
                select(Station).where(Station.roadmap_id == rm.id).order_by(Station.position)
            )
        ).all()
        for st in stations:
            await s.refresh(st, ["missions"])
        return list(stations)


async def _spend(sm: async_sessionmaker[AsyncSession], rm: Roadmap) -> tuple[int, Decimal]:
    async with sm() as s:
        rows = await s.scalar(
            select(func.count()).select_from(AiSpend).where(AiSpend.roadmap_id == rm.id)
        )
        spent = await s.scalar(select(Roadmap.ai_spent_usd).where(Roadmap.id == rm.id))
        return rows or 0, spent or Decimal(0)


# T044 (US3-1, US3-2): stations with projects, 10-minute versions, all estimated.
async def test_breakdown_job_saves_a_valid_estimated_structure(
    sessionmaker: async_sessionmaker[AsyncSession],
) -> None:
    rm = await _roadmap(sessionmaker)
    job = await run_breakdown(sessionmaker, fixture_llm("aieng"), rm)
    assert (job.status, job.error) == ("succeeded", None)
    assert job.progress["total"] == job.progress["done"] + 1  # progress was reported
    assert job.result is not None
    assert (job.result["stations"], job.result["missions"]) == (3, 10)
    assert job.result["unsized_items"] == ["Capstone (self-paced)"]
    assert len(job.result["warnings"]) == 1

    stations = await _structure(sessionmaker, rm)
    assert [s.position for s in stations] == [0, 1, 2]
    assert all(s.project_title.strip() for s in stations)
    missions = [m for s in stations for m in s.missions]
    assert len(missions) == 10
    assert all(m.ten_min_version.strip() and m.finish_criteria.strip() for m in missions)
    assert {m.duration_basis for m in missions} == {"estimated"}
    assert {m.state for m in missions} == {"planned"}
    assert [m.position for m in stations[1].missions] == [0, 1, 2, 3]
    assert stations[1].missions[3].optional is True

    rows, spent = await _spend(sessionmaker, rm)
    assert rows == 1 and spent > 0  # billed once, on the roadmap's total (D7)


async def test_a_new_breakdown_replaces_the_draft_structure(
    sessionmaker: async_sessionmaker[AsyncSession],
) -> None:
    rm = await _roadmap(sessionmaker)
    await run_breakdown(sessionmaker, fixture_llm("aieng"), rm)
    again = await run_breakdown(sessionmaker, fixture_llm("aieng"), rm)
    assert again.status == "succeeded"
    stations = await _structure(sessionmaker, rm)
    assert len(stations) == 3 and sum(len(s.missions) for s in stations) == 10
    async with sessionmaker() as s:
        assert await s.scalar(select(Roadmap.structure_version).where(Roadmap.id == rm.id)) == 2


# T045 (design §6): one repair call, then valid; a second failure fails the job.
async def test_invalid_output_is_repaired_once(
    sessionmaker: async_sessionmaker[AsyncSession],
) -> None:
    rm = await _roadmap(sessionmaker)
    job = await run_breakdown(sessionmaker, fixture_llm("repair"), rm)
    assert job.status == "succeeded"
    missions = [m for s in await _structure(sessionmaker, rm) for m in s.missions]
    assert all(m.ten_min_version.strip() for m in missions)
    rows, _ = await _spend(sessionmaker, rm)
    assert rows == 2  # both calls were billed


async def test_a_second_invalid_output_fails_with_the_manual_path(
    sessionmaker: async_sessionmaker[AsyncSession],
) -> None:
    rm = await _roadmap(sessionmaker)
    job = await run_breakdown(sessionmaker, fixture_llm("repair_fails"), rm)
    assert (job.status, job.error) == ("failed", "invalid_output")
    assert job.result == {"fallback": "manual"}
    assert await _structure(sessionmaker, rm) == []
    rows, _ = await _spend(sessionmaker, rm)
    assert rows == 2


async def test_no_recording_means_ai_unavailable_and_the_manual_path(
    sessionmaker: async_sessionmaker[AsyncSession], tmp_path: Path
) -> None:
    rm = await _roadmap(sessionmaker)
    llm = ClaudeAdapter(
        FixtureClient(tmp_path), "claude-sonnet-5-6", "claude-haiku-5-5", sleep=_no_sleep
    )  # type: ignore[arg-type]
    job = await run_breakdown(sessionmaker, llm, rm)
    assert (job.status, job.error, job.result) == (
        "failed",
        "ai_unavailable",
        {"fallback": "manual"},
    )
    assert (await _spend(sessionmaker, rm))[0] == 0  # nothing billed


class SpyLLM:
    """Records what the breakdown step is given."""

    available = True

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    async def breakdown(self, **kw: Any) -> Any:
        self.calls.append(kw)
        return Unavailable()

    async def instructor_names(self, **kw: Any) -> Any:  # pragma: no cover
        return Unavailable()

    async def plan_change(self, **kw: Any) -> Any:  # pragma: no cover
        return Unavailable()


async def test_only_allow_listed_fields_reach_the_ai(
    sessionmaker: async_sessionmaker[AsyncSession],
) -> None:
    """Constitution IV / design §7: never the why, the identity or anything personal."""
    rm = await _roadmap(
        sessionmaker,
        skills="Python",
        background="Backend dev",
        why="private reason",
        identity_statement="private identity",
    )
    spy = SpyLLM()
    await run_breakdown(sessionmaker, spy, rm)
    (call,) = spy.calls
    assert call["goal"] == "Ship an AI feature" and call["kind"] == "technical"
    assert call["context"] == {"skills": "Python", "background": "Backend dev", "interests": None}
    assert "private" not in repr(call)
