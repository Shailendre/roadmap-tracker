"""Composition root: builds the adapters once per process from Settings.
Tests pass their own Container to `create_app(container_factory=...)`."""

from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.adapters.clock import SystemClock
from app.ai.budget import BudgetService, TokenCounter
from app.ai.factory import build_llm
from app.ai.port import InstructorLLM
from app.auth import JwksKeys, TokenVerifier
from app.config import Settings, get_settings
from app.db.budget_store import SqlBudgetStore
from app.db.session import make_engine, make_sessionmaker
from app.domain.time import Clock
from app.jobs.handlers import build_handlers
from app.jobs.queue import JobQueue
from app.jobs.worker import Worker


@dataclass
class Container:
    engine: AsyncEngine
    sessionmaker: async_sessionmaker[AsyncSession]
    verifier: TokenVerifier
    llm: InstructorLLM
    queue: JobQueue
    worker: Worker | None
    clock: Clock
    budget: BudgetService
    model_reasoning: str
    model_fast: str = "claude-haiku-5-5"


class CharEstimate:
    """For adapters with no token counter: BudgetService falls back to chars/3."""

    async def count_input_tokens(self, *, model: str, system: str, user: str) -> int:
        raise NotImplementedError


def build_budget(
    sm: async_sessionmaker[AsyncSession], llm: InstructorLLM, confirm_above_usd: float = 1
) -> BudgetService:
    counter: TokenCounter = llm if hasattr(llm, "count_input_tokens") else CharEstimate()  # type: ignore[assignment]
    return BudgetService(
        SqlBudgetStore(sm), counter, confirm_above_usd=Decimal(str(confirm_above_usd))
    )


def build_container(settings: Settings | None = None) -> Container:
    s = settings or get_settings()
    engine = make_engine(s.database_url)
    sm = make_sessionmaker(engine)
    clock = SystemClock()
    auth_base = f"{s.supabase_url.rstrip('/')}/auth/v1"
    llm = build_llm(s)
    queue = JobQueue(sm, clock)
    return Container(
        engine=engine,
        sessionmaker=sm,
        verifier=TokenVerifier(
            keys=JwksKeys(f"{auth_base}/.well-known/jwks.json"),
            issuer=auth_base,
            allowed_email=s.allowed_email,
        ),
        llm=llm,
        queue=queue,
        worker=Worker(queue, build_handlers(llm, sessionmaker=sm, clock=clock))
        if s.run_worker
        else None,
        clock=clock,
        budget=build_budget(sm, llm, s.ai_confirm_above_usd),
        model_reasoning=s.model_reasoning,
        model_fast=s.model_fast,
    )
