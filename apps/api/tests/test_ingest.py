"""POST /ingest (02 §5–6) on a real database loaded with the demo cooperative at T."""

from datetime import timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, func, select, update
from sqlalchemy.orm import sessionmaker

from app.main import create_app
from app.models import Device, IngestMessage
from app.routers.deps import get_now
from app.services import evaluation
from tests.conftest import FakeClock, T, make_client
from tests.contract import assert_matches_contract
from tests.demo_helpers import D01_KEY, catch, catch_this_week, load_demo, payload, readings

URL = "/api/v1/ingest"


@pytest.fixture
def dev(engine: Engine) -> TestClient:
    """Demo cooperative freshly loaded at T; the clock stands 10 s after T (live mappings are active)."""
    load_demo(engine, T)
    clock = FakeClock(T + timedelta(seconds=10))
    app = create_app()
    app.dependency_overrides[get_now] = clock
    client = make_client(engine, app)
    client.clock = clock  # type: ignore[attr-defined]
    return client


def post(client: TestClient, body, key: str | None = D01_KEY):
    headers = {"X-Device-Key": key} if key is not None else {}
    response = client.post(URL, json=body, headers=headers)
    assert_matches_contract(response, "ingestDevicePayload")
    return response


def live(engine: Engine, code: str = "S1") -> list[dict]:
    return [r for r in readings(engine) if r["monitoring_point_code"] == code and r["device_uid"] == "TRP-D01"]


def device(engine: Engine, uid: str = "TRP-D01") -> Device:
    with sessionmaker(bind=engine)() as session:
        return session.scalar(select(Device).where(Device.device_uid == uid))


def message_count(engine: Engine, uid: str = "TRP-D01") -> int:
    with sessionmaker(bind=engine)() as session:
        return session.scalar(
            select(func.count()).select_from(IngestMessage).join(Device).where(Device.device_uid == uid)
        )


# ---------- authentication and schema (02 §5, §6 step 1) ----------


@pytest.mark.parametrize("key", [None, "", "kunci-salah"], ids=["missing", "empty", "unknown"])
def test_missing_or_unknown_key_is_401(dev, key):
    response = post(dev, payload(1, [catch(1)]), key=key)
    assert response.status_code == 401
    assert response.json()["code"] == "device_key_invalid"


def test_key_of_another_device_is_403_mismatch(dev):
    response = post(dev, payload(1, [catch(1)]), key="trp-demo-key-sim02")
    assert response.status_code == 403
    assert response.json()["code"] == "device_mismatch"


def test_inactive_device_is_403(dev, engine):
    with sessionmaker(bind=engine)() as session, session.begin():
        session.execute(update(Device).where(Device.device_uid == "TRP-D01").values(is_active=False))
    response = post(dev, payload(1, [catch(1)]))
    assert response.status_code == 403
    assert response.json()["code"] == "device_inactive"
    assert message_count(engine) == 0


@pytest.mark.parametrize(
    ("change", "field"),
    [
        (lambda p: p.pop("seq"), "seq"),
        (lambda p: p.update(extra=1), "extra"),
        (lambda p: p.update(schema=2), "schema"),
        (lambda p: p.update(seq="5"), "seq"),
        (lambda p: p.update(device_id="d01"), "device_id"),
        (lambda p: p.update(sent_at="2026-12-16T09:12:30", time_ok=True), "sent_at"),
        (lambda p: p.update(via="bluetooth"), "via"),
        (lambda p: p.update(rssi=10), "rssi"),
        (lambda p: p.update(readings=[]), "readings"),
        (lambda p: p["readings"][0].update(value=-1), "readings[0].value"),
        (lambda p: p["readings"][0].update(kind="temperature"), "readings[0].kind"),
        (lambda p: p["readings"][0].update(sensor="IR1"), "readings[0].sensor"),
    ],
)
def test_schema_violations_are_422_before_the_key_is_checked(dev, engine, change, field):
    body = payload(1, [catch(1)])
    change(body)
    response = post(dev, body, key=None)  # schema first: no key and still 422
    assert response.status_code == 422
    problem = response.json()
    assert problem["code"] == "validation_error"
    assert field in [e["field"] for e in problem["errors"]]
    assert message_count(engine) == 0


@pytest.mark.parametrize("body", [[1, 2], "teks", None], ids=["array", "string", "null"])
def test_non_object_body_is_422(dev, body):
    response = post(dev, body)
    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"


def test_contract_example_payload_is_accepted(dev):
    body = payload(1532, [catch(57), {"sensor": "btn1", "kind": "rain_tips_total", "value": 12}], time_ok=False)
    body["readings"].append({"sensor": "us1", "kind": "water_distance_cm", "value": 43.5})
    response = post(dev, body)
    assert response.status_code == 200
    assert response.json() == {
        "accepted": True,
        "duplicate": False,
        "next_interval_s": 5,  # demo_mode, TRP-D01 has no interval of its own (04 §3b)
        "server_time": "2026-12-16T01:55:10Z",
    }


# ---------- normalisation (02 §6 steps 2–7, K29) ----------


def test_duplicate_seq_answers_duplicate_and_stores_nothing(dev, engine):
    assert post(dev, payload(7, [catch(57)])).json()["duplicate"] is False
    before = readings(engine)
    second = post(dev, payload(7, [catch(99)]))
    assert second.status_code == 200
    assert second.json()["duplicate"] is True
    assert readings(engine) == before
    assert message_count(engine) == 1


def test_first_message_of_a_mapping_is_the_baseline(dev, engine):
    post(dev, payload(1, [catch(57)]))  # old total in the board's NVS
    post(dev, payload(2, [catch(60)]))
    rows = live(engine)
    assert [(r["raw_value"], r["value"], r["counter_reset"]) for r in rows] == [
        (Decimal(57), Decimal(0), False),
        (Decimal(60), Decimal(3), False),
    ]
    assert rows[0]["device_sensor_id"] == "5d000000-0000-4000-8000-000000000201"  # live mapping, not history
    assert catch_this_week(engine, dev.clock.now)["S1"] == 3  # history of S1 this week is 0


def test_total_going_down_is_a_counter_reset(dev, engine):
    post(dev, payload(1, [catch(60)]))
    post(dev, payload(2, [catch(2)]))
    last = live(engine)[-1]
    assert (last["value"], last["counter_reset"]) == (Decimal(2), True)


def test_lower_seq_that_is_not_a_duplicate_is_kept_raw_without_delta(dev, engine):
    post(dev, payload(10, [catch(5)]))
    post(dev, payload(12, [catch(7)]))
    response = post(dev, payload(11, [catch(6)]))
    assert response.json()["duplicate"] is False
    assert message_count(engine) == 3  # raw message kept
    assert [r["seq"] for r in live(engine)] == [10, 12]  # no delta from the late one
    assert device(engine).last_seq == 12
    post(dev, payload(13, [catch(9)]))
    assert live(engine)[-1]["value"] == 2  # still compared with seq 12


def test_item_without_mapping_is_stored_raw_only(dev, engine):
    body = payload(1, [catch(4, sensor="ir9"), catch(4)])
    assert post(dev, body).status_code == 200
    rows = [r for r in readings(engine) if r["device_uid"] == "TRP-D01"]
    assert [r["monitoring_point_code"] for r in rows] == ["S1"]
    with sessionmaker(bind=engine)() as session:
        raw = session.scalar(select(IngestMessage.raw_payload).join(Device).where(Device.device_uid == "TRP-D01"))
    assert raw == body


def test_effective_time_is_sent_at_only_when_time_ok(dev, engine):
    sent = "2026-12-16T09:00:00+07:00"
    post(dev, payload(1, [catch(1)], sent_at=sent, time_ok=False))
    post(dev, payload(2, [catch(2)], sent_at=sent, time_ok=True))
    first, second = live(engine)
    assert first["measured_at"] == dev.clock.now  # receive time
    assert second["measured_at"].isoformat() == "2026-12-16T02:00:00+00:00"


def test_rain_and_peat_are_converted(dev, engine):
    post(dev, payload(1, [{"sensor": "btn1", "kind": "rain_tips_total", "value": 3}]))
    post(dev, payload(2, [{"sensor": "btn1", "kind": "rain_tips_total", "value": 8}]))
    post(dev, payload(3, [{"sensor": "us1", "kind": "water_distance_cm", "value": 60.5}]))
    assert [r["value"] for r in live(engine, "H1")] == [Decimal(0), Decimal("1.0")]  # 5 tips × 0.2 mm
    assert [r["value"] for r in live(engine, "G1")] == [Decimal("35.5")]  # 60.5 − offset 25


def test_device_last_seen_and_last_seq_are_updated(dev, engine):
    assert device(engine).last_seen_at is None
    post(dev, payload(41, [catch(1)]))
    d = device(engine)
    assert (d.last_seen_at, d.last_seq) == (dev.clock.now, 41)


def test_rule_hook_gets_affected_points_in_the_same_transaction(dev, engine, monkeypatch):
    calls = []

    def hook(session, *, cooperative_id, monitoring_point_ids, readings, now):
        stored = session.scalar(
            select(func.count())
            .select_from(IngestMessage)
            .join(Device)
            .where(Device.device_uid == "TRP-D01", IngestMessage.seq == 5)
        )
        calls.append((str(cooperative_id), [str(p) for p in monitoring_point_ids], len(readings), now, stored))

    monkeypatch.setattr(evaluation, "on_readings_stored", hook)
    body = payload(5, [catch(1), {"sensor": "us1", "kind": "water_distance_cm", "value": 50}, catch(2)])
    post(dev, body)
    assert calls == [
        (
            "c0000000-0000-4000-8000-000000000001",
            ["50000000-0000-4000-8000-000000000001", "50000000-0000-4000-8000-000000000021"],
            3,
            dev.clock.now,
            1,  # the hook runs inside the ingest transaction: the new message is already visible
        )
    ]


def test_rule_hook_failure_rolls_back_the_whole_message(dev, engine, monkeypatch):
    def boom(*_, **__):
        raise RuntimeError("rule failed")

    monkeypatch.setattr(evaluation, "on_readings_stored", boom)
    response = dev.post(URL, json=payload(1, [catch(1)]), headers={"X-Device-Key": D01_KEY})
    assert response.status_code == 500
    assert message_count(engine) == 0
    assert device(engine).last_seq is None
