"""T016: the Pydantic LLM models must match contracts/llm/*.schema.json (research R3).

Compared recursively: property names, required keys, enums and nullability.
Descriptions and documentation-only keywords are ignored.
"""

import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel

from app.ai import schemas

CONTRACTS = Path(__file__).resolve().parents[3] / "specs/000-roadmap-to-plan/contracts/llm"

PAIRS: list[tuple[str, type[BaseModel]]] = [
    ("breakdown.schema.json", schemas.RoadmapBreakdown),
    ("instructor_names.schema.json", schemas.InstructorNames),
    ("plan_change.schema.json", schemas.PlanChangeOperations),
    ("link_analysis.schema.json", schemas.LinkAnalysis),
]


def _resolve(node: dict[str, Any], defs: dict[str, Any]) -> dict[str, Any]:
    if "$ref" in node:
        return _resolve(defs[node["$ref"].split("/")[-1]], defs)
    return node


def shape(node: dict[str, Any], defs: dict[str, Any]) -> Any:
    """Reduce a schema to what matters for the contract."""
    node = _resolve(node, defs)
    variants = node.get("anyOf") or node.get("oneOf")
    if variants:
        kinds = [shape(v, defs) for v in variants]
        nullable = {"type": "null"} in [_resolve(v, defs) for v in variants]
        non_null = [
            k for k, v in zip(kinds, variants, strict=True) if _resolve(v, defs) != {"type": "null"}
        ]
        return {"nullable": nullable, "of": non_null[0] if len(non_null) == 1 else non_null}
    t = node.get("type")
    if isinstance(t, list):  # JSON schema style ["string", "null"]
        inner = {**node, "type": next(x for x in t if x != "null")}
        return {"nullable": "null" in t, "of": shape(inner, defs)}
    if "enum" in node:
        return {"nullable": False, "of": {"enum": sorted(map(str, node["enum"]))}}
    if t == "object":
        props = node.get("properties", {})
        return {
            "nullable": False,
            "of": {
                "object": {k: shape(v, defs) for k, v in props.items()},
                "required": sorted(node.get("required", [])),
            },
        }
    if t == "array":
        return {"nullable": False, "of": {"array": shape(node["items"], defs)}}
    if t == "number":
        t = "number"
    return {"nullable": False, "of": t}


@pytest.mark.parametrize(("contract_file", "model"), PAIRS, ids=[p[0] for p in PAIRS])
def test_pydantic_model_matches_contract(contract_file: str, model: type[BaseModel]) -> None:
    contract = json.loads((CONTRACTS / contract_file).read_text())
    generated = model.model_json_schema()
    assert shape(generated, generated.get("$defs", {})) == shape(
        contract, contract.get("$defs", {})
    )


def test_every_contract_has_a_model() -> None:
    assert {p[0] for p in PAIRS} == {f.name for f in CONTRACTS.glob("*.schema.json")}
