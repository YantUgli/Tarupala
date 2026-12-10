"""Enum values from 03-model-data.md (English names, K13)."""

from enum import StrEnum


class UserRole(StrEnum):
    TARUPALA_ADMIN = "tarupala_admin"
    MANAGER = "manager"
    ICS_OFFICER = "ics_officer"
    FIELD_OFFICER = "field_officer"


class LandType(StrEnum):
    MINERAL = "mineral"
    PEAT = "peat"


class MonitoringPointKind(StrEnum):
    SENTINEL = "sentinel"
    RAIN_GAUGE = "rain_gauge"
    PEAT_WELL = "peat_well"


class DeviceHardware(StrEnum):
    ESP32_DEVKIT = "esp32_devkit"
    HELTEC_V3 = "heltec_v3"
    SIMULATOR = "simulator"


class IngestVia(StrEnum):
    WIFI = "wifi"
    LORA = "lora"


class ReadingKind(StrEnum):
    """Normalized quantity in `readings.kind`; not the payload kinds in `device_sensors.reading_kind`."""

    CATCH = "catch"
    RAIN_MM = "rain_mm"
    WATER_DEPTH_CM = "water_depth_cm"


class AlertType(StrEnum):
    CATCH_YELLOW = "catch_yellow"
    CENSUS_RED = "census_red"
    PEAT_WATER_LOW = "peat_water_low"
    HIGH_RISK_PERIOD = "high_risk_period"
    WET_WEEK = "wet_week"
    PHEROMONE_DUE = "pheromone_due"
    CENSUS_DUE = "census_due"
    DEVICE_OFFLINE = "device_offline"


class AlertLevel(StrEnum):
    INFO = "info"
    YELLOW = "yellow"
    RED = "red"


class AlertStatus(StrEnum):
    OPEN = "open"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"


class ActionType(StrEnum):
    INSPECTION = "inspection"
    LARVAE_COLLECTION = "larvae_collection"
    BREEDING_SITE_DESTROYED = "breeding_site_destroyed"
    INSECTICIDE_APPLIED = "insecticide_applied"
    PHEROMONE_REPLACED = "pheromone_replaced"
    REPLANTING = "replanting"
    TRAP_MAINTENANCE = "trap_maintenance"
    OTHER = "other"


class NotificationChannel(StrEnum):
    PREVIEW = "preview"
    WHATSAPP = "whatsapp"


class NotificationStatus(StrEnum):
    QUEUED = "queued"
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"
