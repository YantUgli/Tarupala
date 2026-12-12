"""Skrip gladi mode cadangan Tarupala (tanpa papan fisik TRP-D01).

Menjalankan 6 langkah peragaan lewat API di belakang Caddy memakai
perangkat simulasi TRP-SIM-01 dan input tiruan, hanya dengan pustaka standar.
"""

from __future__ import annotations

import argparse
import datetime as dt
import http.cookiejar
import json
import sys
import time
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass, field
from typing import Any

COOP_ID = "c0000000-0000-4000-8000-000000000001"
BLOCK_B3_ID = "b0000000-0000-4000-8000-000000000003"

POINT_S1_ID = "50000000-0000-4000-8000-000000000001"
POINT_H1_ID = "50000000-0000-4000-8000-000000000011"
POINT_G1_ID = "50000000-0000-4000-8000-000000000021"

DEVICE_SIM_01_ID = "d0000000-0000-4000-8000-000000000010"

USERS = {
    "admin": ("+6281200000001", "admin-peragaan"),
    "manager": ("+6281200000002", "pengurus-peragaan"),
    "field_officer": ("+6281200000004", "petugas-peragaan"),
}

WIB = dt.timezone(dt.timedelta(hours=7))


class ApiError(RuntimeError):
    """Galat HTTP dari API Tarupala."""

    def __init__(self, status: int, url: str, body: str) -> None:
        super().__init__(f"HTTP {status} {url}: {body}")
        self.status = status
        self.url = url
        self.body = body


class ApiClient:
    """Klien HTTP sederhana dengan cookie sesi tersendiri."""

    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.cookies = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.cookies))

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
        url = f"{self.base_url}{path}"
        data = None
        headers = {"Accept": "application/json"}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with self.opener.open(req, timeout=15) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise ApiError(exc.code, url, body) from exc

    def login(self, phone_e164: str, password: str) -> dict[str, Any]:
        return self.request(
            "POST",
            "/auth/login",
            {"phone_e164": phone_e164, "password": password},
        )


@dataclass
class StepOutcome:
    name: str
    ok: bool
    elapsed_s: float
    detail: str
    notes: list[str] = field(default_factory=list)


def _find_point(overview: dict[str, Any], code: str) -> dict[str, Any]:
    for pt in overview.get("points", []):
        if pt.get("code") == code:
            return pt
    raise AssertionError(f"Titik pantau {code} tidak ditemukan di overview")


def _print_info_notes(overview: dict[str, Any]) -> list[str]:
    notes: list[str] = []
    for alert in overview.get("open_alerts", {}).get("items", []):
        if alert.get("level") == "info":
            notes.append(f"[info] {alert.get('type')}: {alert.get('title')}")
    return notes


def _run_step(name: str, fn: Any) -> StepOutcome:
    t0 = time.monotonic()
    try:
        detail, notes = fn()
        return StepOutcome(
            name=name,
            ok=True,
            elapsed_s=time.monotonic() - t0,
            detail=detail,
            notes=notes,
        )
    except Exception as exc:
        return StepOutcome(
            name=name,
            ok=False,
            elapsed_s=time.monotonic() - t0,
            detail=str(exc),
        )


def run_round(
    base_url: str,
    round_num: int,
    naik_merah: bool,
    wait_devices_s: int,
) -> tuple[bool, float]:
    print(f"\n=== PUTARAN {round_num} ===")
    round_t0 = time.monotonic()

    admin = ApiClient(base_url)
    manager = ApiClient(base_url)
    officer = ApiClient(base_url)

    state: dict[str, Any] = {}

    def step_prep() -> tuple[str, list[str]]:
        admin.login(*USERS["admin"])
        reset_res = admin.request("POST", f"/cooperatives/{COOP_ID}/demo/reset", {})

        deadline = time.monotonic() + wait_devices_s
        expected = {"TRP-SIM-02", "TRP-SIM-03", "TRP-SIM-04"}
        online_uids: set[str] = set()
        while time.monotonic() < deadline:
            devs = admin.request("GET", f"/cooperatives/{COOP_ID}/devices")
            online_uids = {
                d["device_uid"]
                for d in devs.get("items", [])
                if d["device_uid"] in expected and not d.get("is_offline", True) and d.get("last_seen_at") is not None
            }
            if online_uids == expected:
                break
            time.sleep(1.0)
        if online_uids != expected:
            missing = sorted(expected - online_uids)
            raise AssertionError(f"Simulator {missing} belum online dalam {wait_devices_s} dtk")

        for point_id, sensor_key in (
            (POINT_S1_ID, "ir1"),
            (POINT_H1_ID, "btn1"),
            (POINT_G1_ID, "us1"),
        ):
            admin.request(
                "PUT",
                f"/cooperatives/{COOP_ID}/monitoring-points/{point_id}/source",
                {"device_id": DEVICE_SIM_01_ID, "sensor_key": sensor_key},
            )

        return (
            f"reset_at={reset_res.get('reset_at')}, S2-S4 online, S1/H1/G1 dipindah ke TRP-SIM-01",
            [],
        )

    def step_1_baseline() -> tuple[str, list[str]]:
        manager.login(*USERS["manager"])
        ov = manager.request("GET", f"/cooperatives/{COOP_ID}/overview")
        s1 = _find_point(ov, "S1")
        s2 = _find_point(ov, "S2")
        s3 = _find_point(ov, "S3")
        s4 = _find_point(ov, "S4")

        s1_val = (s1.get("catch") or {}).get("week_to_date")
        s2_val = (s2.get("catch") or {}).get("week_to_date")
        s3_val = (s3.get("catch") or {}).get("week_to_date")
        s4_val = (s4.get("catch") or {}).get("week_to_date")

        if s1_val != 0 or not s1.get("is_simulated"):
            raise AssertionError(f"S1 harus 0 & simulasi, terbaca val={s1_val}, sim={s1.get('is_simulated')}")
        if (s2_val, s3_val, s4_val) != (9, 10, 9):
            raise AssertionError(f"S2/S3/S4 harus 9/10/9, terbaca {s2_val}/{s3_val}/{s4_val}")

        open_catch_yellow = [a for a in ov.get("open_alerts", {}).get("items", []) if a.get("type") == "catch_yellow"]
        if open_catch_yellow:
            raise AssertionError(f"Seharusnya belum ada catch_yellow terbuka, ditemukan {len(open_catch_yellow)}")

        h1 = _find_point(ov, "H1")
        state["rain_today_before"] = (h1.get("rain") or {}).get("today_mm", 0.0)
        state["rain_week_before"] = (h1.get("rain") or {}).get("week_to_date_mm", 0.0)

        avg = ov.get("catch", {}).get("avg_per_trap")
        return (
            f"S1=0 (simulasi), S2/S3/S4=9/10/9, avg={avg}, catch_yellow=0",
            _print_info_notes(ov),
        )

    def step_2_catch() -> tuple[str, list[str]]:
        for _ in range(13):
            admin.request(
                "POST",
                f"/cooperatives/{COOP_ID}/demo/inject",
                {"monitoring_point_id": POINT_S1_ID, "kind": "catch", "count": 1},
            )

        ov = manager.request("GET", f"/cooperatives/{COOP_ID}/overview")
        s1 = _find_point(ov, "S1")
        s1_val = (s1.get("catch") or {}).get("week_to_date")
        avg = ov.get("catch", {}).get("avg_per_trap")
        if s1_val != 13:
            raise AssertionError(f"S1 harus 13, terbaca {s1_val}")
        if avg is None or abs(avg - 10.25) > 1e-6:
            raise AssertionError(f"avg_per_trap harus 10.25, terbaca {avg}")

        catch_alerts = [
            a
            for a in ov.get("open_alerts", {}).get("items", [])
            if a.get("type") == "catch_yellow" and a.get("level") == "yellow"
        ]
        if len(catch_alerts) != 1:
            raise AssertionError(f"Harus ada tepat 1 Kuning tangkapan, terbaca {len(catch_alerts)}")
        alert = catch_alerts[0]
        if not alert.get("involves_simulated"):
            raise AssertionError("involves_simulated harus true pada catch_yellow")

        detail = manager.request("GET", f"/cooperatives/{COOP_ID}/alerts/{alert['id']}")
        top_point = (detail.get("evidence") or {}).get("top_point")
        if top_point != "S1":
            raise AssertionError(f"top_point harus S1, terbaca {top_point}")

        notifs = [
            n
            for n in ov.get("latest_notifications", [])
            if n.get("alert_id") == alert["id"]
            and "simulasi" in (n.get("rendered_text") or "").lower()
            and "sumber" in (n.get("rendered_text") or "").lower()
        ]
        if not notifs:
            raise AssertionError("latest_notifications tidak memuat pesan catch_yellow dengan teks sumber simulasi")

        return (
            f"S1=13, avg={avg}, top_point={top_point}, involves_simulated=True, pesan={notifs[0].get('template_name')}",
            _print_info_notes(ov),
        )

    def step_3_census() -> tuple[str, list[str]]:
        officer.login(*USERS["field_officer"])
        now_utc = dt.datetime.now(dt.UTC)
        today_wib = now_utc.astimezone(WIB).date().isoformat()
        survey_id = str(uuid.uuid4())
        survey = officer.request(
            "POST",
            f"/cooperatives/{COOP_ID}/census-surveys",
            {
                "id": survey_id,
                "block_id": BLOCK_B3_ID,
                "surveyed_at": today_wib,
                "palms_observed": 136,
                "palms_attacked": 6,
                "area_observed_ha": 1,
                "fronds_observed": 1360,
                "fronds_damaged": 0,
                "notes": "Isian gladi mode cadangan langkah 3",
                "client_created_at": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
        )
        state["survey_id"] = survey_id
        attacked_per_ha = survey.get("attacked_palms_per_ha")
        if attacked_per_ha is None or abs(attacked_per_ha - 6.0) > 1e-6:
            raise AssertionError(f"attacked_palms_per_ha harus 6.0, terbaca {attacked_per_ha}")

        ov = manager.request("GET", f"/cooperatives/{COOP_ID}/overview")
        census_alerts = [
            a
            for a in ov.get("open_alerts", {}).get("items", [])
            if a.get("type") == "census_red" and a.get("level") == "red" and a.get("block_code") == "B3"
        ]
        if not census_alerts:
            raise AssertionError("Merah sensus B3 tidak muncul di open_alerts")
        if census_alerts[0].get("involves_simulated"):
            raise AssertionError("Merah sensus tidak boleh berlabel simulasi")

        non_info_ids = {a["id"] for a in ov.get("open_alerts", {}).get("items", []) if a.get("level") != "info"}
        state["non_info_alert_ids_before_rain"] = non_info_ids

        return (
            f"B3 attacked_palms_per_ha={attacked_per_ha:.1f}, Merah sensus aktif, involves_simulated=False",
            _print_info_notes(ov),
        )

    def step_4_rain() -> tuple[str, list[str]]:
        before_today = state["rain_today_before"]
        before_week = state["rain_week_before"]
        before_alerts = state["non_info_alert_ids_before_rain"]

        for _ in range(5):
            admin.request(
                "POST",
                f"/cooperatives/{COOP_ID}/demo/inject",
                {"monitoring_point_id": POINT_H1_ID, "kind": "rain_tip", "count": 1},
            )

        ov = manager.request("GET", f"/cooperatives/{COOP_ID}/overview")
        h1 = _find_point(ov, "H1")
        after_today = (h1.get("rain") or {}).get("today_mm", 0.0)
        after_week = (h1.get("rain") or {}).get("week_to_date_mm", 0.0)

        delta_today = after_today - before_today
        delta_week = after_week - before_week
        if abs(delta_today - 1.0) > 1e-6 or abs(delta_week - 1.0) > 1e-6:
            raise AssertionError(
                f"Hujan H1 harus naik +1.0 mm, terbaca hari_ini=+{delta_today:.2f}, minggu=+{delta_week:.2f}"
            )

        after_alerts = {a["id"] for a in ov.get("open_alerts", {}).get("items", []) if a.get("level") != "info"}
        if after_alerts != before_alerts:
            raise AssertionError(
                f"Tidak boleh ada peringatan baru saat hujan, perubahan: {after_alerts ^ before_alerts}"
            )

        return (
            f"H1 naik +1.0 mm (hari_ini={after_today:.1f} mm, minggu={after_week:.1f} mm), tidak ada peringatan baru",
            _print_info_notes(ov),
        )

    def step_5_peat() -> tuple[str, list[str]]:
        for depth in (36, 37):
            admin.request(
                "POST",
                f"/cooperatives/{COOP_ID}/demo/inject",
                {
                    "monitoring_point_id": POINT_G1_ID,
                    "kind": "water_depth",
                    "depth_cm": depth,
                },
            )

        ov = manager.request("GET", f"/cooperatives/{COOP_ID}/overview")
        peat_alerts = [
            a
            for a in ov.get("open_alerts", {}).get("items", [])
            if a.get("type") == "peat_water_low" and a.get("monitoring_point_code") == "G1"
        ]
        if not peat_alerts:
            raise AssertionError("Peringatan gambut G1 tidak muncul setelah 36 & 37 cm")
        peat_alert = peat_alerts[0]
        if peat_alert.get("level") != "yellow" or not peat_alert.get("involves_simulated"):
            raise AssertionError(
                f"Gambut harus yellow & simulasi, terbaca level={peat_alert.get('level')}, "
                f"sim={peat_alert.get('involves_simulated')}"
            )

        expected_level = "yellow"
        msg = "G1=37 cm -> Kuning gambut (simulasi)"

        if naik_merah:
            before_notif_ids = {n["id"] for n in ov.get("latest_notifications", [])}
            for depth in (42, 42):
                admin.request(
                    "POST",
                    f"/cooperatives/{COOP_ID}/demo/inject",
                    {
                        "monitoring_point_id": POINT_G1_ID,
                        "kind": "water_depth",
                        "depth_cm": depth,
                    },
                )
            ov2 = manager.request("GET", f"/cooperatives/{COOP_ID}/overview")
            peat_alerts2 = [a for a in ov2.get("open_alerts", {}).get("items", []) if a.get("id") == peat_alert["id"]]
            if not peat_alerts2 or peat_alerts2[0].get("level") != "red":
                raise AssertionError("Peringatan gambut gagal naik tingkat ke Merah")
            new_peat_notifs = [
                n
                for n in ov2.get("latest_notifications", [])
                if n["id"] not in before_notif_ids and n.get("alert_id") == peat_alert["id"]
            ]
            if not new_peat_notifs:
                raise AssertionError("Kenaikan gambut ke Merah tidak menghasilkan pesan baru di latest_notifications")
            expected_level = "red"
            msg = "G1=36,37 -> Kuning lalu 42,42 -> Merah gambut + pesan baru (simulasi)"
            ov = ov2

        state["expected_peat_level"] = expected_level
        return msg, _print_info_notes(ov)

    def step_6_report() -> tuple[str, list[str]]:
        period = dt.datetime.now(WIB).strftime("%Y-%m")
        report = manager.request("GET", f"/cooperatives/{COOP_ID}/reports/monthly/{period}")

        alerts = report.get("alerts", [])
        has_catch = any(a.get("type") == "catch_yellow" and a.get("level") == "yellow" for a in alerts)
        has_census = any(
            a.get("type") == "census_red" and a.get("level") == "red" and a.get("block_code") == "B3" for a in alerts
        )
        expected_peat = state.get("expected_peat_level", "yellow")
        has_peat = any(
            a.get("type") == "peat_water_low"
            and a.get("level") == expected_peat
            and a.get("monitoring_point_code") == "G1"
            for a in alerts
        )

        if not (has_catch and has_census and has_peat):
            raise AssertionError(
                f"Rekap {period} kurang peringatan: catch={has_catch}, "
                f"census={has_census}, peat({expected_peat})={has_peat}"
            )

        surveys = report.get("census_surveys", [])
        if not any(s.get("id") == state.get("survey_id") for s in surveys):
            raise AssertionError("Isian sensus B3 tidak ditemukan di rekap bulanan")

        rain_total = (report.get("summary") or {}).get("rain_total_mm")
        if rain_total is None or rain_total < 1.0:
            raise AssertionError(f"rain_total_mm tidak valid (harus memuat +1.0 mm): {rain_total}")

        return (
            f"period={period}, alerts={len(alerts)} (catch/census/peat={expected_peat}), "
            f"census_surveys={len(surveys)}, rain_total_mm={rain_total:.1f}",
            [],
        )

    steps = [
        ("Persiapan", step_prep),
        ("Langkah 1 (baseline)", step_1_baseline),
        ("Langkah 2 (kumbang)", step_2_catch),
        ("Langkah 3 (sensus)", step_3_census),
        ("Langkah 4 (hujan)", step_4_rain),
        ("Langkah 5 (gambut)", step_5_peat),
        ("Langkah 6 (rekap)", step_6_report),
    ]

    failed = 0
    for title, fn in steps:
        outcome = _run_step(title, fn)
        status = "OK" if outcome.ok else "GAGAL"
        print(f"[{status}] {outcome.name} ({outcome.elapsed_s:.2f} dtk): {outcome.detail}")
        for note in outcome.notes:
            print(f"       {note}")
        if not outcome.ok:
            failed += 1
            break

    total_s = time.monotonic() - round_t0
    print(f"Ringkasan putaran {round_num}: total={total_s:.2f} dtk, gagal={failed}")
    return failed == 0, total_s


def main() -> int:
    parser = argparse.ArgumentParser(description="Gladi mode cadangan Tarupala lewat API (tanpa papan fisik)")
    parser.add_argument(
        "--base-url",
        default="http://localhost/api/v1",
        help="URL dasar API di belakang Caddy (bawaan: http://localhost/api/v1)",
    )
    parser.add_argument(
        "--ulang",
        type=int,
        default=1,
        help="Jumlah putaran berturut-turut (bawaan: 1)",
    )
    parser.add_argument(
        "--naik-merah",
        action="store_true",
        help="Uji juga kenaikan gambut ke Merah (42 cm dua kali) di Langkah 5",
    )
    parser.add_argument(
        "--wait-devices",
        type=int,
        default=30,
        help="Batas tunggu simulator S2-S4 online dalam detik (bawaan: 30)",
    )
    args = parser.parse_args()

    all_ok = True
    total_all = 0.0
    for i in range(1, args.ulang + 1):
        ok, elapsed = run_round(
            base_url=args.base_url,
            round_num=i,
            naik_merah=args.naik_merah,
            wait_devices_s=args.wait_devices,
        )
        total_all += elapsed
        if not ok:
            all_ok = False

    print(f"\nHasil akhir: {'LULUS' if all_ok else 'GAGAL'} ({args.ulang} putaran, total {total_all:.2f} dtk)")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
