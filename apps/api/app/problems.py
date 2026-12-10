"""Problem Details (RFC 9457) with a machine `code` (contract info.description) as the global error format."""

import logging
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)

PROBLEM_MEDIA_TYPE = "application/problem+json"

# Default `code` when an HTTP error is raised without one.
_DEFAULT_CODES = {
    401: "unauthenticated",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    422: "validation_error",
    500: "internal_error",
    503: "db_unavailable",
}

# Indonesian messages for the most common pydantic error types; anything else falls back to pydantic's text.
_FIELD_MESSAGES = {
    "missing": "Wajib diisi.",
    "string_too_short": "Terlalu pendek.",
    "string_too_long": "Terlalu panjang.",
    "string_pattern_mismatch": "Formatnya tidak sesuai.",
    "int_parsing": "Harus bilangan bulat.",
    "int_type": "Harus bilangan bulat.",
    "float_parsing": "Harus angka.",
    "float_type": "Harus angka.",
    "greater_than": "Nilainya terlalu kecil.",
    "greater_than_equal": "Nilainya terlalu kecil.",
    "less_than": "Nilainya terlalu besar.",
    "less_than_equal": "Nilainya terlalu besar.",
    "enum": "Pilihan tidak dikenal.",
    "literal_error": "Pilihan tidak dikenal.",
    "uuid_parsing": "Harus UUID.",
    "datetime_parsing": "Format waktu tidak sah.",
    "datetime_from_date_parsing": "Format waktu tidak sah.",
    "date_parsing": "Format tanggal tidak sah.",
    "date_from_datetime_parsing": "Format tanggal tidak sah.",
    "bool_parsing": "Harus true atau false.",
    "json_invalid": "JSON tidak sah.",
    "extra_forbidden": "Isian ini tidak dikenal.",
}


class ProblemError(Exception):
    """Raise from services/routers to answer with a Problem Details response."""

    def __init__(
        self,
        status: int,
        code: str,
        detail: str | None = None,
        errors: list[dict[str, str]] | None = None,
    ) -> None:
        super().__init__(detail or code)
        self.status = status
        self.code = code
        self.detail = detail
        self.errors = errors


def problem_response(
    status: int,
    code: str,
    detail: str | None = None,
    errors: list[dict[str, str]] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    body: dict[str, Any] = {
        "type": "about:blank",
        "title": HTTPStatus(status).phrase,
        "status": status,
        "code": code,
    }
    if detail:
        body["detail"] = detail
    if errors is not None:
        body["errors"] = errors
    return JSONResponse(body, status_code=status, media_type=PROBLEM_MEDIA_TYPE, headers=headers)


def field_path(loc: tuple[int | str, ...]) -> str:
    """('body', 'readings', 0, 'value') -> 'readings[0].value' (format of Problem.errors[].field)."""
    parts = list(loc)
    if parts and parts[0] in ("body", "query", "path", "header", "cookie") and len(parts) > 1:
        parts = parts[1:]
    out = ""
    for part in parts:
        if isinstance(part, int):
            out += f"[{part}]"
        else:
            out += f".{part}" if out else str(part)
    return out or "body"


def validation_errors(exc: RequestValidationError) -> list[dict[str, str]]:
    return [
        {
            "field": field_path(tuple(err.get("loc", ()))),
            "message": _FIELD_MESSAGES.get(err["type"], err["msg"]),
        }
        for err in exc.errors()
    ]


def install_problem_handlers(app: FastAPI) -> None:
    @app.exception_handler(ProblemError)
    async def _problem(_: Request, exc: ProblemError) -> JSONResponse:
        return problem_response(exc.status, exc.code, exc.detail, exc.errors)

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = _DEFAULT_CODES.get(exc.status_code, HTTPStatus(exc.status_code).phrase.lower().replace(" ", "_"))
        detail = (
            exc.detail if isinstance(exc.detail, str) and exc.detail != HTTPStatus(exc.status_code).phrase else None
        )
        return problem_response(exc.status_code, code, detail, headers=getattr(exc, "headers", None))

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        return problem_response(422, "validation_error", "Ada isian yang tidak sah.", validation_errors(exc))

    @app.exception_handler(Exception)
    async def _unexpected(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled error", extra={"path": request.url.path})
        return problem_response(500, "internal_error", "Terjadi galat di server.")
