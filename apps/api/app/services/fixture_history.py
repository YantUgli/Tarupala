"""Fixture `history` -> device payloads (fixtures/README.md §3), resolved for load time T. Pure.

Own implementation of `fixtures_resolver.Resolver.expand_history`; tests check both give the same payloads.
"""

from datetime import UTC, datetime
from typing import Any

from app.services.fixture_time import FixtureClock


def _iso(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_history_messages(data: dict[str, Any], now: datetime) -> list[dict[str, Any]]:
    """Payloads (02 shape) of the history replay, time ordered, `seq` from 1 per device, `time_ok` true."""
    clock = FixtureClock(now, data["cooperative"]["timezone"])
    points = {p["code"]: p for p in data["monitoring_points"]}
    mapping = {m["point"]: m for m in data["device_sensors"]["history"]}
    history = data["history"]
    start = clock.at(history["start"]["$at"])

    # (time, device, sensor, kind, value, mode): mode baseline = total 0, add = counter increment, abs = raw value
    events: list[tuple[datetime, str, str, str, float | int, str]] = []
    for m in mapping.values():
        if m["reading_kind"] in ("catch_total", "rain_tips_total"):
            events.append((start, m["device_uid"], m["sensor_key"], m["reading_kind"], 0, "baseline"))

    catch = history["catch_weekly"]
    for week in catch["weeks"]:
        at = clock.at(week["at"]) if week.get("at") else clock.at({"week": week["week"], **catch["message_at"]})
        for code, added in zip(catch["points"], week["values"], strict=True):
            m = mapping[code]
            events.append((at, m["device_uid"], m["sensor_key"], "catch_total", added, "add"))

    rain = history["rain_daily"]
    mm_per_tip = points[rain["point"]]["mm_per_tip"]
    m = mapping[rain["point"]]
    for day in rain["days"]:
        tips = round(day["mm"] / mm_per_tip)
        if abs(tips * mm_per_tip - day["mm"]) >= 1e-9:
            raise ValueError(f"rain {day['mm']} mm is not a multiple of {mm_per_tip}")
        at = clock.at({"days_ago": day["days_ago"], "time": rain["message_time"]})
        events.append((at, m["device_uid"], m["sensor_key"], "rain_tips_total", tips, "add"))

    peat = history["peat"]
    offset = points[peat["point"]]["sensor_offset_cm"]
    m = mapping[peat["point"]]
    for reading in peat["readings"]:
        at = clock.at({"hours_ago": reading["hours_ago"]})
        events.append(
            (at, m["device_uid"], m["sensor_key"], "water_distance_cm", round(reading["depth_cm"] + offset, 3), "abs")
        )

    events.sort(key=lambda e: (e[0], e[1], e[2]))
    totals: dict[tuple[str, str], float | int] = {}
    seqs: dict[str, int] = {}
    messages = []
    for at, device, sensor, kind, value, mode in events:
        if mode == "add":
            totals[(device, sensor)] += value
            raw = totals[(device, sensor)]
        elif mode == "baseline":
            totals[(device, sensor)] = value
            raw = value
        else:
            raw = value
        seqs[device] = seqs.get(device, 0) + 1
        messages.append(
            {
                "schema": 1,
                "device_id": device,
                "seq": seqs[device],
                "sent_at": _iso(at),
                "time_ok": True,
                "via": "wifi",
                "gateway_id": None,
                "rssi": None,
                "battery_mv": None,
                "readings": [{"sensor": sensor, "kind": kind, "value": raw}],
            }
        )
    return messages
