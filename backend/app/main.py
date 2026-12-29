"""FastAPI application entry point.

`create_app()` builds the app; `app` is the instance uvicorn runs. Routers and the
worker start-up are added in later tasks (T010, T023, T025).
"""

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

# Paths the SPA fallback must never swallow: unknown API calls stay real 404s.
_BACKEND_PREFIXES = ("api/", "telegram/", "healthz", "readyz", "docs", "openapi.json")


def create_app(static_dir: Path | None = None) -> FastAPI:
    app = FastAPI(title="Learning Tracker API", version="0.1.0")

    @app.get("/healthz", include_in_schema=False)
    async def healthz() -> dict[str, str]:
        """Liveness probe. Readiness (DB, migrations, worker) arrives in T025."""
        return {"status": "ok"}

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
