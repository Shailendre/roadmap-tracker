"""T028: check real responses against contracts/openapi.yaml (OpenAPI 3.1 = JSON Schema 2020-12)."""

import re
from functools import cache
from pathlib import Path
from typing import Any

import httpx
import jsonschema
import yaml
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

SPEC_PATH = Path(__file__).resolve().parents[3] / "specs/000-roadmap-to-plan/contracts/openapi.yaml"
SPEC_URI = "urn:openapi"


@cache
def spec() -> dict[str, Any]:
    loaded: dict[str, Any] = yaml.safe_load(SPEC_PATH.read_text())
    return loaded


@cache
def _registry() -> Registry:  # type: ignore[type-arg]
    resource = Resource.from_contents(spec(), default_specification=DRAFT202012)
    return Registry().with_resource(SPEC_URI, resource)


def normalise(path: str) -> str:
    """`/jobs/{job_id}` and `/jobs/{id}` are the same route."""
    return re.sub(r"\{[^}]+\}", "{}", path)


def operation(method: str, path: str) -> dict[str, Any]:
    by_shape = {normalise(p): ops for p, ops in spec()["paths"].items()}
    ops = by_shape.get(normalise(path))
    if ops is None or method.lower() not in ops:
        raise AssertionError(f"{method.upper()} {path} is not in the contract")
    op: dict[str, Any] = ops[method.lower()]
    return op


def schema_for(method: str, path: str, status: int) -> dict[str, Any] | None:
    responses = operation(method, path)["responses"]
    response = responses.get(str(status))
    if response is None:
        raise AssertionError(f"{method.upper()} {path} has no {status} response in the contract")
    content = response.get("content", {}).get("application/json")
    return content["schema"] if content else None


def _absolute(node: Any) -> Any:
    """Point local `#/...` refs at the registered spec document."""
    if isinstance(node, dict):
        return {
            k: f"{SPEC_URI}{v}" if k == "$ref" and str(v).startswith("#/") else _absolute(v)
            for k, v in node.items()
        }
    if isinstance(node, list):
        return [_absolute(v) for v in node]
    return node


def validate(instance: Any, schema: dict[str, Any]) -> None:
    jsonschema.Draft202012Validator(_absolute(schema), registry=_registry()).validate(instance)


def assert_conforms(response: httpx.Response, method: str, path: str) -> None:
    """`path` is the contract path, relative to the `/api` server URL."""
    if response.status_code >= 400:
        assert response.headers["content-type"].startswith("application/problem+json")
        return
    schema = schema_for(method, path, response.status_code)
    if schema is not None:
        validate(response.json(), schema)
