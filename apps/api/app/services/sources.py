"""Backup mode of the demo (01 §3f): setMonitoringPointSource and injectDemoReading.

Both write device messages only through the one ingest service (app/services/ingest.py), so simulated input is
normalised, stored, evaluated and queued exactly like a real board's, and is labelled "simulasi" because the
sending device is `is_simulated` (K9).

Counter baselines are per mapping (K29): every source change opens a new mapping whose first message is the
baseline. When the new source is a simulated device the server writes that baseline message at once (K37),
so the first "+1 tangkapan" already counts. A board taking a point back sends its old NVS total first, which
becomes the baseline of its new mapping: no false catch in either direction.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.config import Settings
from app.models import Device, DeviceSensor, MonitoringPoint
from app.models.enums import MonitoringPointKind
from app.problems import ProblemError
from app.repositories import demo as demo_repo
from app.repositories import ingest as ingest_repo
from app.repositories import sources as repo
from app.rules.normalize import COUNTER_KINDS
from app.services import device_payload, ingest, master_data

POINT_NOT_FOUND = "Titik pantau tidak ditemukan."
NOT_SIMULATED = "Sumber titik ini perangkat fisik. Alihkan dulu ke perangkat simulasi."

DEFAULT_KIND = {
    MonitoringPointKind.SENTINEL: "catch_total",
    MonitoringPointKind.RAIN_GAUGE: "rain_tips_total",
    MonitoringPointKind.PEAT_WELL: "water_distance_cm",
}
INJECT_POINT_KIND = {
    "catch": MonitoringPointKind.SENTINEL,
    "rain_tip": MonitoringPointKind.RAIN_GAUGE,
    "water_depth": MonitoringPointKind.PEAT_WELL,
}
INJECT_READING_KIND = {"catch": "catch_total", "rain_tip": "rain_tips_total", "water_depth": "water_distance_cm"}


@dataclass(frozen=True)
class Injected:
    device_uid: str
    seq: int
    readings: list[dict[str, Any]]  # monitoring_point_code, kind (normalised), value


def _invalid(field: str, message: str) -> ProblemError:
    return ProblemError(422, "validation_error", "Ada isian yang tidak sah.", [{"field": field, "message": message}])


def _point(session: Session, cooperative_id: uuid.UUID, point_id: uuid.UUID) -> MonitoringPoint:
    point = repo.point_of_cooperative(session, cooperative_id, point_id)
    if point is None:
        raise ProblemError(404, "not_found", POINT_NOT_FOUND)
    return point


def _number(value: Decimal) -> int | float:
    return int(value) if value == value.to_integral_value() else float(value)


def send_simulated(
    session: Session, device: Device, sensor_key: str, reading_kind: str, value: Decimal, now: datetime
) -> ingest.IngestResult:
    """One 02 payload in the name of a simulated device, through the same ingest service (with rules).

    The caller holds the device row lock, so `seq` = last_seq + 1 is never handed out twice.
    """
    payload: dict[str, Any] = {
        "schema": 1,
        "device_id": device.device_uid,
        "seq": (device.last_seq or 0) + 1,
        # Full precision: second precision would put the effective time before the mapping's active_from
        # (written with microseconds in the same request), and the reading would find no mapping (02 §6 step 5).
        "sent_at": now.astimezone(UTC).isoformat(timespec="microseconds").replace("+00:00", "Z"),
        "time_ok": True,
        "via": "wifi",
        "gateway_id": None,
        "rssi": None,
        "battery_mv": None,
        "readings": [{"sensor": sensor_key, "kind": reading_kind, "value": _number(value)}],
    }
    device_payload.validate(payload)
    return ingest.ingest(session, device.id, payload, received_at=now)


def _write_baseline(session: Session, device: Device, mapping: DeviceSensor, now: datetime) -> None:
    """K37: the device's current total becomes the baseline of `mapping` (delta 0)."""
    total = repo.last_raw_of_sensor(session, device.id, mapping.sensor_key) or Decimal(0)
    send_simulated(session, device, mapping.sensor_key, mapping.reading_kind, total, now)


# ---------- setMonitoringPointSource ----------


def set_source(
    session: Session,
    cooperative_id: uuid.UUID,
    point_id: uuid.UUID,
    device_id: uuid.UUID,
    sensor_key: str,
    now: datetime,
) -> dict[str, Any]:
    """Close the active mapping, open a new one (one transaction). Allowed outside demo_mode. Commits."""
    try:
        point = _point(session, cooperative_id, point_id)
        if repo.device_of_cooperative(session, cooperative_id, device_id) is None:
            raise _invalid("device_id", "Perangkat tidak ditemukan di koperasi ini.")
        device = repo.lock_device(session, device_id)
        repo.lock_point(session, point.id)
        current = repo.active_mapping_of_point(session, point.id)
        if current is not None and (current.device_id, current.sensor_key) == (device.id, sensor_key):
            session.commit()  # already the source: nothing to change, the baseline stays
            return _point_out(session, cooperative_id, point.id)
        taken = repo.active_mapping_of_sensor(session, device.id, sensor_key)
        if taken is not None:
            raise ProblemError(
                409, "sensor_in_use", f"Sensor {sensor_key} di {device.device_uid} sedang dipakai titik lain."
            )
        if not device.is_active:
            raise _invalid("device_id", "Perangkat dinonaktifkan.")

        reading_kind = (
            current.reading_kind if current is not None else repo.last_mapping_kind(session, point.id)
        ) or DEFAULT_KIND[point.kind]
        if current is not None:
            repo.close_mapping(current, now)
            session.flush()
        mapping = DeviceSensor(
            device_id=device.id,
            sensor_key=sensor_key,
            monitoring_point_id=point.id,
            reading_kind=reading_kind,
            active_from=now,
        )
        repo.add_mapping(session, mapping)
        if device.is_simulated and reading_kind in COUNTER_KINDS:
            _write_baseline(session, device, mapping, now)
        result = _point_out(session, cooperative_id, point.id)
        session.commit()
    except Exception:
        session.rollback()
        raise
    return result


def _point_out(session: Session, cooperative_id: uuid.UUID, point_id: uuid.UUID) -> dict[str, Any]:
    return next(p for p in master_data.list_monitoring_points(session, cooperative_id) if p["id"] == point_id)


# ---------- injectDemoReading ----------


def inject(
    session: Session,
    cooperative_id: uuid.UUID,
    *,
    point_id: uuid.UUID,
    kind: str,
    count: int | None,
    depth_cm: float | None,
    now: datetime,
    settings: Settings,
) -> Injected:
    """01 §3f input for a point whose source is a simulated device. Commits."""
    if kind == "water_depth" and depth_cm is None:
        raise _invalid("depth_cm", "Wajib diisi untuk water_depth.")
    if kind != "water_depth" and count is None:
        raise _invalid("count", "Wajib diisi untuk catch dan rain_tip.")
    if settings.app_env == "prod":
        raise ProblemError(403, "forbidden", "Input tiruan tidak tersedia di lingkungan produksi.")
    if not demo_repo.demo_mode(session, cooperative_id):
        raise ProblemError(403, "demo_mode_off", "Fitur peragaan hanya aktif saat demo_mode menyala.")
    try:
        point = _point(session, cooperative_id, point_id)
        if point.kind != INJECT_POINT_KIND[kind]:
            raise _invalid("kind", "Jenis input tidak cocok dengan jenis titik pantau.")
        mapping = repo.active_mapping_of_point(session, point.id)
        if mapping is None:
            raise ProblemError(409, "point_not_simulated", NOT_SIMULATED)
        device = repo.lock_device(session, mapping.device_id)
        if not device.is_simulated:
            raise ProblemError(409, "point_not_simulated", NOT_SIMULATED)
        if mapping.reading_kind != INJECT_READING_KIND[kind]:
            raise _invalid("kind", f"Titik ini mengirim {mapping.reading_kind}; input tiruan belum mendukungnya.")

        if kind == "water_depth":
            assert depth_cm is not None
            value = Decimal(str(depth_cm)) + (point.sensor_offset_cm or Decimal(0))
        else:
            assert count is not None
            previous = ingest_repo.previous_raw(session, mapping.id)
            if previous is None:  # mapping made without a baseline (e.g. fixture): write it first (K37)
                _write_baseline(session, device, mapping, now)
                previous = ingest_repo.previous_raw(session, mapping.id)
                assert previous is not None
            value = previous + count
        result = send_simulated(session, device, mapping.sensor_key, mapping.reading_kind, value, now)
        if result.duplicate:  # cannot happen under the device lock unless last_seq is behind ingest_messages
            raise RuntimeError(f"simulated seq {device.last_seq} of {device.device_uid} already used")
        readings = [
            {"monitoring_point_code": point.code, "kind": r.kind.value, "value": r.value} for r in result.readings
        ]
        injected = Injected(device_uid=device.device_uid, seq=device.last_seq or 0, readings=readings)
        session.commit()
    except Exception:
        session.rollback()
        raise
    return injected
