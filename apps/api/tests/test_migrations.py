"""Migrations 0001–0003 create every table, enum and index of docs/03 and downgrades cleanly."""

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect, text

from app.models import Base
from tests.conftest import alembic_config

TABLES_03 = {
    "cooperatives",
    "cooperative_settings",
    "users",
    "sessions",
    "recipients",
    "blocks",
    "monitoring_points",
    "devices",
    "device_sensors",
    "ingest_messages",
    "readings",
    "census_surveys",
    "alerts",
    "actions",
    "notifications",
    "monthly_reports",
    "job_runs",  # 0003 (A12)
}

ENUMS_03 = {
    "user_role": ["tarupala_admin", "manager", "ics_officer", "field_officer"],
    "land_type": ["mineral", "peat"],
    "monitoring_point_kind": ["sentinel", "rain_gauge", "peat_well"],
    "device_hardware": ["esp32_devkit", "heltec_v3", "simulator"],
    "ingest_via": ["wifi", "lora"],
    "reading_kind": ["catch", "rain_mm", "water_depth_cm"],
    "alert_type": [
        "catch_yellow",
        "census_red",
        "peat_water_low",
        "high_risk_period",
        "wet_week",
        "pheromone_due",
        "census_due",
        "device_offline",
    ],
    "alert_level": ["info", "yellow", "red"],
    "alert_status": ["open", "acknowledged", "resolved"],
    "action_type": [
        "inspection",
        "larvae_collection",
        "breeding_site_destroyed",
        "insecticide_applied",
        "pheromone_replaced",
        "replanting",
        "trap_maintenance",
        "other",
    ],
    "notification_channel": ["preview", "whatsapp"],
    "notification_status": ["queued", "sent", "delivered", "read", "failed"],
}

ENUM_SQL = """
SELECT t.typname, array_agg(e.enumlabel ORDER BY e.enumsortorder)
FROM pg_type t JOIN pg_enum e ON e.enumtypid = t.oid JOIN pg_namespace n ON n.oid = t.typnamespace
WHERE n.nspname = 'public' GROUP BY t.typname
"""


def _indexes(conn) -> dict[str, str]:
    rows = conn.execute(text("SELECT indexname, indexdef FROM pg_indexes WHERE schemaname = 'public'"))
    return dict(rows.all())


def test_upgrade_creates_schema_of_03_and_downgrade_is_clean(scratch_db_url):
    cfg = alembic_config(scratch_db_url)
    engine = create_engine(scratch_db_url)
    try:
        command.upgrade(cfg, "head")
        with engine.connect() as conn:
            tables = set(inspect(conn).get_table_names()) - {"alembic_version"}
            assert tables == TABLES_03
            assert dict(conn.execute(text(ENUM_SQL)).all()) == ENUMS_03

            idx = _indexes(conn)
            assert "WHERE (status <> 'resolved'::alert_status)" in idx["uq_alerts_open_dedupe_key"]
            assert idx["uq_alerts_open_dedupe_key"].startswith("CREATE UNIQUE INDEX")
            assert (
                "(cooperative_id, dedupe_key, period_key) WHERE (period_key IS NOT NULL)"
                in (idx["uq_alerts_dedupe_key_period_key"])
            )
            assert "(device_id, sensor_key) WHERE (active_to IS NULL)" in idx["uq_device_sensors_active"]
            assert "(monitoring_point_id, kind, measured_at)" in idx["ix_readings_point_kind_measured_at"]
            assert "(device_sensor_id, measured_at)" in idx["ix_readings_device_sensor_measured_at"]
            assert "(device_id, seq)" in idx["uq_ingest_messages_device_id_seq"]
            assert "(cooperative_id, period)" in idx["uq_monthly_reports_cooperative_id_period"]
            # K47 (0002): queue scan of the worker
            queue = idx["ix_notifications_queued_next_attempt_at"]
            assert "(next_attempt_at) WHERE (status = 'queued'::notification_status)" in queue

            # Models and migration agree: nothing left for autogenerate to do.
            diff = compare_metadata(MigrationContext.configure(conn, opts={"compare_type": True}), Base.metadata)
            assert diff == []

        command.downgrade(cfg, "base")
        with engine.connect() as conn:
            assert set(inspect(conn).get_table_names()) == {"alembic_version"}
            assert conn.execute(text(ENUM_SQL)).all() == []

        command.upgrade(cfg, "head")  # repeatable
    finally:
        engine.dispose()


def test_open_alert_dedupe_index_blocks_duplicates_until_resolved(engine):
    """04 §5b: one open alert per dedupe_key; a resolved one does not block a new one."""
    coop = "c0000000-0000-4000-8000-0000000000aa"
    insert = text(
        "INSERT INTO alerts (cooperative_id, type, level, status, dedupe_key, title, evidence, latest_evidence,"
        " last_triggered_at, opened_at) VALUES (:coop, 'catch_yellow', 'yellow', :status, 'catch_yellow:x',"
        " 't', '{}', '{}', now(), now())"
    )
    with engine.connect() as conn:
        tx = conn.begin()
        try:
            conn.execute(
                text(
                    "INSERT INTO cooperatives (id, name, district, province, total_area_ha) VALUES (:c,'n','d','p',1)"
                ),
                {"c": coop},
            )
            conn.execute(insert, {"coop": coop, "status": "resolved"})
            conn.execute(insert, {"coop": coop, "status": "open"})
            nested = conn.begin_nested()
            try:
                conn.execute(insert, {"coop": coop, "status": "acknowledged"})
                raise AssertionError("second unresolved alert with the same dedupe_key was accepted")
            except Exception as exc:  # noqa: BLE001
                assert "uq_alerts_open_dedupe_key" in str(exc)
                nested.rollback()
        finally:
            tx.rollback()
