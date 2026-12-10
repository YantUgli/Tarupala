import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Block, Cooperative, CooperativeSettings, Device, DeviceSensor, MonitoringPoint


def cooperative(session: Session, cooperative_id: uuid.UUID) -> Cooperative | None:
    return session.get(Cooperative, cooperative_id)


def settings(session: Session, cooperative_id: uuid.UUID) -> CooperativeSettings | None:
    return session.get(CooperativeSettings, cooperative_id)


def blocks(session: Session, cooperative_id: uuid.UUID) -> list[Block]:
    return list(session.scalars(select(Block).where(Block.cooperative_id == cooperative_id).order_by(Block.code)))


def points_with_block_code(session: Session, cooperative_id: uuid.UUID) -> list[tuple[MonitoringPoint, str]]:
    stmt = (
        select(MonitoringPoint, Block.code)
        .join(Block, Block.id == MonitoringPoint.block_id)
        .where(MonitoringPoint.cooperative_id == cooperative_id)
        .order_by(MonitoringPoint.kind, MonitoringPoint.code)  # enum order: sentinel, rain_gauge, peat_well
    )
    return [(point, code) for point, code in session.execute(stmt)]


def active_mappings(session: Session, cooperative_id: uuid.UUID) -> list[tuple[DeviceSensor, Device, MonitoringPoint]]:
    """Active device_sensors rows (active_to IS NULL) of one cooperative, with their device and point."""
    stmt = (
        select(DeviceSensor, Device, MonitoringPoint)
        .join(Device, Device.id == DeviceSensor.device_id)
        .join(MonitoringPoint, MonitoringPoint.id == DeviceSensor.monitoring_point_id)
        .where(Device.cooperative_id == cooperative_id, DeviceSensor.active_to.is_(None))
        .order_by(MonitoringPoint.kind, MonitoringPoint.code, DeviceSensor.active_from)
    )
    return [(m, d, p) for m, d, p in session.execute(stmt)]


def devices(session: Session, cooperative_id: uuid.UUID) -> list[Device]:
    stmt = select(Device).where(Device.cooperative_id == cooperative_id).order_by(Device.device_uid)
    return list(session.scalars(stmt))
