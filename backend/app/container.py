"""Composition root: builds the adapters once per process from Settings.
Tests pass their own Container to `create_app(container_factory=...)`."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.adapters.clock import SystemClock
from app.ai.factory import build_llm
from app.ai.port import InstructorLLM
from app.auth import JwksKeys, TokenVerifier
from app.config import Settings, get_settings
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
        worker=Worker(queue, build_handlers(llm)) if s.run_worker else None,
        clock=clock,
    )
