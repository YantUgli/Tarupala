"""Device mapping queries for setMonitoringPointSource and injectDemoReading (K29, K37, 01 §3f)."""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Device, DeviceSensor, MonitoringPoint, Reading


def point_of_cooperative(session: Session, cooperative_id: uuid.UUID, point_id: uuid.UUID) -> MonitoringPoint | None:
    return session.scalar(
        select(MonitoringPoint).where(MonitoringPoint.id == point_id, MonitoringPoint.cooperative_id == cooperative_id)
    )


def device_of_cooperative(session: Session, cooperative_id: uuid.UUID, device_id: uuid.UUID) -> Device | None:
    return session.scalar(select(Device).where(Device.id == device_id, Device.cooperative_id == cooperative_id))


def lock_device(session: Session, device_id: uuid.UUID) -> Device:
    """Row lock held until commit: seq and counter totals of one device are computed one request at a time."""
    device = session.get(Device, device_id, with_for_update=True, populate_existing=True)
    assert device is not None
    return device


def lock_point(session: Session, point_id: uuid.UUID) -> None:
    """Serialises two source changes of the same point (one active mapping per point)."""
    session.get(MonitoringPoint, point_id, with_for_update=True, populate_existing=True)


def active_mapping_of_point(session: Session, point_id: uuid.UUID) -> DeviceSensor | None:
    stmt = (
        select(DeviceSensor)
        .where(DeviceSensor.monitoring_point_id == point_id, DeviceSensor.active_to.is_(None))
        .order_by(DeviceSensor.active_from.desc())
        .limit(1)
    )
    return session.scalar(stmt)


def active_mapping_of_sensor(session: Session, device_id: uuid.UUID, sensor_key: str) -> DeviceSensor | None:
    stmt = select(DeviceSensor).where(
        DeviceSensor.device_id == device_id, DeviceSensor.sensor_key == sensor_key, DeviceSensor.active_to.is_(None)
    )
    return session.scalar(stmt)


def last_mapping_kind(session: Session, point_id: uuid.UUID) -> str | None:
    """reading_kind of the newest mapping of a point, active or not (keeps water_column_cm wells as they are)."""
    stmt = (
        select(DeviceSensor.reading_kind)
        .where(DeviceSensor.monitoring_point_id == point_id)
        .order_by(DeviceSensor.active_from.desc())
        .limit(1)
    )
    return session.scalar(stmt)


def add_mapping(session: Session, mapping: DeviceSensor) -> None:
    session.add(mapping)
    session.flush()


def last_raw_of_sensor(session: Session, device_id: uuid.UUID, sensor_key: str) -> Decimal | None:
    """The device's current cumulative total of one sensor: raw value of its newest reading, any mapping."""
    stmt = (
        select(Reading.raw_value)
        .join(DeviceSensor, DeviceSensor.id == Reading.device_sensor_id)
        .where(DeviceSensor.device_id == device_id, DeviceSensor.sensor_key == sensor_key)
        .order_by(Reading.id.desc())
        .limit(1)
    )
    return session.scalar(stmt)


def close_mapping(mapping: DeviceSensor, at: datetime) -> None:
    mapping.active_to = at
