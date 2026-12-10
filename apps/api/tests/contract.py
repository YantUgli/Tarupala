"""Contract test helper: check any API response against contracts/openapi.yaml (reused by every endpoint test).

Usage:
    response = client.get("/api/v1/health")
    assert_matches_contract(response)                       # operation found from method + path
    assert_matches_contract(response, operation_id="getHealth")  # optional extra check
"""

import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import httpx
import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

from app.config import get_settings
from app.main import API_PREFIX

CONTRACT_URI = "urn:tarupala:openapi"
HTTP_METHODS = ("get", "put", "post", "delete", "patch", "head", "options")


class ContractError(AssertionError):
    pass


@dataclass(frozen=True)
class Operation:
    method: str
    path: str  # contract path template, e.g. /cooperatives/{cooperative_id}/overview
    operation_id: str
    spec: dict[str, Any]
    pointer: str  # JSON pointer of the operation inside the document


@lru_cache
def contract() -> dict[str, Any]:
    path = get_settings().spec_dir / "contracts/openapi.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


@lru_cache
def _registry() -> Registry:
    resource = Resource.from_contents(contract(), default_specification=DRAFT202012)
    return Registry().with_resource(CONTRACT_URI, resource)


def _escape(token: str) -> str:
    return token.replace("~", "~0").replace("/", "~1")


def _template_regex(template: str) -> re.Pattern[str]:
    parts = re.split(r"(\{[^}]+\})", template)
    body = "".join("[^/]+" if p.startswith("{") else re.escape(p) for p in parts)
    return re.compile(f"^{body}$")


@lru_cache
def operations() -> tuple[Operation, ...]:
    ops = []
    for path, item in contract()["paths"].items():
        for method in HTTP_METHODS:
            if method in item:
                ops.append(
                    Operation(
                        method=method,
                        path=path,
                        operation_id=item[method]["operationId"],
                        spec=item[method],
                        pointer=f"/paths/{_escape(path)}/{method}",
                    )
                )
    # Literal paths before templated ones so /alerts/summary beats /alerts/{alert_id}.
    return tuple(sorted(ops, key=lambda o: o.path.count("{")))


def find_operation(method: str, url_path: str) -> Operation:
    if not url_path.startswith(API_PREFIX):
        raise ContractError(f"{url_path} is outside {API_PREFIX}")
    rel = url_path[len(API_PREFIX) :] or "/"
    for op in operations():
        if op.method == method.lower() and _template_regex(op.path).match(rel):
            return op
    raise ContractError(f"{method.upper()} {rel} is not in the contract")


def _resolve(node: dict[str, Any], pointer: str) -> tuple[dict[str, Any], str]:
    """Follow a local $ref (e.g. components/responses/ValidationError) and return the target and its pointer."""
    while "$ref" in node:
        ref = node["$ref"]
        if not ref.startswith("#/"):
            raise ContractError(f"unsupported $ref {ref}")
        pointer = ref[1:]
        node = contract()
        for token in pointer.strip("/").split("/"):
            node = node[token.replace("~1", "/").replace("~0", "~")]
    return node, pointer


def schema_errors(instance: Any, schema_pointer: str) -> list[str]:
    validator = Draft202012Validator(
        {"$ref": f"{CONTRACT_URI}#{schema_pointer}"},
        registry=_registry(),
        format_checker=Draft202012Validator.FORMAT_CHECKER,
    )
    return [
        f"{'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}"
        for e in sorted(validator.iter_errors(instance), key=str)
    ]


def assert_matches_contract(response: httpx.Response, operation_id: str | None = None) -> Operation:
    """Status, content type and body of `response` must match the contract for its request."""
    op = find_operation(response.request.method, response.request.url.path)
    if operation_id is not None and op.operation_id != operation_id:
        raise ContractError(f"expected operation {operation_id}, request matched {op.operation_id}")

    status = str(response.status_code)
    responses = op.spec.get("responses", {})
    key = status if status in responses else ("default" if "default" in responses else None)
    if key is None:
        raise ContractError(f"{op.operation_id}: status {status} not declared (declared: {sorted(responses)})")
    resp_spec, resp_pointer = _resolve(responses[key], f"{op.pointer}/responses/{key}")

    content = resp_spec.get("content")
    if not content:
        if response.content:
            raise ContractError(f"{op.operation_id} {status}: contract declares no body")
        return op
    media_type = response.headers.get("content-type", "").split(";")[0].strip()
    if media_type not in content:
        raise ContractError(f"{op.operation_id} {status}: content type {media_type!r} not in {sorted(content)}")
    if "schema" not in content[media_type]:
        return op
    errors = schema_errors(response.json(), f"{resp_pointer}/content/{_escape(media_type)}/schema")
    if errors:
        raise ContractError(f"{op.operation_id} {status} does not match contract:\n  " + "\n  ".join(errors))
    return op
