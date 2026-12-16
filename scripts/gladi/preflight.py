"""Cek pra-gladi Tarupala (G02 Bagian A).

Memeriksa kondisi stack sebelum gladi dengan papan TRP-D01 sungguhan.
Hanya memakai pustaka standar Python 3.12; tidak mengubah data apapun.

Gunakan:
    python scripts/gladi/preflight.py
    python scripts/gladi/preflight.py --ip 192.168.1.5
    python scripts/gladi/preflight.py --base-url http://localhost/api/v1
"""

from __future__ import annotations

import argparse
import datetime as dt
import http.cookiejar
import json
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any

COOP_ID = "c0000000-0000-4000-8000-000000000001"

USERS = {
    "admin": ("+6281200000001", "admin-peragaan"),
    "manager": ("+6281200000002", "pengurus-peragaan"),
}

# Titik pantau S1/H1/G1 yang harus bersumber dari papan TRP-D01
BOARD_POINTS = {"S1", "H1", "G1"}
# Perangkat simulator S2–S4 yang harus online
SIM_DEVICES = {"TRP-SIM-02", "TRP-SIM-03", "TRP-SIM-04"}
# Nama perangkat fisik papan
BOARD_UID = "TRP-D01"
# Perangkat simulator yang sering dipakai gladi cadangan (sisa pemetaan)
SIM_01_UID = "TRP-SIM-01"
# Toleransi selisih waktu server vs laptop (detik)
TIME_SKEW_LIMIT_S = 60
# Ambang tangkapan (untuk cek baseline)
CATCH_THRESHOLD = 10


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
        headers: dict[str, str] = {"Accept": "application/json"}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with self.opener.open(req, timeout=10) as resp:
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
class CheckResult:
    name: str
    ok: bool
    detail: str
    notes: list[str] = field(default_factory=list)


def _check_url_reachable(label: str, url: str) -> CheckResult:
    """Periksa apakah URL dapat dijangkau (kode 200–499)."""
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            code = resp.getcode()
            return CheckResult(label, code < 500, f"HTTP {code}")
    except urllib.error.HTTPError as exc:
        # 4xx masih berarti server menjawab
        if exc.code < 500:
            return CheckResult(label, True, f"HTTP {exc.code}")
        return CheckResult(label, False, f"HTTP {exc.code}")
    except Exception as exc:
        return CheckResult(label, False, str(exc))


def check_connectivity(base_url: str, extra_ip: str | None) -> list[CheckResult]:
    """Butir 1: API dan web menjawab."""
    results: list[CheckResult] = []

    # Ambil prefix host dari base_url (mis. http://localhost/api/v1 → http://localhost)
    parts = base_url.rstrip("/").split("/")
    # base_url biasanya http://localhost/api/v1 atau http://HOST/api/v1
    # Host URL = skema + authority
    host_url = "/".join(parts[:3]) if len(parts) >= 3 else base_url

    results.append(_check_url_reachable("API /health di localhost", f"{host_url}/api/v1/health"))
    results.append(_check_url_reachable("Web / di localhost", f"{host_url}/"))

    if extra_ip:
        ip_root = f"http://{extra_ip}"
        results.append(_check_url_reachable(f"API /health di {extra_ip}", f"{ip_root}/api/v1/health"))
        results.append(_check_url_reachable(f"Web / di {extra_ip}", f"{ip_root}/"))

    return results


def check_demo_mode(admin: ApiClient) -> CheckResult:
    """Butir 2: demo_mode menyala (dari overview)."""
    try:
        ov = admin.request("GET", f"/cooperatives/{COOP_ID}/overview")
        demo = ov.get("demo_mode")
        if demo is True:
            return CheckResult("demo_mode", True, "demo_mode = true")
        return CheckResult(
            "demo_mode",
            False,
            f"demo_mode = {demo!r} — jalankan 'just demo' dan pastikan APP_ENV=demo",
        )
    except ApiError as exc:
        return CheckResult("demo_mode", False, f"Gagal mengambil overview: {exc}")


def _detect_laptop_ip() -> str:
    """Deteksi IP Wi-Fi laptop dari hostname -I (pertama yang bukan loopback)."""
    import subprocess  # noqa: PLC0415

    try:
        out = subprocess.check_output(["hostname", "-I"], timeout=3, text=True)
        for part in out.split():
            if part and not part.startswith("127."):
                return part
    except Exception:
        pass
    return "<IP laptop>"


def _board_offline_hints(laptop_ip: str | None) -> list[str]:
    """Petunjuk Linux untuk menyambungkan papan TRP-D01 (docs/09 §4, disesuaikan Ubuntu)."""
    ip_note = laptop_ip or _detect_laptop_ip()
    return [
        "  Petunjuk menyambungkan TRP-D01 (Ubuntu native):",
        "  1. Colokkan kabel USB papan ke laptop → papan muncul di /dev/ttyUSB0",
        "     (tidak perlu usbipd di Ubuntu native)",
        "  2. Pastikan user ada di grup dialout:",
        "     sudo usermod -aG dialout $USER && newgrp dialout",
        f"  3. IP laptop saat ini: {ip_note}",
        "     (jalankan 'just demo' untuk melihat IP yang tercetak)",
        "  4. Di monitor Serial papan (pio device monitor -b 115200), ketik:",
        "     wifi <nama-hotspot> <kata-sandi>",
        f"     url http://{ip_note}",
        "     status",
        "     → 'Wi-Fi connected' dan 'HTTP 200' harus muncul",
        "  5. Gunakan hotspot 2,4 GHz (K25); ESP32 tidak mendukung 5 GHz.",
        "     Hotspot dari HP Android: Pengaturan → Hotspot → 2,4 GHz",
    ]


def check_system_health(admin: ApiClient, laptop_ip: str | None) -> list[CheckResult]:
    """Butir 3: getSystemHealth — perangkat, tugas, antrean, waktu server."""
    results: list[CheckResult] = []

    try:
        health = admin.request("GET", f"/cooperatives/{COOP_ID}/system-health")
    except ApiError as exc:
        results.append(CheckResult("getSystemHealth", False, f"Gagal: {exc}"))
        return results

    # --- waktu server ---
    server_time_str = health.get("server_time", "")
    try:
        server_time = dt.datetime.fromisoformat(server_time_str.replace("Z", "+00:00"))
        now_utc = dt.datetime.now(dt.UTC)
        skew_s = abs((server_time - now_utc).total_seconds())
        if skew_s <= TIME_SKEW_LIMIT_S:
            results.append(
                CheckResult(
                    "server_time",
                    True,
                    f"selisih {skew_s:.0f} dtk (≤ {TIME_SKEW_LIMIT_S} dtk)",
                )
            )
        else:
            results.append(
                CheckResult(
                    "server_time",
                    False,
                    f"selisih {skew_s:.0f} dtk > {TIME_SKEW_LIMIT_S} dtk — cek NTP laptop",
                )
            )
    except Exception as exc:
        results.append(CheckResult("server_time", False, f"Tidak bisa parse: {exc}"))

    # --- perangkat ---
    devices: list[dict[str, Any]] = health.get("devices", [])
    dev_map = {d["device_uid"]: d for d in devices}

    # TRP-D01
    board = dev_map.get(BOARD_UID)
    if board is None:
        r = CheckResult(BOARD_UID, False, "Perangkat tidak ditemukan di sistem")
        r.notes = _board_offline_hints(laptop_ip)
        results.append(r)
    elif board.get("is_offline", True):
        r = CheckResult(BOARD_UID, False, "OFFLINE — belum menerima kiriman dalam batas waktu")
        r.notes = _board_offline_hints(laptop_ip)
        results.append(r)
    else:
        results.append(CheckResult(BOARD_UID, True, "online"))

    # TRP-SIM-02..04
    missing_sims = []
    for uid in sorted(SIM_DEVICES):
        sim = dev_map.get(uid)
        if sim is None:
            missing_sims.append(f"{uid} tidak ada")
        elif sim.get("is_offline", True):
            missing_sims.append(f"{uid} OFFLINE")
    if missing_sims:
        results.append(
            CheckResult(
                "TRP-SIM-02..04",
                False,
                "Simulator belum online: " + ", ".join(missing_sims) + " — pastikan 'just demo' menyala",
            )
        )
    else:
        results.append(CheckResult("TRP-SIM-02..04", True, "semua online"))

    # --- tugas worker ---
    jobs: list[dict[str, Any]] = health.get("jobs", [])
    job_notes: list[str] = []
    job_failed: list[str] = []
    for job in jobs:
        name = job.get("name", "?")
        status = job.get("last_status")
        if status is None:
            job_notes.append(f"[catatan] tugas {name!r} belum pernah berjalan")
        elif status != "ok":
            job_failed.append(f"{name} status={status}")
    if job_failed:
        r = CheckResult("worker_jobs", False, "Ada tugas gagal: " + ", ".join(job_failed))
        r.notes = job_notes
        results.append(r)
    else:
        r = CheckResult("worker_jobs", True, f"{len(jobs)} tugas terdaftar, tidak ada yang gagal")
        r.notes = job_notes
        results.append(r)

    # --- antrean pesan ---
    notifs: dict[str, Any] = health.get("notifications", {})
    failed_q = notifs.get("failed", 0)
    if failed_q == 0:
        results.append(CheckResult("notifications.failed", True, "failed = 0"))
    else:
        results.append(
            CheckResult(
                "notifications.failed",
                False,
                f"failed = {failed_q} — pesan gagal terkirim, cek konfigurasi WA_SENDER",
            )
        )

    return results


def check_sources(admin: ApiClient) -> list[CheckResult]:
    """Butir 4: sumber S1/H1/G1 = TRP-D01 (bukan simulator)."""
    try:
        pts_resp = admin.request("GET", f"/cooperatives/{COOP_ID}/monitoring-points")
    except ApiError as exc:
        return [CheckResult("sources", False, f"Gagal mengambil titik pantau: {exc}")]

    items: list[dict[str, Any]] = pts_resp.get("items", [])
    results: list[CheckResult] = []

    for pt in items:
        code = pt.get("code", "")
        if code not in BOARD_POINTS:
            continue
        source = pt.get("source")
        if source is None:
            results.append(
                CheckResult(
                    f"sumber {code}",
                    False,
                    "Tidak ada sumber aktif — jalankan 'just reset-demo'",
                )
            )
            continue

        uid = source.get("device_uid", "")
        is_sim = source.get("is_simulated", True)

        if uid == BOARD_UID and not is_sim:
            results.append(CheckResult(f"sumber {code}", True, f"→ {uid}"))
        elif uid == SIM_01_UID or is_sim:
            results.append(
                CheckResult(
                    f"sumber {code}",
                    False,
                    f"→ {uid} (simulator) — sisa gladi cadangan. "
                    "Kembalikan ke papan: buka /dasbor/peragaan → "
                    f"pada titik {code} pilih 'Kembali ke papan' atau jalankan 'just reset-demo'",
                )
            )
        else:
            results.append(CheckResult(f"sumber {code}", False, f"→ {uid} (bukan TRP-D01)"))

    # S2–S4 cukup periksa dari overview is_simulated, bukan wajib di sini
    return results


def check_overview_baseline(manager: ApiClient) -> list[CheckResult]:
    """Butir 5: baseline getOverview sebagai pengurus (07 §4 Langkah 1)."""
    try:
        ov = manager.request("GET", f"/cooperatives/{COOP_ID}/overview")
    except ApiError as exc:
        return [CheckResult("overview_baseline", False, f"Gagal: {exc}")]

    results: list[CheckResult] = []
    notes: list[str] = []

    # Kumpulkan titik dari overview
    point_map: dict[str, dict[str, Any]] = {}
    for pt in ov.get("points", []):
        point_map[pt.get("code", "")] = pt

    # S1 = 0
    s1 = point_map.get("S1")
    if s1 is None:
        results.append(CheckResult("baseline S1", False, "Titik S1 tidak ada di overview"))
    else:
        s1_val = (s1.get("catch") or {}).get("week_to_date")
        if s1_val == 0:
            results.append(CheckResult("baseline S1", True, f"week_to_date = {s1_val}"))
        else:
            results.append(
                CheckResult(
                    "baseline S1",
                    False,
                    f"week_to_date = {s1_val} (harus 0) — jalankan 'just reset-demo'",
                )
            )

    # S2/S3/S4 = 9/10/9
    expected = {"S2": 9, "S3": 10, "S4": 9}
    vals: dict[str, Any] = {}
    for code, _exp in expected.items():
        pt = point_map.get(code)
        val = (pt.get("catch") or {}).get("week_to_date") if pt else None
        vals[code] = val
    if all(vals.get(c) == v for c, v in expected.items()):
        results.append(
            CheckResult(
                "baseline S2/S3/S4",
                True,
                f"S2={vals['S2']} S3={vals['S3']} S4={vals['S4']}",
            )
        )
    else:
        results.append(
            CheckResult(
                "baseline S2/S3/S4",
                False,
                f"S2={vals.get('S2')} S3={vals.get('S3')} S4={vals.get('S4')} "
                "(harus 9/10/9) — jalankan 'just reset-demo'",
            )
        )

    # Tidak ada Kuning/Merah terbuka
    open_alerts = ov.get("open_alerts", {}).get("items", [])
    non_info = [a for a in open_alerts if a.get("level") in ("yellow", "red")]
    if non_info:
        results.append(
            CheckResult(
                "baseline peringatan",
                False,
                f"{len(non_info)} Kuning/Merah terbuka — jalankan 'just reset-demo'",
            )
        )
    else:
        results.append(CheckResult("baseline peringatan", True, "tidak ada Kuning/Merah terbuka"))

    # Info (masa rawan) dicetak sebagai catatan, bukan galat
    for alert in open_alerts:
        if alert.get("level") == "info":
            notes.append(
                f"[catatan/info] {alert.get('type')}: {alert.get('title', '')} "
                f"(level info, bukan galat — 07 §4 Langkah 1)"
            )

    if results:
        results[-1].notes = notes

    return results


def run_preflight(base_url: str, extra_ip: str | None) -> int:
    """Jalankan semua cek. Kembalikan 0 jika semua OK, 1 jika ada yang gagal."""
    all_results: list[CheckResult] = []

    print("=== Cek Pra-Gladi Tarupala (G02) ===")
    print(f"Stack  : {base_url}")
    if extra_ip:
        print(f"IP Wi-Fi: {extra_ip}")
    print()

    # 1. Konektivitas
    print("--- 1. Konektivitas ---")
    conn_results = check_connectivity(base_url, extra_ip)
    all_results.extend(conn_results)

    # Jika API tidak bisa dijangkau, hentikan lebih awal
    api_ok = all(r.ok for r in conn_results if "API" in r.name and "localhost" in r.name)
    if not api_ok:
        for r in conn_results:
            _print_result(r)
        print()
        print("GAGAL: API tidak menjawab. Jalankan 'just demo' terlebih dahulu.")
        return 1

    for r in conn_results:
        _print_result(r)
    print()

    # 2. Login admin
    admin = ApiClient(base_url)
    try:
        admin.login(*USERS["admin"])
    except Exception as exc:
        r = CheckResult("login admin", False, str(exc))
        all_results.append(r)
        _print_result(r)
        print()
        print("GAGAL: Tidak bisa login admin. Pastikan 'just seed' sudah dijalankan.")
        return 1

    # Login manager
    manager = ApiClient(base_url)
    try:
        manager.login(*USERS["manager"])
    except Exception as exc:
        r = CheckResult("login manager", False, str(exc))
        all_results.append(r)
        _print_result(r)
        return 1

    # 2. demo_mode
    print("--- 2. demo_mode ---")
    dm = check_demo_mode(admin)
    all_results.append(dm)
    _print_result(dm)
    print()

    # 3. getSystemHealth
    print("--- 3. Kesehatan Sistem (getSystemHealth) ---")
    # Coba parse IP dari base_url jika tidak ada --ip
    health_results = check_system_health(admin, extra_ip)
    all_results.extend(health_results)
    for r in health_results:
        _print_result(r)
    print()

    # 4. Sumber S1/H1/G1
    print("--- 4. Sumber Titik Pantau (S1/H1/G1) ---")
    source_results = check_sources(admin)
    all_results.extend(source_results)
    for r in source_results:
        _print_result(r)
    print()

    # 5. Baseline overview
    print("--- 5. Baseline Overview (Langkah 1) ---")
    baseline_results = check_overview_baseline(manager)
    all_results.extend(baseline_results)
    for r in baseline_results:
        _print_result(r)
    print()

    # Ringkasan
    failed = [r for r in all_results if not r.ok]
    total = len(all_results)
    print(f"=== Ringkasan: {total - len(failed)}/{total} OK, {len(failed)} GAGAL ===")

    if failed:
        print("\nButir yang gagal:")
        for r in failed:
            print(f"  GAGAL: {r.name} — {r.detail}")
        return 1

    print("\nSemua butir OK — siap gladi dengan papan TRP-D01.")
    return 0


def _print_result(r: CheckResult) -> None:
    status = "OK  " if r.ok else "GAGAL"
    print(f"[{status}] {r.name}: {r.detail}")
    for note in r.notes:
        print(f"       {note}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Cek pra-gladi Tarupala (G02): memastikan stack siap sebelum gladi dengan papan."
    )
    parser.add_argument(
        "--base-url",
        default="http://localhost/api/v1",
        help="URL dasar API di belakang Caddy (bawaan: http://localhost/api/v1)",
    )
    parser.add_argument(
        "--ip",
        dest="extra_ip",
        default=None,
        help="IP Wi-Fi laptop untuk cek dari sisi HP dan papan (mis. --ip 192.168.1.5)",
    )
    args = parser.parse_args()

    return run_preflight(args.base_url, args.extra_ip)


if __name__ == "__main__":
    sys.exit(main())
