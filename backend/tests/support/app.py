"""Build the real app for API tests: its own engine in its own event loop
(asyncpg connections are loop-bound), a static-key token verifier, NullLLM."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from fastapi.testclient import TestClient

from app.adapters.clock import SystemClock
from app.ai.null_adapter import NullLLM
from app.ai.port import InstructorLLM
from app.auth import TokenVerifier
from app.container import Container, build_budget
from app.db.session import make_engine, make_sessionmaker
from app.domain.time import Clock
from app.jobs.handlers import build_handlers
from app.jobs.queue import JobQueue
from app.jobs.worker import Worker
from app.main import create_app
from tests.support.tokens import ALLOWED, ISSUER, StaticKeys, TokenFactory

TOKENS = TokenFactory()


def make_container(
    db_url: str,
    clock: Clock | None = None,
    *,
    worker: bool = True,
    llm: InstructorLLM | None = None,
) -> Container:
    clock = clock or SystemClock()
    llm = llm or NullLLM()
    engine = make_engine(db_url, pool_size=2)
    sm = make_sessionmaker(engine)
    queue = JobQueue(sm, clock)
    return Container(
        engine=engine,
        sessionmaker=sm,
        verifier=TokenVerifier(
            keys=StaticKeys(TOKENS.public_key), issuer=ISSUER, allowed_email=ALLOWED
        ),
        llm=llm,
        queue=queue,
        worker=Worker(
            queue,
            build_handlers(llm, sessionmaker=sm, clock=clock),
            worker_id="test",
            poll_s=0.05,
        )
        if worker
        else None,
        clock=clock,
        budget=build_budget(sm, llm),
        model_reasoning="claude-sonnet-5-6",
    )


@contextmanager
def api_client(db_url: str, clock: Clock | None = None, **kw: Any) -> Iterator[TestClient]:
    app = create_app(container_factory=lambda: make_container(db_url, clock, **kw))
    with TestClient(app) as client:
        yield client


def auth_headers(sub: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {TOKENS.mint(sub=sub)}"}
