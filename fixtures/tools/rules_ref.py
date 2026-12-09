"""Implementasi rujukan kecil untuk memeriksa logika 04-aturan-peringatan.md.
Bukan kode produksi: hanya untuk memastikan tabel kasus uji konsisten dan angka-angkanya benar."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from dateutil.relativedelta import relativedelta

TZ = ZoneInfo("Asia/Jakarta")
DEF = dict(
    catch_yellow_per_trap_week=10, catch_rising_weeks=2, catch_rising_min_growth_pct=50,
    catch_rising_min_avg=5, census_red_frond_pct=5, census_red_palms_per_ha=5,
    peat_max_depth_cm=40, peat_warning_margin_cm=5, peat_confirm_readings=2,
    pheromone_interval_weeks=8, pheromone_lead_days=7, census_interval_days=30,
    report_interval_s=86400, demo_mode=False, device_offline_factor=2,
    device_offline_min_s=30, wet_week_min_mm=None,
)
LEVEL_RANK = {"info": 0, "yellow": 1, "red": 2}


def iso_week(d):
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


# ---------- aturan murni ----------
def catch_level(sentinels, s=DEF):
    """sentinels: list of dict(code, block, wtd, online, simulated)"""
    counted = [x for x in sentinels if x["online"]]
    if not counted:
        return None
    avg = sum(x["wtd"] for x in counted) / len(counted)
    if avg > s["catch_yellow_per_trap_week"]:
        top = max(counted, key=lambda x: x["wtd"])
        return dict(level="yellow", avg=round(avg, 2), top=top["code"], n=len(counted),
                    low_coverage=len(counted) < 2,
                    offline=[x["code"] for x in sentinels if not x["online"]],
                    simulated=[x["code"] for x in counted if x.get("simulated")])
    return None


def catch_rising(a, s=DEF):
    """a: rata-rata minggu W-2, W-1, W (minggu yang sudah selesai); None = tidak ada data"""
    if any(v is None for v in a):
        return None
    a0, a1, a2 = a
    up = a0 < a1 < a2
    growth_ok = a2 >= a0 * (1 + s["catch_rising_min_growth_pct"] / 100)
    floor_ok = a2 >= s["catch_rising_min_avg"]
    if up and growth_ok and floor_ok:
        g = None if a0 == 0 else round((a2 - a0) / a0 * 100, 1)
        return dict(level="yellow", growth_pct=g)
    return None


def census_red(frond_pct, palms_per_ha, s=DEF):
    t = []
    if frond_pct is not None and frond_pct >= s["census_red_frond_pct"]:
        t.append("damaged_frond_pct")
    if palms_per_ha is not None and palms_per_ha >= s["census_red_palms_per_ha"]:
        t.append("attacked_palms_per_ha")
    return dict(level="red", triggered_by=t) if t else None


def peat(depths, s=DEF):
    """depths: bacaan terakhir, urut waktu (cm di bawah permukaan; negatif = tergenang)"""
    n = s["peat_confirm_readings"]
    if len(depths) < n:
        return None
    line = s["peat_max_depth_cm"] - s["peat_warning_margin_cm"]
    lv = []
    for d in depths[-n:]:
        if d > s["peat_max_depth_cm"]:
            lv.append("red")
        elif d >= line:
            lv.append("yellow")
        else:
            return None
    return dict(level="yellow" if "yellow" in lv else "red")


def peat_armed(last_trigger_at, readings_after):
    """siaga ulang: ada bacaan < garis peringatan sesudah pemicu terakhir peringatan sebelumnya"""
    if last_trigger_at is None:
        return True
    line = DEF["peat_max_depth_cm"] - DEF["peat_warning_margin_cm"]
    return any(d < line for d in readings_after)


def offline_threshold_s(s=DEF, device_interval_s=None):
    interval = device_interval_s or (5 if s["demo_mode"] else s["report_interval_s"])
    return max(s["device_offline_factor"] * interval, s["device_offline_min_s"])


WINDOWS = [(13, 18, "14-18"), (23, 28, "24-28")]


def months_elapsed(start, d):
    r = relativedelta(d, start)
    return r.years * 12 + r.months


def high_risk(felling, today):
    for a, b, label in WINDOWS:
        st, en = felling + relativedelta(months=a), felling + relativedelta(months=b)
        if st <= today < en:
            return dict(window=label, start=st, end=en, month_no=months_elapsed(felling, today) + 1)
    return None


def window_dates(felling):
    return [(label, felling + relativedelta(months=a), felling + relativedelta(months=b)) for a, b, label in WINDOWS]


def census_due(last, today, s=DEF):
    due = today if last is None else last + timedelta(days=s["census_interval_days"])
    return dict(due=due) if today >= due else None


def pheromone_due(last_block, last_coop, today, s=DEF):
    cands = [d for d in (last_block, last_coop) if d is not None]
    if not cands:
        return dict(due=today, remind_on=today, basis=None)
    r = max(cands)
    due = r + timedelta(weeks=s["pheromone_interval_weeks"])
    remind = due - timedelta(days=s["pheromone_lead_days"])
    return dict(due=due, remind_on=remind, basis=r) if today >= remind else None


# ---------- lapisan penerap (penyaringan ganda) ----------
class Store:
    def __init__(self):
        self.alerts = []

    def apply(self, dedupe, period, level, now, armed=True):
        open_ = [x for x in self.alerts if x["dedupe"] == dedupe and x["status"] != "resolved"]
        if open_:
            al = open_[0]
            al["count"] += 1
            al["last"] = now
            if LEVEL_RANK[level] > LEVEL_RANK[al["level"]]:
                al["level"] = level
                al["escalated"] = now
                return "escalate", True
            return "update", False
        if period is not None and any(x["dedupe"] == dedupe and x["period"] == period for x in self.alerts):
            return "skip_period", False
        if not armed:
            return "skip_not_armed", False
        self.alerts.append(dict(dedupe=dedupe, period=period, level=level, status="open", count=1, last=now, escalated=None))
        return "create", True

    def resolve(self, dedupe):
        for x in self.alerts:
            if x["dedupe"] == dedupe and x["status"] != "resolved":
                x["status"] = "resolved"


def check(name, got, exp):
    ok = got == exp
    print(f"{'OK ' if ok else 'XX '} {name}: {got}" + ("" if ok else f"  (harap {exp})"))
    assert ok


if __name__ == "__main__":
    print("== Minggu ISO ==")
    for d in [date(2026, 12, 14), date(2026, 12, 20), date(2026, 12, 21), date(2026, 12, 7), date(2026, 11, 30), date(2027, 1, 11)]:
        print(" ", d, d.strftime("%a"), iso_week(d))

    print("\n== Kuning level ==")
    sen = lambda w, on=(True,) * 4, sim=(False, True, True, True): [
        dict(code=f"S{i+1}", block="B3" if i == 0 else f"B{i+3}", wtd=w[i], online=on[i], simulated=sim[i]) for i in range(4)]
    r = catch_level(sen([13, 9, 10, 9])); check("KL-01", (r["avg"], r["top"], r["simulated"]), (10.25, "S1", ["S2", "S3", "S4"]))
    check("KL-02", catch_level(sen([12, 9, 10, 9])), None)
    check("KL-03", catch_level(sen([11, 0, 0, 0])), None)
    r = catch_level(sen([11, 0, 0, 0], on=(True, False, False, False))); check("KL-04", (r["avg"], r["n"], r["low_coverage"], r["offline"]), (11.0, 1, True, ["S2", "S3", "S4"]))
    st = Store()
    check("KL-01 apply", st.apply("catch_yellow:coop", "2026-W51", "yellow", 1), ("create", True))
    check("KL-05", st.apply("catch_yellow:coop", "2026-W51", "yellow", 2), ("update", False))
    st.resolve("catch_yellow:coop")
    check("KL-06", st.apply("catch_yellow:coop", "2026-W51", "yellow", 3), ("skip_period", False))
    check("KL-08", st.apply("catch_yellow:coop", "2026-W52", "yellow", 4), ("create", True))
    check("KL-07", st.apply("catch_yellow:coop", "2026-W53", "yellow", 5), ("update", False))
    # demo: S2-S4 = 9,10,9 -> S1 perlu berapa?
    need = next(k for k in range(0, 60) if catch_level(sen([k, 9, 10, 9])))
    print("  demo: S1 minimal agar Kuning bila S2-S4 = 9,10,9 ->", need)

    print("\n== Kuning tren ==")
    check("KT-01", catch_rising([3.0, 4.0, 5.0]), dict(level="yellow", growth_pct=66.7))
    check("KT-02", catch_rising([4.0, 5.0, 5.5]), None)
    check("KT-03", catch_rising([2.0, 3.0, 4.0]), None)
    check("KT-04", catch_rising([3.0, 6.0, 5.0]), None)
    check("KT-05", catch_rising([3.0, 3.0, 6.0]), None)
    check("KT-06", catch_rising([0.0, 2.0, 5.0]), dict(level="yellow", growth_pct=None))
    check("KT-09", catch_rising([None, 4.0, 6.0]), None)
    check("KT-boundary 50%", catch_rising([4.0, 5.0, 6.0]), dict(level="yellow", growth_pct=50.0))

    print("\n== Merah sensus ==")
    check("CR-01", census_red(6.0, 2.0), dict(level="red", triggered_by=["damaged_frond_pct"]))
    check("CR-02", census_red(4.9, 5.0), dict(level="red", triggered_by=["attacked_palms_per_ha"]))
    check("CR-03", census_red(4.9, 4.9), None)
    check("CR-04", census_red(None, 6 / 1.0), dict(level="red", triggered_by=["attacked_palms_per_ha"]))

    print("\n== Gambut ==")
    check("GB-01", peat([30, 36]), None)
    check("GB-02", peat([36, 37]), dict(level="yellow"))
    check("GB-03", peat([38, 42]), dict(level="yellow"))
    check("GB-05", peat([41, 43]), dict(level="red"))
    check("GB-09", peat([-5, -3]), None)
    check("GB-boundary 35", peat([35, 35]), dict(level="yellow"))
    check("GB-boundary 40", peat([40, 40]), dict(level="yellow"))
    st = Store()
    check("GB-02 apply", st.apply("peat:G1", None, "yellow", 1), ("create", True))
    check("GB-04", st.apply("peat:G1", None, "red", 2), ("escalate", True))
    check("GB-06", st.apply("peat:G1", None, "red", 3), ("update", False))
    check("GB-06b yellow while red open", st.apply("peat:G1", None, "yellow", 4), ("update", False))
    st.resolve("peat:G1")
    check("GB-07", st.apply("peat:G1", None, "red", 5, armed=peat_armed(4, [44, 45])), ("skip_not_armed", False))
    check("GB-08", st.apply("peat:G1", None, "yellow", 6, armed=peat_armed(4, [30, 36, 37])), ("create", True))

    print("\n== Masa rawan ==")
    f = date(2025, 10, 15)
    for label, a, b in window_dates(f):
        print(f"  tumbang {f}: jendela {label}: {a} s.d. sebelum {b}")
    check("MR-01", high_risk(f, date(2026, 11, 14)), None)
    r = high_risk(f, date(2026, 11, 15)); check("MR-02", (r["window"], r["month_no"]), ("14-18", 14))
    check("MR-04 (keluar)", high_risk(f, date(2027, 4, 15)), None)
    r = high_risk(f, date(2027, 4, 14)); check("MR-04 (hari terakhir)", (r["window"], r["month_no"]), ("14-18", 18))
    r = high_risk(f, date(2027, 9, 15)); check("MR-05", (r["window"], r["month_no"]), ("24-28", 24))
    r = high_risk(f, date(2027, 1, 10)); check("MR-07", (r["window"], r["month_no"]), ("14-18", 15))
    f2 = date(2025, 1, 31)
    print("  MR-06 tumbang 2025-01-31:", [(l, str(a), str(b)) for l, a, b in window_dates(f2)])
    check("MR-06 hari sebelum", high_risk(f2, date(2026, 2, 27)), None)
    r = high_risk(f2, date(2026, 2, 28)); check("MR-06", (r["window"], r["month_no"]), ("14-18", 14))

    print("\n== Pengingat sensus ==")
    check("PS-01 h-1", census_due(date(2026, 11, 20), date(2026, 12, 19)), None)
    check("PS-01", census_due(date(2026, 11, 20), date(2026, 12, 20)), dict(due=date(2026, 12, 20)))
    check("PS-02", census_due(None, date(2026, 12, 9)), dict(due=date(2026, 12, 9)))

    print("\n== Pengingat feromon ==")
    r = pheromone_due(date(2026, 10, 20), None, date(2026, 12, 8))
    check("PF-01", (r["due"], r["remind_on"]), (date(2026, 12, 15), date(2026, 12, 8)))
    check("PF-01 h-1", pheromone_due(date(2026, 10, 20), None, date(2026, 12, 7)), None)
    r = pheromone_due(None, date(2026, 10, 20), date(2026, 12, 8)); check("PF-02", r["basis"], date(2026, 10, 20))
    check("PF-03", pheromone_due(None, None, date(2026, 12, 9))["basis"], None)
    r = pheromone_due(date(2026, 11, 1), date(2026, 10, 20), date(2026, 12, 8))
    check("PF-05 (blok lebih baru)", r, None)
    r = pheromone_due(date(2026, 11, 1), date(2026, 10, 20), date(2026, 12, 20)); check("PF-05 jatuh tempo", (r["due"], r["remind_on"]), (date(2026, 12, 27), date(2026, 12, 20)))

    print("\n== Perangkat offline ==")
    demo = dict(DEF, demo_mode=True)
    check("ambang demo", offline_threshold_s(demo), 30)
    check("ambang lapangan (jam)", offline_threshold_s(DEF) / 3600, 48.0)
    check("DO-01", 25 > offline_threshold_s(demo), False)
    check("DO-02", 31 > offline_threshold_s(demo), True)
    check("DO-03a", 47 * 3600 > offline_threshold_s(DEF), False)
    check("DO-03b", 49 * 3600 > offline_threshold_s(DEF), True)
    print("\nSemua kasus cocok.")
