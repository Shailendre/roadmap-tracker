"""T028: the OpenAPI harness itself, and route coverage: no undocumented /api routes."""

import httpx
import jsonschema
import pytest
from fastapi.routing import APIRoute

from app.main import create_app
from tests.support.openapi import assert_conforms, operation, schema_for, spec


def test_every_operation_declares_responses() -> None:
    for path, ops in spec()["paths"].items():
        for method, op in ops.items():
            assert op.get("responses"), f"{method} {path}"


def test_every_api_route_is_in_the_contract() -> None:
    app = create_app()
    for route in app.routes:
        if isinstance(route, APIRoute) and route.path.startswith("/api/"):
            for method in route.methods - {"HEAD"}:
                operation(method, route.path.removeprefix("/api"))


def _response(status: int, body: object) -> httpx.Response:
    return httpx.Response(status, json=body)


GOOD_JOB = {
    "id": "6f1c2a8e-3c55-4c6e-9d9e-1f0f6f4e2b11",
    "kind": "breakdown",
    "status": "running",
    "est_cost_usd": 0.42,
    "progress": {"done": 1, "total": 3, "current": "Station 2"},
    "result": None,
    "error": None,
}


def test_a_conforming_response_passes() -> None:
    assert_conforms(_response(200, GOOD_JOB), "get", "/jobs/{id}")


@pytest.mark.parametrize(
    "bad",
    [
        {**GOOD_JOB, "status": "exploded"},  # not in the enum
        {**GOOD_JOB, "est_cost_usd": "0.42"},  # a string, not a number
        {**GOOD_JOB, "progress": {"done": "one"}},
    ],
)
def test_the_harness_catches_drift(bad: dict[str, object]) -> None:
    with pytest.raises(jsonschema.ValidationError):
        assert_conforms(_response(200, bad), "get", "/jobs/{id}")


def test_unknown_status_codes_are_contract_errors() -> None:
    with pytest.raises(AssertionError):
        schema_for("get", "/jobs/{id}", 201)
