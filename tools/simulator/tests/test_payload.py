import json
from datetime import datetime
from pathlib import Path

import jsonschema
import pytest

from simulator.core import SimDevice

SCHEMA = json.loads((Path(__file__).resolve().parents[3] / "contracts" / "device-payload.schema.json").read_text())


class FakeClock:
    def __init__(self, t: float) -> None:
        self.t = t

    def __call__(self) -> float:
        return self.t


@pytest.mark.parametrize("device_id", ["TRP-SIM-02", "TRP-SIM-03", "TRP-SIM-04"])
def test_payload_is_valid_against_device_schema(device_id: str) -> None:
    payload = SimDevice(device_id, "k").build_payload()
    jsonschema.Draft202012Validator(SCHEMA, format_checker=jsonschema.Draft202012Validator.FORMAT_CHECKER).validate(
        payload
    )


def test_payload_fields_match_02() -> None:
    clock = FakeClock(1_797_000_000.4)
    payload = SimDevice("TRP-SIM-03", "secret", clock=clock).build_payload()
    assert payload["schema"] == 1
    assert payload["seq"] == 1_797_000_000
    assert payload["time_ok"] is True
    assert payload["via"] == "wifi"
    assert payload["gateway_id"] is None and payload["rssi"] is None and payload["battery_mv"] is None
    assert payload["readings"] == [{"sensor": "ir1", "kind": "catch_total", "value": 0}]
    sent_at = datetime.fromisoformat(payload["sent_at"])
    assert sent_at.utcoffset() is not None  # zone included
    assert sent_at.timestamp() == 1_797_000_000
    assert "secret" not in json.dumps(payload)


def test_catch_total_stays_fixed() -> None:
    device = SimDevice("TRP-SIM-02", "k")
    values = {device.build_payload()["readings"][0]["value"] for _ in range(5)}
    assert values == {0}


def test_seq_rises_within_the_same_second() -> None:
    clock = FakeClock(1_797_000_000.1)
    device = SimDevice("TRP-SIM-02", "k", clock=clock)
    seqs = [device.build_payload()["seq"] for _ in range(3)]
    assert seqs == [1_797_000_000, 1_797_000_001, 1_797_000_002]
    clock.t = 1_797_000_000.9  # still the same second
    assert device.build_payload()["seq"] == 1_797_000_003


def test_seq_rises_when_clock_steps_back() -> None:
    clock = FakeClock(1_797_000_100)
    device = SimDevice("TRP-SIM-02", "k", clock=clock)
    first = device.build_payload()["seq"]
    clock.t = 1_797_000_050
    assert device.build_payload()["seq"] == first + 1


def test_seq_follows_epoch_again_after_a_gap() -> None:
    clock = FakeClock(1_797_000_000)
    device = SimDevice("TRP-SIM-02", "k", clock=clock)
    device.build_payload()
    clock.t = 1_797_000_005
    assert device.build_payload()["seq"] == 1_797_000_005


def test_seq_rises_after_restart() -> None:
    clock = FakeClock(1_797_000_000)
    before = SimDevice("TRP-SIM-02", "k", clock=clock)
    last = before.build_payload()["seq"]
    clock.t += 2  # process restarted (docker restart takes seconds); state lives only in the clock
    after = SimDevice("TRP-SIM-02", "k", clock=clock)
    assert after.build_payload()["seq"] > last
