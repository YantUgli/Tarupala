"""Loads the reference implementation fixtures/tools/rules_ref.py from SPEC_DIR (never copied)."""

import importlib.util
from functools import lru_cache
from types import ModuleType

from app.spec import spec_path


@lru_cache
def rules_ref() -> ModuleType:
    path = spec_path("fixtures/tools/rules_ref.py")
    spec = importlib.util.spec_from_file_location("rules_ref", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
