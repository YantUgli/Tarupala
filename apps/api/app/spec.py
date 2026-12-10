"""Access to spec files shipped with the image under SPEC_DIR (K39): fixtures, WhatsApp renderer, contract."""

import importlib.util
import json
from functools import lru_cache
from pathlib import Path
from types import ModuleType
from typing import Any

from app.config import get_settings


def spec_path(relative: str) -> Path:
    return get_settings().spec_dir / relative


def load_demo_fixture() -> dict[str, Any]:
    return json.loads(spec_path("fixtures/demo/cooperative.json").read_text(encoding="utf-8"))


@lru_cache
def load_templates() -> ModuleType:
    """Import `whatsapp/templates.py` (single source of message text, 05) without copying it."""
    path = spec_path("whatsapp/templates.py")
    spec = importlib.util.spec_from_file_location("wa_templates", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load WhatsApp templates from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@lru_cache
def load_contract() -> dict[str, Any]:
    import yaml

    return yaml.safe_load(spec_path("contracts/openapi.yaml").read_text(encoding="utf-8"))


@lru_cache
def operation_roles() -> dict[str, frozenset[str]]:
    """`operationId -> x-roles` from the contract (K33): the only source of who may call what."""
    roles: dict[str, frozenset[str]] = {}
    for item in load_contract()["paths"].values():
        for operation in item.values():
            if isinstance(operation, dict) and "operationId" in operation:
                roles[operation["operationId"]] = frozenset(operation.get("x-roles", ()))
    return roles


def load_fixture_resolver() -> ModuleType:
    """Reference resolver `fixtures/tools/fixtures_resolver.py` (used by tests to compare the loader)."""
    path = spec_path("fixtures/tools/fixtures_resolver.py")
    spec = importlib.util.spec_from_file_location("fixtures_resolver", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load fixture resolver from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
