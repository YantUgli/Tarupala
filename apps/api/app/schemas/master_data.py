import uuid
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.models.enums import DeviceHardware, LandType, MonitoringPointKind
from app.schemas.common import Number, UtcDateTime


class Cooperative(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    district: str
    province: str
    timezone: str
    total_area_ha: Number


class Settings(BaseModel):
    catch_yellow_per_trap_week: int
    catch_rising_weeks: int
    catch_rising_min_growth_pct: int
    catch_rising_min_avg: Number
    census_red_frond_pct: Number
    census_red_palms_per_ha: Number
    peat_max_depth_cm: int
    peat_warning_margin_cm: int
    peat_confirm_readings: int
    wet_week_min_mm: Number | None
    pheromone_interval_weeks: int
    pheromone_lead_days: int
    census_interval_days: int
    device_offline_factor: Number
    device_offline_min_s: int
    report_interval_s: int
    demo_mode: bool
    effective_report_interval_s: int


class HighRiskWindow(BaseModel):
    window: Literal["14-18", "24-28"]
    month_no: int
    starts_on: date
    ends_on: date


class Block(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    area_ha: Number
    land_type: LandType
    felling_date: date
    planting_date: date | None
    centroid_lat: Number | None
    centroid_lng: Number | None
    high_risk_window: HighRiskWindow | None


class BlockList(BaseModel):
    items: list[Block]


class PointSource(BaseModel):
    device_id: uuid.UUID
    device_uid: str
    sensor_key: str
    is_simulated: bool
    active_from: UtcDateTime


class MonitoringPoint(BaseModel):
    id: uuid.UUID
    block_id: uuid.UUID
    block_code: str
    kind: MonitoringPointKind
    code: str
    name: str
    lat: Number | None
    lng: Number | None
    mm_per_tip: Number | None
    sensor_offset_cm: Number | None
    is_active: bool
    source: PointSource | None


class MonitoringPointList(BaseModel):
    items: list[MonitoringPoint]


class DeviceSensor(BaseModel):
    sensor_key: str
    reading_kind: Literal["catch_total", "rain_tips_total", "water_distance_cm", "water_column_cm"]
    monitoring_point_id: uuid.UUID
    monitoring_point_code: str


class Device(BaseModel):
    id: uuid.UUID
    device_uid: str
    hardware: DeviceHardware
    is_simulated: bool
    is_active: bool
    report_interval_s: int | None
    effective_interval_s: int
    last_seen_at: UtcDateTime | None
    last_seq: int | None
    is_offline: bool
    sensors: list[DeviceSensor]


class DeviceList(BaseModel):
    items: list[Device]
