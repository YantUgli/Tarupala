"""Master data reads (getCooperative, getSettings, listBlocks, listMonitoringPoints, listDevices)."""

import uuid
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.models import Cooperative, CooperativeSettings
from app.problems import ProblemError
from app.repositories import master_data as repo
from app.rules import device_status
from app.rules.high_risk import current_window


def _cooperative(session: Session, cooperative_id: uuid.UUID) -> Cooperative:
    coop = repo.cooperative(session, cooperative_id)
    if coop is None:
        raise ProblemError(404, "not_found", "Koperasi tidak ditemukan.")
    return coop


def _settings(session: Session, cooperative_id: uuid.UUID) -> CooperativeSettings:
    found = repo.settings(session, cooperative_id)
    if found is None:  # every cooperative gets a settings row when it is created (loader, P1 admin)
        raise ProblemError(404, "not_found", "Pengaturan koperasi tidak ditemukan.")
    return found


def get_cooperative(session: Session, cooperative_id: uuid.UUID) -> Cooperative:
    return _cooperative(session, cooperative_id)


def get_settings(session: Session, cooperative_id: uuid.UUID) -> dict[str, Any]:
    s = _settings(session, cooperative_id)
    values = {c.key: getattr(s, c.key) for c in CooperativeSettings.__table__.columns if c.key != "created_at"}
    values["effective_report_interval_s"] = device_status.effective_interval_s(None, s.demo_mode, s.report_interval_s)
    return values


def list_blocks(session: Session, cooperative_id: uuid.UUID, now: datetime) -> list[dict[str, Any]]:
    """`high_risk_window` is the window running today in the cooperative's timezone (04 §3a, §4.5)."""
    today = now.astimezone(ZoneInfo(_cooperative(session, cooperative_id).timezone)).date()
    items = []
    for block in repo.blocks(session, cooperative_id):
        window = current_window(block.felling_date, today)
        items.append(
            {
                "id": block.id,
                "code": block.code,
                "name": block.name,
                "area_ha": block.area_ha,
                "land_type": block.land_type,
                "felling_date": block.felling_date,
                "planting_date": block.planting_date,
                "centroid_lat": block.centroid_lat,
                "centroid_lng": block.centroid_lng,
                "high_risk_window": None if window is None else vars(window),
            }
        )
    return items


def list_monitoring_points(session: Session, cooperative_id: uuid.UUID) -> list[dict[str, Any]]:
    sources: dict[uuid.UUID, dict[str, Any]] = {}
    for mapping, device, point in repo.active_mappings(session, cooperative_id):
        # Ordered by active_from, so the newest active mapping wins if there were ever two.
        sources[point.id] = {
            "device_id": device.id,
            "device_uid": device.device_uid,
            "sensor_key": mapping.sensor_key,
            "is_simulated": device.is_simulated,
            "active_from": mapping.active_from,
        }
    fields = ("id", "block_id", "kind", "code", "name", "lat", "lng", "mm_per_tip", "sensor_offset_cm", "is_active")
    return [
        {**{f: getattr(point, f) for f in fields}, "block_code": block_code, "source": sources.get(point.id)}
        for point, block_code in repo.points_with_block_code(session, cooperative_id)
    ]


def list_devices(session: Session, cooperative_id: uuid.UUID, now: datetime) -> list[dict[str, Any]]:
    """Never returns the device key or its hash."""
    s = _settings(session, cooperative_id)
    sensors: dict[uuid.UUID, list[dict[str, Any]]] = {}
    for mapping, device, point in repo.active_mappings(session, cooperative_id):
        sensors.setdefault(device.id, []).append(
            {
                "sensor_key": mapping.sensor_key,
                "reading_kind": mapping.reading_kind,
                "monitoring_point_id": point.id,
                "monitoring_point_code": point.code,
            }
        )
    items = []
    for device in repo.devices(session, cooperative_id):
        interval = device_status.effective_interval_s(device.report_interval_s, s.demo_mode, s.report_interval_s)
        offline = device_status.is_offline(
            is_active=device.is_active,
            last_seen_at=device.last_seen_at,
            created_at=device.created_at,
            interval_s=interval,
            offline_factor=float(s.device_offline_factor),
            offline_min_s=s.device_offline_min_s,
            now=now,
        )
        items.append(
            {
                "id": device.id,
                "device_uid": device.device_uid,
                "hardware": device.hardware,
                "is_simulated": device.is_simulated,
                "is_active": device.is_active,
                "report_interval_s": device.report_interval_s,
                "effective_interval_s": interval,
                "last_seen_at": device.last_seen_at,
                "last_seq": device.last_seq,
                "is_offline": offline,
                "sensors": sensors.get(device.id, []),
            }
        )
    return items
