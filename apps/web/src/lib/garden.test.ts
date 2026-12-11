import { describe, expect, it } from "vitest";
import { catchWeeklySeries, contract } from "@/mocks/handlers";
import { alertText, sortAlerts } from "./alerts";
import type { Overview } from "./api/client";
import { fmtDec, isoWeekBounds } from "./format";
import { withCurrentWeek } from "./garden";

const demo = contract.examples.OverviewDemo as Overview;

describe("9-week series from fixtures (W03 langkah 3)", () => {
  const series = catchWeeklySeries(9);

  it("averages 1,5 · 2,0 · 3,0 · 4,0 · 4,0 · 6,0 · 5,5 · 12,5 · 10,25 over 2026-W43…W51", () => {
    expect(series.average).toEqual([1.5, 2, 3, 4, 4, 6, 5.5, 12.5, 10.25]);
    expect(series.weeks[0]).toBe("2026-W43");
    expect(isoWeekBounds(series.weeks[0])[0]).toBe("2026-10-19");
    expect(series.weeks.at(-1)).toBe(demo.catch.week);
  });

  it("this week's values are OverviewDemo's (13, 9, 10, 9), ids and simulation from its points", () => {
    expect(series.sentinels.map((s) => s.values.at(-1))).toEqual([13, 9, 10, 9]);
    for (const s of series.sentinels) {
      const p = demo.points.find((x) => x.code === s.code)!;
      expect(s.monitoring_point_id).toBe(p.id);
      expect(s.is_simulated).toBe(p.is_simulated);
    }
  });

  it("agrees with the contract's 3-week inline example for the weeks they share", () => {
    const inline = contract.operations.find((o) => o.operationId === "getCatchWeeklySeries")!.body as typeof series;
    expect(catchWeeklySeries(3)).toEqual(inline);
  });

  it("withCurrentWeek: the current bar follows the polled overview", () => {
    const later: Overview = {
      ...demo,
      catch: { ...demo.catch, avg_per_trap: 11.5 },
      points: demo.points.map((p) => (p.code === "S1" && p.catch ? { ...p, catch: { ...p.catch, week_to_date: 18 } } : p)),
    };
    const merged = withCurrentWeek(series, later);
    expect(fmtDec(merged.average.at(-1)!)).toBe("11,5");
    expect(merged.sentinels[0].values.at(-1)).toBe(18);
    expect(merged.average.slice(0, -1)).toEqual(series.average.slice(0, -1));
    // a series whose last week is not the overview week is left alone
    expect(withCurrentWeek(series, { ...later, catch: { ...later.catch, week: "2026-W52" } })).toBe(series);
  });
});

describe("alert cards text (D03 map)", () => {
  it("red first, then yellow, then info (K49 a…00f2); short titles and actions", () => {
    const sorted = sortAlerts(demo.open_alerts.items);
    expect(sorted.map((a) => a.level)).toEqual(["red", "yellow", "yellow", "info"]);
    expect(sorted.map((a) => alertText(a, demo.points))).toEqual([
      { title: "Banyak pokok terserang", action: "Kendalikan kumbang di blok B3" },
      { title: "Air gambut turun", action: "Periksa sekat kanal dekat G1" },
      { title: "Kumbang banyak tertangkap", action: "Cek pucuk tanaman dekat S1" },
      { title: "Blok B3 masuk masa rawan kumbang (bulan ke-14 setelah tumbang)", action: null },
    ]);
  });

  it("unknown types keep the API title", () => {
    const a = { ...demo.open_alerts.items[0], type: "device_offline" as const, level: "info" as const, title: "S2 tidak mengirim data" };
    expect(alertText(a, demo.points)).toEqual({ title: "S2 tidak mengirim data", action: null });
  });
});
