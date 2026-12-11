"""Master data P0 reads and the source change of a monitoring point (K29, K37).
Access (role + cooperative membership) is checked by the app-wide guard."""

import uuid

from fastapi import APIRouter

from app.problems import PROBLEM_MEDIA_TYPE
from app.routers.deps import CurrentAccess, DbSession, Now
from app.schemas.demo import SourceUpdate
from app.schemas.master_data import BlockList, Cooperative, DeviceList, MonitoringPoint, MonitoringPointList, Settings
from app.services import master_data as service
from app.services import sources

router = APIRouter(prefix="/cooperatives/{cooperative_id}", tags=["master-data"])

_PROBLEM = {"content": {PROBLEM_MEDIA_TYPE: {}}}
_ERRORS = {401: {"description": "unauthenticated", **_PROBLEM}, 403: {"description": "forbidden", **_PROBLEM}}


def _coop(access: CurrentAccess) -> uuid.UUID:
    assert access.cooperative_id is not None
    return access.cooperative_id


@router.get(
    "",
    operation_id="getCooperative",
    response_model=Cooperative,
    responses={**_ERRORS, 404: {"description": "not_found", **_PROBLEM}},
)
def get_cooperative(cooperative_id: uuid.UUID, access: CurrentAccess, session: DbSession) -> Cooperative:
    return Cooperative.model_validate(service.get_cooperative(session, _coop(access)))


@router.get("/settings", operation_id="getSettings", response_model=Settings, responses=_ERRORS)
def get_settings(cooperative_id: uuid.UUID, access: CurrentAccess, session: DbSession) -> Settings:
    return Settings.model_validate(service.get_settings(session, _coop(access)))


@router.get("/blocks", operation_id="listBlocks", response_model=BlockList, responses=_ERRORS)
def list_blocks(cooperative_id: uuid.UUID, access: CurrentAccess, session: DbSession, now: Now) -> BlockList:
    return BlockList.model_validate({"items": service.list_blocks(session, _coop(access), now)})


@router.get(
    "/monitoring-points", operation_id="listMonitoringPoints", response_model=MonitoringPointList, responses=_ERRORS
)
def list_monitoring_points(cooperative_id: uuid.UUID, access: CurrentAccess, session: DbSession) -> MonitoringPointList:
    return MonitoringPointList.model_validate({"items": service.list_monitoring_points(session, _coop(access))})


@router.get("/devices", operation_id="listDevices", response_model=DeviceList, responses=_ERRORS)
def list_devices(cooperative_id: uuid.UUID, access: CurrentAccess, session: DbSession, now: Now) -> DeviceList:
    return DeviceList.model_validate({"items": service.list_devices(session, _coop(access), now)})


@router.put(
    "/monitoring-points/{monitoring_point_id}/source",
    operation_id="setMonitoringPointSource",
    response_model=MonitoringPoint,
    responses={
        **_ERRORS,
        404: {"description": "not_found", **_PROBLEM},
        409: {"description": "sensor already used by another point", **_PROBLEM},
        422: {"description": "validation_error", **_PROBLEM},
    },
)
def set_monitoring_point_source(
    cooperative_id: uuid.UUID,
    monitoring_point_id: uuid.UUID,
    body: SourceUpdate,
    access: CurrentAccess,
    session: DbSession,
    now: Now,
) -> MonitoringPoint:
    point = sources.set_source(session, _coop(access), monitoring_point_id, body.device_id, body.sensor_key, now)
    return MonitoringPoint.model_validate(point)
