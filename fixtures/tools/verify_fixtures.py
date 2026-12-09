"""Verifikasi fixtures koperasi contoh terhadap 02, 03, dan 04 untuk beberapa saat reset.
Pemakaian: python verify_fixtures.py ../demo/cooperative.json  (butuh python-dateutil)"""
import json
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules_ref as R  # noqa: E402
from fixtures_resolver import Resolver  # noqa: E402

data = json.load(open(sys.argv[1], encoding="utf-8"))
TZ = ZoneInfo(data["cooperative"]["timezone"])
S = data["settings"]
fails = []


def check(T_label, name, ok, detail=""):
    if not ok:
        fails.append(f"[{T_label}] {name} {detail}")


def parse(z):
    return datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def week_of(z):
    y, w, _ = parse(z).astimezone(TZ).isocalendar()
    return f"{y}-W{w:02d}"


cases = [
    "2026-12-16T09:20:00+07:00",  # Rabu, tanggal contoh di kontrak
    "2027-01-11T08:00:00+07:00",  # Senin pagi, minggu kedua Januari (perkiraan hari H)
    "2027-01-13T13:00:00+07:00",  # Rabu siang
    "2027-01-17T23:30:00+07:00",  # Minggu malam
    "2027-01-01T00:30:00+07:00",  # Jumat dini hari, pergantian tahun
    "2027-03-31T10:00:00+07:00",  # akhir bulan (pembulatan tanggal bulan)
]
rows = []
for c in cases:
    T = datetime.fromisoformat(c)
    r = Resolver(data, T)
    out = r.run()
    L = c[:16]
    loaded = parse(out["loaded_at"])

    # 1. semua waktu riwayat sebelum T; kiriman pertama tiap pemetaan = titik awal
    check(L, "waktu riwayat <= T", all(parse(m["sent_at"]) <= loaded for m in out["ingest_messages"]))
    first = {}
    for rd in out["readings"]:
        first.setdefault(rd["device_sensor_id"], rd)
    check(L, "titik awal per pemetaan", all(v["value"] == 0 for v in first.values() if v["kind"] in ("catch", "rain_mm")))
    check(L, "tanpa counter_reset", not any(rd["counter_reset"] for rd in out["readings"]))
    seqs = defaultdict(list)
    for m in out["ingest_messages"]:
        seqs[m["device_id"]].append(m["seq"])
    check(L, "seq naik 1", all(v == list(range(1, len(v) + 1)) for v in seqs.values()))

    # 2. total mingguan per sentinel sama dengan fixture
    weekly = defaultdict(int)
    for rd in out["readings"]:
        if rd["kind"] == "catch":
            weekly[(rd["monitoring_point_code"], week_of(rd["measured_at"]))] += rd["value"]
    cw = data["history"]["catch_weekly"]
    for wk in cw["weeks"]:
        code_w = r.week_code(wk["week"])
        for p, v in zip(cw["points"], wk["values"]):
            check(L, f"tangkapan {p} {code_w}", weekly[(p, code_w)] == v, f"{weekly[(p, code_w)]} != {v}")

    # 3. aturan Kuning: minggu yang lewat ambang = minggu Kuning riwayat; tren di riwayat tidak membuat
    #    peringatan lain (bila menyala, periodenya sudah dipakai Kuning riwayat, 04 KT-10)
    avgs = {wk["week"]: sum(wk["values"]) / 4 for wk in cw["weeks"]}
    cy = [a for a in out["alerts"] if a["type"] == "catch_yellow"]
    check(L, "tepat satu Kuning riwayat", len(cy) == 1)
    kw = next(wk["week"] for wk in cw["weeks"] if r.week_code(wk["week"]) == cy[0]["period_key"])
    lewat = [w for w, a in avgs.items() if a > S["catch_yellow_per_trap_week"]]
    check(L, "minggu lewat ambang = minggu Kuning riwayat", lewat == [kw], f"{lewat} vs {kw}")
    for w in range(-5, 1):
        fired = R.catch_rising([avgs[w - 3], avgs[w - 2], avgs[w - 1]])
        check(L, f"tren dievaluasi Senin minggu {w}", fired is None or (w - 1) == kw)
    cur = [weekly[(p, r.week_code(0))] for p in cw["points"]]
    sen = lambda vals: [dict(code=p, block="", wtd=v, online=True, simulated=p != "S1") for p, v in zip(cw["points"], vals)]
    check(L, "minggu ini tanpa Kuning", R.catch_level(sen(cur)) is None, str(cur))
    need = next(k for k in range(60) if R.catch_level(sen([cur[0] + k] + cur[1:])))
    check(L, "S1 butuh 13 benda", need == 13, str(need))
    check(L, "evidence Kuning riwayat cocok", cy[0]["evidence"]["week"] == cy[0]["period_key"]
          and cy[0]["evidence"]["avg_per_trap"] == avgs[kw]
          and [pt["catch"] for pt in cy[0]["evidence"]["points"]] == next(wk["values"] for wk in cw["weeks"] if wk["week"] == kw))
    check(L, "Kuning riwayat dibuka saat kiriman mingguannya", cy[0]["opened_at"] == r.iso(r.at({"week": kw, **cw["message_at"]})))
    check(L, "urutan buka < lihat < tutup", parse(cy[0]["opened_at"]) < parse(cy[0]["acknowledged_at"]) < parse(cy[0]["resolved_at"]) <= loaded)
    for a in out["actions"]:
        if a["alert_id"] == cy[0]["id"]:
            check(L, "tindakan di antara buka dan tutup", parse(cy[0]["opened_at"]) <= parse(a["performed_at"]) <= parse(cy[0]["resolved_at"]))

    # 4. hujan dan gambut
    rain_today = sum(rd["value"] for rd in out["readings"] if rd["kind"] == "rain_mm" and parse(rd["measured_at"]).astimezone(TZ).date() == r.today)
    rain_wtd = round(sum(rd["value"] for rd in out["readings"] if rd["kind"] == "rain_mm" and week_of(rd["measured_at"]) == r.week_code(0)), 1)
    check(L, "hujan hari ini 0", rain_today == 0)
    depths = [rd["value"] for rd in out["readings"] if rd["kind"] == "water_depth_cm"]
    check(L, "gambut aman di akhir riwayat", R.peat(depths[-2:]) is None and depths[-1] < 35, str(depths[-2:]))

    # 5. sensus, pengingat, masa rawan
    for cs in out["census_surveys"]:
        pct = cs["fronds_damaged"] / cs["fronds_observed"] * 100 if cs["fronds_observed"] else None
        per_ha = cs["palms_attacked"] / cs["area_observed_ha"]
        check(L, f"sensus {cs['block_id'][-2:]} di bawah ambang", R.census_red(pct, per_ha) is None)
        check(L, "sensus belum jatuh tempo", R.census_due(date.fromisoformat(cs["surveyed_at"]), r.today) is None)
    ph = [a for a in out["actions"] if a["action_type"] == "pheromone_replaced"]
    check(L, "feromon belum perlu diingatkan", R.pheromone_due(None, parse(ph[0]["performed_at"]).astimezone(TZ).date(), r.today) is None)
    windows = {b["code"]: R.high_risk(date.fromisoformat(b["felling_date"]), r.today) for b in out["blocks"]}
    check(L, "hanya B3 di masa rawan", [k for k, v in windows.items() if v] == ["B3"], str(windows))
    hr = [a for a in out["alerts"] if a["type"] == "high_risk_period"][0]
    w3 = windows["B3"]
    check(L, "pemberitahuan masa rawan cocok dengan 04 §4.5",
          hr["evidence"]["starts_on"] == w3["start"].isoformat()
          and hr["evidence"]["ends_on"] == (w3["end"] - timedelta(days=1)).isoformat()
          and parse(hr["opened_at"]).astimezone(TZ).date() == w3["start"]
          and hr["evidence"]["month_no"] == 14,
          json.dumps(hr["evidence"]))
    check(L, "latest_evidence = evidence", all(a["latest_evidence"] == a["evidence"] for a in out["alerts"]))

    # 6. perangkat: S2–S4 dan SIM-01 tidak offline saat T; D01 belum pernah mengirim
    demo = dict(R.DEF, demo_mode=True)
    for dv in out["devices"]:
        if dv["last_seen_at"]:
            thr = R.offline_threshold_s(demo, dv["report_interval_s"])
            check(L, f"{dv['device_uid']} online saat T", (loaded - parse(dv["last_seen_at"])).total_seconds() <= thr)
    sim01 = next(d for d in out["devices"] if d["device_uid"] == "TRP-SIM-01")
    check(L, "TRP-SIM-01 praktis tidak pernah offline", R.offline_threshold_s(demo, sim01["report_interval_s"]) > 365 * 86400)

    # 7. pesan riwayat: dirender dengan template 05
    check(L, "pesan riwayat bisa dirender", all(n.get("rendered_text") for n in out["notifications"]))
    hr_msg = next(n for n in out["notifications"] if n["template_name"] == "tarupala_risk_period")
    check(L, "tanggal di pesan masa rawan = akhir jendela", hr_msg["variables"]["sampai"].startswith(str((w3["end"] - timedelta(days=1)).day) + " "))

    month = r.today.strftime("%Y-%m")
    in_month = parse(cy[0]["opened_at"]).astimezone(TZ).strftime("%Y-%m") == month
    rows.append((L, r.week_code(0), cur, rain_wtd, w3["month_no"], "ya" if in_month else "tidak"))

print("Saat reset        | minggu   | S1..S4 minggu ini | hujan minggu ini | B3 bulan ke- | Kuning riwayat di rekap bulan ini")
for row in rows:
    print(f"{row[0]} | {row[1]} | {str(row[2]):17} | {row[3]:>6} mm        | {row[4]:>3}          | {row[5]}")
print()
print("\n".join(fails) if fails else f"Semua pemeriksaan lolos untuk {len(cases)} saat reset.")
sys.exit(1 if fails else 0)
