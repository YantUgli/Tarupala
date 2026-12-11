import logging
import socket
import threading
import time

import pytest

from simulator.core import Sender, SimDevice, interval_from_response, run


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ({"next_interval_s": 5}, 5),
        ({"next_interval_s": 30}, 30),
        ({"next_interval_s": 86400}, 30),  # outside demo_mode: capped
        ({"next_interval_s": 2.5}, 2.5),
        ({"next_interval_s": 0}, None),
        ({"next_interval_s": True}, None),
        ({"next_interval_s": "5"}, None),
        ({}, None),
        (None, None),
    ],
)
def test_interval_follows_server_and_is_capped(body: object, expected: float | None) -> None:
    assert interval_from_response(body, 30) == expected


def test_send_posts_payload_and_uses_next_interval(fake_ingest, caplog: pytest.LogCaptureFixture) -> None:
    fake_ingest.replies = [(200, {"accepted": True, "duplicate": False, "next_interval_s": 86400})]
    sender = Sender(fake_ingest.url, max_interval_s=12)
    caplog.set_level(logging.INFO, logger="simulator")
    delay = sender.send(SimDevice("TRP-SIM-02", "trp-demo-key-sim02"))
    assert delay == 12
    request = fake_ingest.requests[0]
    assert request["path"] == "/api/v1/ingest"
    assert request["headers"]["X-Device-Key"] == "trp-demo-key-sim02"
    assert request["headers"]["Content-Type"] == "application/json"
    assert request["body"]["device_id"] == "TRP-SIM-02"
    line = caplog.messages[-1]
    assert "device_id=TRP-SIM-02" in line and f"seq={request['body']['seq']}" in line
    assert "status=200" in line and "next_interval_s=86400" in line
    assert "trp-demo-key-sim02" not in caplog.text


def test_demo_mode_switch_brings_fast_interval_back(fake_ingest) -> None:
    fake_ingest.replies = [(200, {"next_interval_s": 86400}), (200, {"next_interval_s": 5})]
    sender = Sender(fake_ingest.url, max_interval_s=30)
    device = SimDevice("TRP-SIM-02", "k")
    assert sender.send(device) == 30
    assert sender.send(device) == 5


@pytest.mark.parametrize("status", [401, 403, 422, 500, 502, 503])
def test_error_status_means_retry(fake_ingest, status: int, caplog: pytest.LogCaptureFixture) -> None:
    fake_ingest.replies = [(status, {"code": "x", "detail": "nope"})]
    sender = Sender(fake_ingest.url, max_interval_s=30, retry_s=5)
    caplog.set_level(logging.INFO, logger="simulator")
    assert sender.send(SimDevice("TRP-SIM-02", "secret-key")) == 5
    assert f"status={status}" in caplog.text
    assert "secret-key" not in caplog.text


def _closed_port_url() -> str:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    return f"http://127.0.0.1:{port}/api/v1/ingest"


def test_network_error_means_retry(caplog: pytest.LogCaptureFixture) -> None:
    sender = Sender(_closed_port_url(), max_interval_s=30, retry_s=5, timeout_s=1)
    caplog.set_level(logging.INFO, logger="simulator")
    assert sender.send(SimDevice("TRP-SIM-02", "k")) == 5
    assert "status=network_error" in caplog.text


def _run_in_thread(devices, sender) -> tuple[threading.Thread, threading.Event]:
    stop = threading.Event()
    thread = threading.Thread(target=run, args=(devices, sender, stop), kwargs={"jitter_s": 0.05}, daemon=True)
    thread.start()
    return thread, stop


def _wait_for(predicate, timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.01)
    return predicate()


def test_loop_keeps_going_through_401_and_5xx(fake_ingest) -> None:
    fake_ingest.replies = [
        (401, {"code": "device_key_invalid"}),
        (503, {}),
        (500, {}),
        (422, {"code": "validation_error"}),
        (200, {"next_interval_s": 0.05}),
    ]
    sender = Sender(fake_ingest.url, max_interval_s=30, retry_s=0.05)
    thread, stop = _run_in_thread([SimDevice("TRP-SIM-02", "k")], sender)
    try:
        assert _wait_for(lambda: fake_ingest.count() >= 7)  # through all errors and on past the first 200
        assert thread.is_alive()
        seqs = [r["body"]["seq"] for r in fake_ingest.requests]
        assert seqs == sorted(set(seqs))  # strictly rising across retries
    finally:
        stop.set()
        thread.join(2)
    assert not thread.is_alive()


def test_loop_survives_network_outage_then_reaches_server(fake_ingest) -> None:
    url = _closed_port_url()
    sender = Sender(url, max_interval_s=30, retry_s=0.05, timeout_s=0.5)
    thread, stop = _run_in_thread([SimDevice("TRP-SIM-02", "k")], sender)
    try:
        time.sleep(0.3)  # several refused connections
        assert thread.is_alive()
        sender.ingest_url = fake_ingest.url  # the network comes back
        assert fake_ingest.received.wait(3)
        assert thread.is_alive()
    finally:
        stop.set()
        thread.join(2)


def test_loop_sends_for_every_device(fake_ingest) -> None:
    fake_ingest.replies = [(200, {"next_interval_s": 0.05})]
    devices = [SimDevice(d, f"key-{d}") for d in ("TRP-SIM-02", "TRP-SIM-03", "TRP-SIM-04")]
    thread, stop = _run_in_thread(devices, Sender(fake_ingest.url, max_interval_s=30))
    try:
        assert _wait_for(
            lambda: {r["body"]["device_id"] for r in list(fake_ingest.requests)} == {d.device_id for d in devices}
        )
        for r in list(fake_ingest.requests):
            assert r["headers"]["X-Device-Key"] == f"key-{r['body']['device_id']}"
    finally:
        stop.set()
        thread.join(2)


def test_loop_waits_next_interval_between_sends(fake_ingest) -> None:
    fake_ingest.replies = [(200, {"next_interval_s": 0.4})]
    thread, stop = _run_in_thread([SimDevice("TRP-SIM-02", "k")], Sender(fake_ingest.url, max_interval_s=30))
    try:
        assert fake_ingest.received.wait(2)
        time.sleep(0.2)
        assert fake_ingest.count() == 1  # still waiting the 0.4 s the server asked for
        assert _wait_for(lambda: fake_ingest.count() >= 2, timeout=2)
    finally:
        stop.set()
        thread.join(2)


def test_loop_interval_is_capped_by_max(fake_ingest) -> None:
    fake_ingest.replies = [(200, {"next_interval_s": 86400})]
    thread, stop = _run_in_thread([SimDevice("TRP-SIM-02", "k")], Sender(fake_ingest.url, max_interval_s=0.1))
    try:
        assert _wait_for(lambda: fake_ingest.count() >= 3, timeout=3)
    finally:
        stop.set()
        thread.join(2)
