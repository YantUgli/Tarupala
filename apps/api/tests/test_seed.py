"""Master data loader (A02 step 4–5): same result as fixtures/tools/fixtures_resolver.py (imported from SPEC_DIR)."""

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from argon2 import PasswordHasher
from sqlalchemy import Engine, select
from sqlalchemy.orm import sessionmaker

from app.config import Settings
from app.models import (
    Block,
    Cooperative,
    CooperativeSettings,
    Device,
    DeviceSensor,
    MonitoringPoint,
    Recipient,
    User,
)
from app.services.security import sha256_hex
from app.services.seed import SeedRefused, build_master_data, load_master_data
from app.spec import load_demo_fixture, load_fixture_resolver
from tests.conftest import T

JKT = ZoneInfo("Asia/Jakarta")
# 16 Dec 2026 (contract T) plus the other reset moments checked by verify_fixtures (README §8).
LOAD_TIMES = [
    T,
    datetime(2027, 1, 11, 9, 0, tzinfo=JKT),
    datetime(2027, 1, 13, 14, 30, tzinfo=JKT),
    datetime(2027, 1, 17, 20, 0, tzinfo=JKT),
    datetime(2026, 12, 31, 23, 30, tzinfo=JKT),
    datetime(2027, 3, 31, 10, 0, tzinfo=JKT),
]
TABLES = (Cooperative, CooperativeSettings, User, Recipient, Block, MonitoringPoint, Device, DeviceSensor)


def plain(value: Any) -> Any:
    """Normalise to the resolver's JSON shape: ids/dates as strings, date-times as UTC `Z`, numbers as float."""
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, datetime):
        return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal | int) and not isinstance(value, bool):
        return float(value)
    if isinstance(value, list):
        return [plain(v) for v in value]
    if hasattr(value, "value") and isinstance(value.value, str):  # enum
        return value.value
    return value


def reference(now: datetime) -> dict[str, Any]:
    resolver = load_fixture_resolver()
    return resolver.Resolver(load_demo_fixture(), now).run()


def same_fields(ours: dict[str, Any], ref: dict[str, Any], skip: tuple[str, ...] = ()) -> None:
    for key, ref_value in ref.items():
        if key in skip:
            continue
        assert key in ours, f"field {key} missing"
        assert plain(ours[key]) == plain(ref_value), f"{key}: {ours[key]!r} != {ref_value!r}"


@pytest.mark.parametrize("now", LOAD_TIMES, ids=lambda d: d.strftime("%Y-%m-%dT%H%M"))
def test_master_data_equals_reference_resolver(now):
    ref = reference(now)
    ours = build_master_data(load_demo_fixture(), now)

    same_fields(ours.cooperative, ref["cooperative"])
    same_fields(ours.settings, ref["settings"])
    assert len(ours.users) == len(ref["users"])
    for mine, theirs in zip(ours.users, ref["users"], strict=True):
        same_fields(mine, theirs)
    for mine, theirs in zip(ours.recipients, ref["recipients"], strict=True):
        same_fields(mine, theirs)
    for mine, theirs in zip(ours.blocks, ref["blocks"], strict=True):
        same_fields(mine, theirs)
    for mine, theirs in zip(ours.monitoring_points, ref["monitoring_points"], strict=True):
        same_fields(mine, theirs)
    for mine, theirs in zip(ours.devices, ref["devices"], strict=True):
        same_fields(mine, theirs, skip=("api_key",))
        assert mine["api_key_hash"] == sha256_hex(theirs["api_key"])
        assert "api_key" not in mine

    uid_by_id = {d["id"]: d["device_uid"] for d in ours.devices}
    code_by_id = {p["id"]: p["code"] for p in ours.monitoring_points}
    expected = [
        (m["id"], m["device_uid"], m["sensor_key"], m["point"], m["reading_kind"], window)
        for window, group in (
            ((ref["history_start"], ref["loaded_at"]), "history"),
            ((ref["loaded_at"], None), "live"),
        )
        for m in ref["device_sensors"][group]
    ]
    got = [
        (
            str(m["id"]),
            uid_by_id[m["device_id"]],
            m["sensor_key"],
            code_by_id[m["monitoring_point_id"]],
            m["reading_kind"],
            (plain(m["active_from"]), plain(m["active_to"])),
        )
        for m in ours.device_sensors
    ]
    assert got == expected


def _dump(engine: Engine) -> dict[str, list[dict[str, Any]]]:
    with sessionmaker(bind=engine)() as session:
        out = {}
        for model in TABLES:
            columns = model.__table__.columns
            rows = session.execute(select(*columns).order_by(*model.__table__.primary_key.columns)).all()
            out[model.__tablename__] = [dict(zip(columns.keys(), row, strict=True)) for row in rows]
        return out


def _load(engine: Engine, now: datetime, settings: Settings | None = None) -> None:
    with sessionmaker(bind=engine)() as session, session.begin():
        load_master_data(session, load_demo_fixture(), now, settings or Settings(app_env="dev"))


def test_database_rows_match_reference_and_secrets_are_hashed(engine, seeded):
    ref = reference(T)
    rows = _dump(engine)

    users = {str(u["id"]): u for u in rows["users"]}
    hasher = PasswordHasher()
    for ref_user in ref["users"]:
        row = users[ref_user["id"]]
        assert row["password_hash"].startswith("$argon2id$")
        assert hasher.verify(row["password_hash"], ref_user["password"])
        same_fields(row, ref_user, skip=("password",))

    devices = {str(d["id"]): d for d in rows["devices"]}
    for ref_device in ref["devices"]:
        row = devices[ref_device["id"]]
        assert row["api_key_hash"] == sha256_hex(ref_device["api_key"])
        assert ref_device["api_key"] not in str(row)
        same_fields(row, ref_device, skip=("api_key",))

    blocks = {str(b["id"]): b for b in rows["blocks"]}
    for ref_block in ref["blocks"]:
        same_fields(blocks[ref_block["id"]], ref_block)
    recipients = {str(r["id"]): r for r in rows["recipients"]}
    for ref_recipient in ref["recipients"]:
        same_fields(recipients[ref_recipient["id"]], ref_recipient)
    assert {str(m["id"]) for m in rows["device_sensors"]} >= {
        m["id"] for group in ("history", "live") for m in ref["device_sensors"][group]
    }


def test_loading_twice_gives_identical_rows(engine, seeded):
    first = _dump(engine)
    _load(engine, T)
    assert _dump(engine) == first


def test_loader_refuses_prod(engine):
    with pytest.raises(SeedRefused), sessionmaker(bind=engine)() as session:
        load_master_data(session, load_demo_fixture(), T, Settings(app_env="prod"))


def test_demo_recipient_phones_replace_numbers_in_order():
    master = build_master_data(load_demo_fixture(), T, ["+628111111111", "+628222222222"])
    phones = [r["phone_e164"] for r in master.recipients]
    assert phones == ["+628111111111", "+628222222222", "+6281200000005", "+6281200000004"]


def test_seed_cli_loads_with_fixed_time(migrated_url, monkeypatch, capsys):
    from app import seed
    from app.config import get_settings
    from app.db import get_engine, get_sessionmaker

    monkeypatch.setenv("DATABASE_URL", migrated_url)
    monkeypatch.setenv("APP_ENV", "dev")
    for cached in (get_settings, get_engine, get_sessionmaker):
        cached.cache_clear()
    try:
        assert seed.main(["--at", "2026-12-16T08:55:00+07:00"]) == 0
        assert "OK  data induk" in capsys.readouterr().out
        monkeypatch.setenv("APP_ENV", "prod")
        get_settings.cache_clear()
        assert seed.main(["--at", "2026-12-16T08:55:00+07:00"]) == 2
    finally:
        for cached in (get_settings, get_engine, get_sessionmaker):
            cached.cache_clear()
