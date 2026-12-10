"""Queries of the demo reset (04 §8c, fixtures/README.md §5)."""

import uuid
from collections.abc import Sequence
from typing import Any

from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from app.models import (
    Action,
    Alert,
    Base,
    CensusSurvey,
    CooperativeSettings,
    Device,
    DeviceSensor,
    IngestMessage,
    MonitoringPoint,
    MonthlyReport,
    Notification,
    Reading,
)


def demo_mode(session: Session, cooperative_id: uuid.UUID) -> bool:
    return bool(
        session.scalar(
            select(CooperativeSettings.demo_mode).where(CooperativeSettings.cooperative_id == cooperative_id)
        )
    )


def lock_devices(session: Session, cooperative_id: uuid.UUID) -> None:
    """Serialise with running ingests of this cooperative (they lock their device row too)."""
    session.execute(select(Device.id).where(Device.cooperative_id == cooperative_id).with_for_update())


def report_files(session: Session, cooperative_id: uuid.UUID) -> list[str]:
    return list(session.scalars(select(MonthlyReport.file_path).where(MonthlyReport.cooperative_id == cooperative_id)))


def delete_transaction_data(session: Session, cooperative_id: uuid.UUID) -> None:
    """readings, ingest_messages, notifications, actions, census_surveys, alerts, device_sensors, monthly_reports."""
    devices = select(Device.id).where(Device.cooperative_id == cooperative_id)
    points = select(MonitoringPoint.id).where(MonitoringPoint.cooperative_id == cooperative_id)
    messages = select(IngestMessage.id).where(IngestMessage.device_id.in_(devices))
    mappings = select(DeviceSensor.id).where(DeviceSensor.device_id.in_(devices))
    session.execute(
        delete(Reading).where(
            Reading.monitoring_point_id.in_(points)
            | Reading.message_id.in_(messages)
            | Reading.device_sensor_id.in_(mappings)
        )
    )
    session.execute(delete(IngestMessage).where(IngestMessage.device_id.in_(devices)))
    for model in (Notification, Action, CensusSurvey, Alert, MonthlyReport):
        session.execute(delete(model).where(model.cooperative_id == cooperative_id))
    session.execute(delete(DeviceSensor).where(DeviceSensor.device_id.in_(devices)))


def insert_rows(session: Session, model: type[Base], rows: Sequence[dict[str, Any]]) -> None:
    if rows:
        session.execute(insert(model), list(rows))
