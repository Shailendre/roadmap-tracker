"""FastAPI application entry point.

`create_app()` builds the app; `app` is the instance uvicorn runs. At start-up the
lifespan builds the adapters (`Container`) and starts the in-process job worker
(R4); at shutdown it stops the worker and closes the DB pool.
"""

import asyncio
import os
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import (
    availability,
    estimate,
    health,
    instructor,
    jobs,
    me,
    policy,
    roadmaps,
    slots,
    structure,
)
from app.api.errors import install_error_handling
from app.container import Container, build_container
from app.logging import configure_logging

# Paths the SPA fallback must never swallow: unknown API calls stay real 404s.
_BACKEND_PREFIXES = ("api/", "telegram/", "healthz", "readyz", "docs", "openapi.json")


def create_app(
    static_dir: Path | None = None,
    container_factory: Callable[[], Container] = build_container,
) -> FastAPI:
    configure_logging()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        container = container_factory()
        app.state.container = container
        app.state.verifier = container.verifier  # used by app.auth
        app.state.sessionmaker = container.sessionmaker
        stop = asyncio.Event()
        task = (
            asyncio.create_task(container.worker.run_forever(stop))
            if container.worker is not None
            else None
        )
        try:
            yield
        finally:
            stop.set()
            if task is not None:
                await task
            await container.engine.dispose()

    app = FastAPI(title="Learning Tracker API", version="0.1.0", lifespan=lifespan)
    install_error_handling(app)
    app.include_router(health.router)
    app.include_router(jobs.router)
    app.include_router(me.router)
    app.include_router(availability.router)
    app.include_router(slots.router)
    app.include_router(roadmaps.router)
    app.include_router(structure.router)
    app.include_router(policy.router)
    app.include_router(estimate.router)
    app.include_router(instructor.router)

    if static_dir is not None:
        _mount_spa(app, static_dir)
    return app


def _mount_spa(app: FastAPI, static_dir: Path) -> None:
    """Serve the built React app from the same service (plan R6, R7)."""
    root = static_dir.resolve()
    index = root / "index.html"
    app.mount("/assets", StaticFiles(directory=static_dir / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str) -> FileResponse:  # sync: FastAPI runs it in a thread (file I/O)
        if path.startswith(_BACKEND_PREFIXES):
            raise HTTPException(status_code=404)
        candidate = (root / path).resolve()
        if path and candidate.is_relative_to(root) and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(index)  # client-side route → let React Router handle it


_static = os.environ.get("STATIC_DIR")
app = create_app(static_dir=Path(_static) if _static else None)
