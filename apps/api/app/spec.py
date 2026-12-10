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
