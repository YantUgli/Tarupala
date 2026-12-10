"""CSRF defence (01 §7): one origin via Caddy + SameSite=Lax + every data-changing request must be
`Content-Type: application/json`. A cross-site HTML form can only send form/multipart/text bodies, and a
cross-site fetch with application/json needs a CORS preflight that this API never grants.

Checked by the app-wide guard (routers/deps.py), so only matched routes are affected (404/405 stay as they are).
Exempt: /ingest (device key, not a cookie) and /webhooks (Meta signs the request).
Rejected requests get 422 `validation_error` (an existing contract code) with the field `Content-Type`.
"""

from fastapi import Request

from app.problems import ProblemError

MUTATING_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
JSON_MEDIA_TYPE = "application/json"
EXEMPT_PREFIXES = ("/ingest", "/webhooks/")


def is_json(content_type: str | None) -> bool:
    return (content_type or "").split(";")[0].strip().lower() == JSON_MEDIA_TYPE


def check_content_type(request: Request, api_prefix: str) -> None:
    if request.method not in MUTATING_METHODS:
        return
    path = request.url.path.removeprefix(api_prefix)
    if path == EXEMPT_PREFIXES[0] or path.startswith(EXEMPT_PREFIXES[1]):
        return
    if not is_json(request.headers.get("content-type")):
        raise ProblemError(
            422,
            "validation_error",
            "Permintaan pengubah data wajib memakai Content-Type: application/json.",
            [{"field": "Content-Type", "message": "Harus application/json."}],
        )
