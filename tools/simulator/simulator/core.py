"""Device simulator for TRP-SIM-02..04 (docs/02-payload-perangkat.md §3–§5, fixtures/README.md §4).

Standard library only at runtime. Each simulated board carries one `ir1` sentinel whose `catch_total` stays
fixed, so after a demo reset the first send becomes the new mapping's starting point (K29) and the fixture's
week totals (S2 9, S3 10, S4 9) never change.
"""

from __future__ import annotations

import contextlib
import heapq
import json
import logging
import random
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

log = logging.getLogger("simulator")

DEFAULT_INGEST_URL = "http://caddy/api/v1/ingest"
DEFAULT_DEVICES = "TRP-SIM-02:trp-demo-key-sim02,TRP-SIM-03:trp-demo-key-sim03,TRP-SIM-04:trp-demo-key-sim04"
DEFAULT_MAX_INTERVAL_S = 30
RETRY_S = 5.0
HTTP_TIMEOUT_S = 10.0
START_JITTER_S = 3.0
CATCH_TOTAL = 0  # fixed: no extra catch (fixtures/README.md §4)

# TRP-D01 is the physical board (fixed rule 4, K9); TRP-SIM-01 belongs to the server (history and injected input).
FORBIDDEN_DEVICES = frozenset({"TRP-D01", "TRP-SIM-01"})


class ConfigError(Exception):
    """Invalid SIM_* configuration; the process refuses to start."""


@dataclass(frozen=True)
class Config:
    ingest_url: str
    devices: tuple[tuple[str, str], ...]  # (device_id, device key)
    max_interval_s: float

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> Config:
        url = env.get("SIM_INGEST_URL") or DEFAULT_INGEST_URL
        devices = parse_devices(env.get("SIM_DEVICES") or DEFAULT_DEVICES)
        raw_max = env.get("SIM_MAX_INTERVAL_S") or str(DEFAULT_MAX_INTERVAL_S)
        try:
            max_interval = float(raw_max)
        except ValueError as exc:
            raise ConfigError(f"SIM_MAX_INTERVAL_S is not a number: {raw_max!r}") from exc
        if max_interval <= 0:
            raise ConfigError("SIM_MAX_INTERVAL_S must be greater than 0")
        return cls(ingest_url=url, devices=devices, max_interval_s=max_interval)


def parse_devices(raw: str) -> tuple[tuple[str, str], ...]:
    """`ID:key,ID:key` -> ((ID, key), ...). Refuses the physical board and the server-side simulated device."""
    devices: list[tuple[str, str]] = []
    for item in raw.split(","):
        item = item.strip()
        if not item:
            continue
        device_id, sep, key = item.partition(":")
        device_id, key = device_id.strip(), key.strip()
        if not sep or not device_id or not key:
            # Never echo the item: it may hold a key.
            raise ConfigError(f"SIM_DEVICES item {len(devices) + 1} must be DEVICE_ID:KEY")
        if device_id in FORBIDDEN_DEVICES:
            raise ConfigError(
                f"refusing to simulate {device_id}: TRP-D01 is the physical board and TRP-SIM-01 belongs to the server"
            )
        if any(device_id == d for d, _ in devices):
            raise ConfigError(f"SIM_DEVICES lists {device_id} twice")
        devices.append((device_id, key))
    if not devices:
        raise ConfigError("SIM_DEVICES is empty")
    return tuple(devices)


@dataclass
class SimDevice:
    device_id: str
    key: str = field(repr=False)  # never logged
    clock: Callable[[], float] = time.time
    last_seq: int = -1

    def next_seq(self) -> int:
        """Epoch seconds, but always above the previous one (two sends in one second, clock stepping back)."""
        self.last_seq = max(int(self.clock()), self.last_seq + 1)
        return self.last_seq

    def build_payload(self) -> dict[str, Any]:
        """Exactly 02 §3–§4: one `ir1` catch_total reading, Wi-Fi path, no gateway/rssi/battery."""
        return {
            "schema": 1,
            "device_id": self.device_id,
            "seq": self.next_seq(),
            "sent_at": datetime.fromtimestamp(self.clock(), UTC).isoformat(timespec="seconds"),
            "time_ok": True,
            "via": "wifi",
            "gateway_id": None,
            "rssi": None,
            "battery_mv": None,
            "readings": [{"sensor": "ir1", "kind": "catch_total", "value": CATCH_TOTAL}],
        }


def interval_from_response(body: Any, max_interval_s: float) -> float | None:
    """`next_interval_s` from a 200 body, capped at `max_interval_s` (outside demo_mode the server says 86400)."""
    if not isinstance(body, dict):
        return None
    value = body.get("next_interval_s")
    if isinstance(value, bool) or not isinstance(value, int | float) or value <= 0:
        return None
    return float(min(value, max_interval_s))


def _short(text: str, limit: int = 300) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit] + "…"


@dataclass
class Sender:
    """Sends one payload per call and returns how long to wait before that device's next send."""

    ingest_url: str
    max_interval_s: float
    retry_s: float = RETRY_S
    timeout_s: float = HTTP_TIMEOUT_S

    def send(self, device: SimDevice) -> float:
        payload = device.build_payload()
        seq = payload["seq"]
        request = urllib.request.Request(
            self.ingest_url,
            data=json.dumps(payload).encode(),
            method="POST",
            headers={"Content-Type": "application/json", "X-Device-Key": device.key},
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_s) as response:
                status = response.status
                raw = response.read()
        except urllib.error.HTTPError as exc:
            detail = ""
            with contextlib.suppress(Exception):  # the body is only for the log line
                detail = exc.read().decode("utf-8", "replace")
            if exc.code == 422:
                # Our payload is wrong: tests must prevent this, but never stop sending.
                log.error(
                    "device_id=%s seq=%s status=422 payload rejected, retry in %ss: %s",
                    device.device_id,
                    seq,
                    self.retry_s,
                    _short(detail),
                )
            else:
                # 401/403 while the DB is not seeded or is being reset, 5xx while the api restarts.
                log.warning(
                    "device_id=%s seq=%s status=%s retry in %ss: %s",
                    device.device_id,
                    seq,
                    exc.code,
                    self.retry_s,
                    _short(detail, 120),
                )
            return self.retry_s
        except (OSError, ValueError) as exc:  # URLError, timeouts, refused connections, bad URL
            log.warning(
                "device_id=%s seq=%s status=network_error retry in %ss: %s",
                device.device_id,
                seq,
                self.retry_s,
                _short(str(exc), 120),
            )
            return self.retry_s

        try:
            body = json.loads(raw)
        except ValueError:
            body = None
        interval = interval_from_response(body, self.max_interval_s)
        if interval is None:
            log.warning(
                "device_id=%s seq=%s status=%s next_interval_s=missing retry in %ss",
                device.device_id,
                seq,
                status,
                self.retry_s,
            )
            return self.retry_s
        log.info(
            "device_id=%s seq=%s status=%s duplicate=%s next_interval_s=%s wait_s=%g",
            device.device_id,
            seq,
            status,
            str(body.get("duplicate", False)).lower(),
            body.get("next_interval_s"),
            interval,
        )
        return interval


def run(
    devices: list[SimDevice],
    sender: Sender,
    stop: threading.Event,
    *,
    jitter_s: float = START_JITTER_S,
    monotonic: Callable[[], float] = time.monotonic,
    rng: random.Random | None = None,
) -> None:
    """One process, one loop: each device keeps its own schedule. Returns only when `stop` is set."""
    rng = rng or random.Random()
    now = monotonic()
    # Small random start delay so the three boards do not send in lockstep.
    queue = [(now + rng.uniform(0, jitter_s), i) for i in range(len(devices))]
    heapq.heapify(queue)
    while not stop.is_set():
        due, i = queue[0]
        wait = due - monotonic()
        if wait > 0 and stop.wait(wait):
            break
        heapq.heappop(queue)
        try:
            delay = sender.send(devices[i])
        except Exception:  # a bug in one send must not end the simulator
            log.exception("device_id=%s unexpected error, retry in %ss", devices[i].device_id, sender.retry_s)
            delay = sender.retry_s
        heapq.heappush(queue, (monotonic() + delay, i))
