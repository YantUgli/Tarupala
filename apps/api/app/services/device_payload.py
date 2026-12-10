"""Device payload validation against contracts/device-payload.schema.json (02 §9, K41), read from SPEC_DIR.

The locked JSON Schema itself is the validator, so "422 skema" means exactly what 02 §9 says (no hand-written
copy that could drift). Only the `date-time` format is asserted, with RFC 3339 rules (offset required).
"""

import json
import re
from datetime import datetime
from functools import lru_cache
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker, ValidationError

from app.problems import ProblemError
from app.spec import spec_path

_RFC3339 = re.compile(r"^\d{4}-\d{2}-\d{2}[Tt]\d{2}:\d{2}:\d{2}(\.\d+)?([Zz]|[+-]\d{2}:\d{2})$")
_format_checker = FormatChecker(formats=())


@_format_checker.checks("date-time")
def _is_date_time(value: object) -> bool:
    if not isinstance(value, str):
        return True  # `type` handles non-strings
    if not _RFC3339.match(value):
        return False
    try:
        datetime.fromisoformat(value.upper().replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


@lru_cache
def _validator() -> Draft202012Validator:
    schema = json.loads(spec_path("contracts/device-payload.schema.json").read_text(encoding="utf-8"))
    return Draft202012Validator(schema, format_checker=_format_checker)


_MESSAGES = {
    "required": "Wajib diisi.",
    "additionalProperties": "Isian ini tidak dikenal.",
    "type": "Tipenya tidak sesuai.",
    "const": "Nilainya tidak sesuai.",
    "enum": "Pilihan tidak dikenal.",
    "pattern": "Formatnya tidak sesuai.",
    "format": "Format waktu tidak sah.",
    "minimum": "Nilainya terlalu kecil.",
    "maximum": "Nilainya terlalu besar.",
    "minItems": "Jumlah item terlalu sedikit.",
    "maxItems": "Jumlah item terlalu banyak.",
    "maxLength": "Terlalu panjang.",
}


def _join(path: list[Any], name: str | None = None) -> str:
    out = ""
    for part in [*path, *([name] if name else [])]:
        out += f"[{part}]" if isinstance(part, int) else (f".{part}" if out else str(part))
    return out or "body"


def _field_errors(error: ValidationError) -> list[dict[str, str]]:
    path = list(error.absolute_path)
    message = _MESSAGES.get(str(error.validator), error.message)
    instance = error.instance if isinstance(error.instance, dict) else {}
    if error.validator == "required":
        names = [n for n in error.validator_value if n not in instance]
        return [{"field": _join(path, n), "message": message} for n in names]
    if error.validator == "additionalProperties":
        allowed = set(error.schema.get("properties", {}))
        return [{"field": _join(path, n), "message": message} for n in instance if n not in allowed]
    return [{"field": _join(path), "message": message}]


def validate(body: Any) -> dict[str, Any]:
    """Return the payload when it matches the schema; otherwise 422 `validation_error` with per-field errors."""
    errors = sorted(_validator().iter_errors(body), key=lambda e: [str(p) for p in e.absolute_path])
    if errors:
        fields = [f for e in errors for f in _field_errors(e)]
        raise ProblemError(422, "validation_error", "Payload perangkat tidak sesuai skema.", fields)
    return body


def parse_sent_at(value: str | None) -> datetime | None:
    return None if value is None else datetime.fromisoformat(value.upper().replace("Z", "+00:00"))
