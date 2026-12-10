"""POST /ingest (02 §5–6). The body is validated against device-payload.schema.json by the service, so the
order of checks is exactly 02 §6 step 1: schema -> device key -> device_id."""

from typing import Annotated, Any

from fastapi import APIRouter, Body, Header

from app.problems import PROBLEM_MEDIA_TYPE
from app.routers.deps import DbSession, Now
from app.schemas.ingest import IngestResponse
from app.services import ingest as service

router = APIRouter(tags=["device"])

_PROBLEM = {"content": {PROBLEM_MEDIA_TYPE: {}}}


@router.post(
    "/ingest",
    operation_id="ingestDevicePayload",
    response_model=IngestResponse,
    responses={
        401: {"description": "device_key_invalid", **_PROBLEM},
        403: {"description": "device_mismatch / device_inactive", **_PROBLEM},
        422: {"description": "validation_error", **_PROBLEM},
    },
)
def ingest_device_payload(
    body: Annotated[Any, Body()],
    session: DbSession,
    now: Now,
    x_device_key: Annotated[str | None, Header()] = None,
) -> IngestResponse:
    result = service.receive(session, x_device_key, body, now)
    return IngestResponse(
        accepted=True, duplicate=result.duplicate, next_interval_s=result.next_interval_s, server_time=now
    )
