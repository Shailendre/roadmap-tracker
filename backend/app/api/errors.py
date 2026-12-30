"""T011: RFC 9457 problem+json errors and request IDs.

Unhandled errors return a generic 500. Their details are never sent to the client,
and only the exception type is logged (see app.logging).
"""

import re
import time
import uuid
from collections.abc import Awaitable, Callable
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.logging import get_logger

log = get_logger("app.http")
PROBLEM = "application/problem+json"
_SAFE_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


def _problem(
    request: Request, status: int, detail: str | None = None, **extra: Any
) -> JSONResponse:
    body: dict[str, Any] = {
        "type": "about:blank",
        "title": HTTPStatus(status).phrase,
        "status": status,
        "request_id": getattr(request.state, "request_id", None),
        **extra,
    }
    if detail:
        body["detail"] = detail
    return JSONResponse(jsonable_encoder(body), status_code=status, media_type=PROBLEM)


class Problem(Exception):
    """An expected error with extra members, e.g. `errors=[…]` or `fallback="manual"`."""

    def __init__(self, status: int, detail: str | None = None, **extra: Any) -> None:
        super().__init__(detail or str(status))
        self.status, self.detail, self.extra = status, detail, extra


def install_error_handling(app: FastAPI) -> None:
    @app.middleware("http")
    async def request_context(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        incoming = request.headers.get("x-request-id", "")
        request_id = incoming if _SAFE_ID.match(incoming) else uuid.uuid4().hex
        request.state.request_id = request_id
        started = time.perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
        except Exception:
            log.exception("http.unhandled", extra={"request_id": request_id})
            response = _problem(request, 500)
        finally:
            route = request.scope.get("route")
            log.info(
                "http.request",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    # the template, never the raw path (secrets can live in paths)
                    "route": getattr(route, "path", "<unmatched>"),
                    "status": status,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 1),
                },
            )
        response.headers["x-request-id"] = request_id
        return response

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        detail = (
            exc.detail
            if isinstance(exc.detail, str) and exc.detail != HTTPStatus(exc.status_code).phrase
            else None
        )
        response = _problem(request, exc.status_code, detail)
        response.headers.update(exc.headers or {})  # e.g. WWW-Authenticate on 401
        return response

    @app.exception_handler(Problem)
    async def problem(request: Request, exc: Problem) -> JSONResponse:
        return _problem(request, exc.status, exc.detail, **exc.extra)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [{"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
        return _problem(request, 422, "Request validation failed", errors=errors)
