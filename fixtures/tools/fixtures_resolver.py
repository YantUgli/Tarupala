"""Resolver rujukan untuk fixtures/demo/cooperative.json.

Mengubah penanda waktu relatif ($at, $date, $date_id, $week, $same_as) menjadi nilai mutlak untuk saat muat T,
lalu menguraikan `history` menjadi kiriman perangkat (payload 02) dan bacaan ternormalisasi.
Loader di backend (Agent 1) wajib menghasilkan data yang sama; berkas ini rujukannya.

Pemakaian:  python fixtures_resolver.py cooperative.json 2026-12-16T09:20:00+07:00 > hasil.json
"""
import copy
import json
import sys
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from dateutil.relativedelta import relativedelta

MONTHS_ID = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def load_templates():
    """Renderer template 05 (whatsapp/templates.py), dicari di folder saudara."""
    import importlib.util
    from pathlib import Path
    here = Path(__file__).resolve()
    for base in (here.parents[1], here.parents[2]):
        f = base / "whatsapp" / "templates.py"
        if f.exists():
            spec = importlib.util.spec_from_file_location("wa_templates", f)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    return None


class Resolver:
    def __init__(self, data, now):
        self.data = data
        self.tz = ZoneInfo(data["cooperative"]["timezone"])
        self.T = now.astimezone(self.tz)
        self.today = self.T.date()
        self.monday = self.today - timedelta(days=self.today.weekday())

    # ---------- penanda waktu ----------
    def week_code(self, w):
        y, n, _ = (self.monday + timedelta(weeks=w)).isocalendar()
        return f"{y}-W{n:02d}"

    def rel_date(self, spec):
        if "days_ago" in spec:
            return self.today - timedelta(days=spec["days_ago"])
        d = self.today - relativedelta(months=spec["months_ago"])
        d = d + relativedelta(months=spec.get("add_months", 0))
        return d + timedelta(days=spec.get("add_days", 0))

    def local(self, d, hhmm):
        h, m = map(int, hhmm.split(":"))
        return datetime.combine(d, time(h, m), tzinfo=self.tz)

    def at(self, spec):
        if spec == "now":
            return self.T
        if spec == "just_before":
            return self.T - timedelta(seconds=60)
        if "week" in spec:
            return self.local(self.monday + timedelta(weeks=spec["week"], days=spec["weekday"] - 1), spec["time"])
        if "days_ago" in spec:
            return self.local(self.today - timedelta(days=spec["days_ago"]), spec["time"])
        if "hours_ago" in spec:
            return self.T - timedelta(hours=spec["hours_ago"])
        if "date" in spec:
            return self.local(self.rel_date(spec["date"]), spec["time"])
        raise ValueError(f"penanda $at tidak dikenal: {spec}")

    @staticmethod
    def iso(dt):
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def resolve(self, node):
        if isinstance(node, dict):
            if set(node) == {"$at"}:
                return self.iso(self.at(node["$at"]))
            if set(node) == {"$date"}:
                return self.rel_date(node["$date"]).isoformat()
            if set(node) == {"$week"}:
                return self.week_code(node["$week"])
            if set(node) == {"$date_id"}:
                d = self.rel_date(node["$date_id"])
                return f"{d.day} {MONTHS_ID[d.month - 1]} {d.year}"
            out = {k: self.resolve(v) for k, v in node.items()}
            for k, v in list(out.items()):
                if isinstance(v, dict) and set(v) == {"$same_as"}:
                    out[k] = copy.deepcopy(out[v["$same_as"]])
            return out
        if isinstance(node, list):
            return [self.resolve(v) for v in node]
        return node

    # ---------- riwayat → kiriman dan bacaan ----------
    def expand_history(self):
        d = self.data
        points = {p["code"]: p for p in d["monitoring_points"]}
        hist_map = {m["point"]: m for m in d["device_sensors"]["history"]}
        h = d["history"]
        start = self.at(h["start"]["$at"])
        events = []  # (waktu, device_uid, sensor_key, kind, nilai mentah atau tambahan)

        # titik awal: semua penghitung kumulatif riwayat = 0 pada awal riwayat
        for code, m in hist_map.items():
            if m["reading_kind"] in ("catch_total", "rain_tips_total"):
                events.append((start, m["device_uid"], m["sensor_key"], m["reading_kind"], 0, "baseline"))

        cw = h["catch_weekly"]
        for wk in cw["weeks"]:
            if wk.get("at"):
                t = self.at(wk["at"])
            else:
                t = self.at({"week": wk["week"], **cw["message_at"]})
            for code, add in zip(cw["points"], wk["values"]):
                m = hist_map[code]
                events.append((t, m["device_uid"], m["sensor_key"], "catch_total", add, "add"))

        rd = h["rain_daily"]
        mpt = points[rd["point"]]["mm_per_tip"]
        m = hist_map[rd["point"]]
        for day in rd["days"]:
            tips = round(day["mm"] / mpt)
            assert abs(tips * mpt - day["mm"]) < 1e-9, f"hujan {day['mm']} mm bukan kelipatan {mpt}"
            t = self.at({"days_ago": day["days_ago"], "time": rd["message_time"]})
            events.append((t, m["device_uid"], m["sensor_key"], "rain_tips_total", tips, "add"))

        pt = h["peat"]
        off = points[pt["point"]]["sensor_offset_cm"]
        m = hist_map[pt["point"]]
        for r in pt["readings"]:
            t = self.at({"hours_ago": r["hours_ago"]})
            events.append((t, m["device_uid"], m["sensor_key"], "water_distance_cm", round(r["depth_cm"] + off, 3), "abs"))

        events.sort(key=lambda e: (e[0], e[1], e[2]))
        totals, seq, messages = {}, {}, []
        for t, dev, key, kind, val, mode in events:
            if mode == "add":
                totals[(dev, key)] = totals[(dev, key)] + val
                raw = totals[(dev, key)]
            elif mode == "baseline":
                totals[(dev, key)] = val
                raw = val
            else:
                raw = val
            seq[dev] = seq.get(dev, 0) + 1
            messages.append({
                "schema": 1, "device_id": dev, "seq": seq[dev], "sent_at": self.iso(t), "time_ok": True,
                "via": "wifi", "gateway_id": None, "rssi": None, "battery_mv": None,
                "readings": [{"sensor": key, "kind": kind, "value": raw}],
            })
        return messages

    def normalize(self, messages):
        """Normalisasi 02 Bagian 6 dengan titik awal per pemetaan (K29)."""
        d = self.data
        points = {p["code"]: p for p in d["monitoring_points"]}
        by_key = {(m["device_uid"], m["sensor_key"]): m for m in d["device_sensors"]["history"]}
        last_raw, readings = {}, []
        for msg in messages:
            for r in msg["readings"]:
                m = by_key[(msg["device_id"], r["sensor"])]
                p = points[m["point"]]
                if r["kind"] in ("catch_total", "rain_tips_total"):
                    prev = last_raw.get(m["id"])
                    if prev is None:
                        delta, reset = 0, False
                    elif r["value"] < prev:
                        delta, reset = r["value"], True
                    else:
                        delta, reset = r["value"] - prev, False
                    last_raw[m["id"]] = r["value"]
                    if r["kind"] == "catch_total":
                        kind, value = "catch", delta
                    else:
                        kind, value = "rain_mm", round(delta * p["mm_per_tip"], 3)
                else:
                    kind, value, reset = "water_depth_cm", round(r["value"] - p["sensor_offset_cm"], 3), False
                readings.append({
                    "monitoring_point_code": p["code"], "device_sensor_id": m["id"], "device_uid": msg["device_id"],
                    "seq": msg["seq"], "measured_at": msg["sent_at"], "kind": kind, "raw_value": r["value"],
                    "value": value, "counter_reset": reset,
                })
        return readings

    def run(self):
        out = self.resolve({k: v for k, v in self.data.items() if k != "history"})
        out["loaded_at"] = self.iso(self.T)
        out["history_start"] = self.iso(self.at(self.data["history"]["start"]["$at"]))
        msgs = self.expand_history()
        out["ingest_messages"] = msgs
        out["readings"] = self.normalize(msgs)
        tpl = load_templates()
        if tpl is not None:
            for n in out["notifications"]:
                n["rendered_text"] = tpl.render(n["template_name"], n["variables"])
        return out


if __name__ == "__main__":
    data = json.load(open(sys.argv[1], encoding="utf-8"))
    now = datetime.fromisoformat(sys.argv[2])
    json.dump(Resolver(data, now).run(), sys.stdout, ensure_ascii=False, indent=2)
