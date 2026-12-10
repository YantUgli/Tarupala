"""Layer rules of 01 §2a: routers never import repositories; rules are pure (no DB, no system clock)."""

import ast
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "app"


def _imports(path: Path) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
            names.update(f"{node.module}.{a.name}" for a in node.names)
    return names


def test_routers_do_not_import_repositories():
    for path in (APP / "routers").rglob("*.py"):
        bad = {n for n in _imports(path) if n.startswith("app.repositories")}
        assert not bad, f"{path.name} imports {bad}"


def test_rules_are_pure():
    forbidden = ("app.repositories", "app.models", "app.db", "sqlalchemy", "app.timeutil")
    for path in (APP / "rules").rglob("*.py"):
        bad = {n for n in _imports(path) if n.startswith(forbidden)}
        assert not bad, f"{path.name} imports {bad}"
        source = path.read_text(encoding="utf-8")
        for call in ("datetime.now(", "datetime.utcnow(", "date.today(", "time.time("):
            assert call not in source, f"{path.name} reads the system clock ({call})"
