"""T011: problem+json errors, request IDs, and request logs without raw paths."""

import io
import json

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.api.errors import install_error_handling
from app.logging import configure_logging


def build() -> FastAPI:
    app = FastAPI()
    install_error_handling(app)

    class Body(BaseModel):
        goal: str

    @app.post("/api/things")
    async def things(body: Body) -> dict[str, str]:
        return {"goal": body.goal}

    @app.get("/telegram/webhook/{secret}")
    async def hook(secret: str) -> dict[str, str]:
        return {"ok": "yes"}

    @app.get("/api/boom")
    async def boom() -> None:
        raise RuntimeError("internal detail with SECRET-VALUE")

    return app


def test_not_found_is_problem_json_with_request_id() -> None:
    r = TestClient(build()).get("/api/nope")
    assert r.status_code == 404
    assert r.headers["content-type"].startswith("application/problem+json")
    body = r.json()
    assert body["status"] == 404 and body["title"]
    assert body["request_id"] == r.headers["x-request-id"]


def test_incoming_request_id_is_echoed() -> None:
    r = TestClient(build()).get("/api/nope", headers={"x-request-id": "abc-123"})
    assert r.headers["x-request-id"] == "abc-123"


def test_validation_errors_list_fields() -> None:
    r = TestClient(build()).post("/api/things", json={})
    assert r.status_code == 422
    assert r.headers["content-type"].startswith("application/problem+json")
    assert any(e["loc"][-1] == "goal" for e in r.json()["errors"])


def test_unhandled_errors_hide_internals() -> None:
    r = TestClient(build(), raise_server_exceptions=False).get("/api/boom")
    assert r.status_code == 500
    assert "SECRET-VALUE" not in r.text


def test_request_log_uses_route_template_not_raw_path() -> None:
    buf = io.StringIO()
    configure_logging(stream=buf)
    try:
        TestClient(build()).get("/telegram/webhook/TOPSECRET")
    finally:
        configure_logging()
    out = buf.getvalue()
    assert "TOPSECRET" not in out
    rec = next(json.loads(x) for x in out.splitlines() if '"http.request"' in x)
    assert rec["route"] == "/telegram/webhook/{secret}"
    assert rec["status"] == 200


def test_unsafe_incoming_request_id_is_replaced() -> None:
    r = TestClient(build()).get("/api/nope", headers={"x-request-id": "x" * 200})
    assert r.headers["x-request-id"] != "x" * 200
    assert len(r.headers["x-request-id"]) == 32
