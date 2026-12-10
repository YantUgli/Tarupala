"""Queries of the ingest service (02 §6)."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import CooperativeSettings, Device, DeviceSensor, IngestMessage, MonitoringPoint, Reading


def device_by_key_hash(session: Session, api_key_hash: str) -> Device | None:
    return session.scalar(select(Device).where(Device.api_key_hash == api_key_hash))


def lock_device(session: Session, device_id: uuid.UUID) -> Device:
    """Row lock: messages of one device are normalised one at a time (previous raw value stays consistent)."""
    device = session.get(Device, device_id, with_for_update=True, populate_existing=True)
    assert device is not None
    return device


def settings(session: Session, cooperative_id: uuid.UUID) -> CooperativeSettings | None:
    return session.get(CooperativeSettings, cooperative_id)


def insert_message(session: Session, values: dict[str, Any]) -> int | None:
    """New message id, or None when `(device_id, seq)` was already received (duplicate)."""
    stmt = (
        insert(IngestMessage)
        .values(**values)
        .on_conflict_do_nothing(index_elements=["device_id", "seq"])
        .returning(IngestMessage.id)
    )
    return session.scalar(stmt)


def mapping_at(
    session: Session, device_id: uuid.UUID, sensor_key: str, at: datetime
) -> tuple[DeviceSensor, MonitoringPoint] | None:
    """Mapping of a device sensor active at `at`: active_from <= at < active_to (or no active_to)."""
    stmt = (
        select(DeviceSensor, MonitoringPoint)
        .join(MonitoringPoint, MonitoringPoint.id == DeviceSensor.monitoring_point_id)
        .where(
            DeviceSensor.device_id == device_id,
            DeviceSensor.sensor_key == sensor_key,
            DeviceSensor.active_from <= at,
            or_(DeviceSensor.active_to.is_(None), DeviceSensor.active_to > at),
        )
        .order_by(DeviceSensor.active_from.desc())
        .limit(1)
    )
    row = session.execute(stmt).first()
    return (row[0], row[1]) if row else None


def previous_raw(session: Session, device_sensor_id: uuid.UUID) -> Decimal | None:
    """Raw value of the last reading stored for this mapping (K29 baseline is per mapping)."""
    stmt = (
        select(Reading.raw_value)
        .where(Reading.device_sensor_id == device_sensor_id)
        .order_by(Reading.id.desc())
        .limit(1)
    )
    return session.scalar(stmt)


def add_reading(session: Session, reading: Reading) -> None:
    session.add(reading)
