/**
 * "Keadaan kebun" (L-B1): what the Beranda shows for beetles, rain and peat, read from the
 * one polled overview. Pure functions, so every layout (phone, desktop, stage) agrees.
 */
import type { Overview, Schemas } from "./api/client";

type Point = Overview["points"][number];
export type CatchWeeklySeries = Schemas["CatchWeeklySeries"];

/** Fallback when settings cannot be read (ICS has no getSettings): the demo value (SettingsDemo). */
export const DEFAULT_PEAT_LIMIT_CM = 40;
/** The peat scale runs 0–50 cm (D01/D06), or further when the limit or a reading is deeper. */
export function peatScaleMax(limit: number, depth: number | null): number {
  return Math.max(50, Math.ceil((Math.max(limit, depth ?? 0) + 5) / 10) * 10);
}

export function sentinels(o: Overview): Point[] {
  return o.points.filter((p) => p.kind === "sentinel" && p.catch);
}

export function garden(o: Overview) {
  const traps = sentinels(o);
  const rain = o.points.find((p) => p.kind === "rain_gauge" && p.rain) ?? null;
  const peat = o.points.find((p) => p.kind === "peat_well" && p.peat) ?? null;
  return {
    catch: o.catch,
    traps,
    // The average includes every counted sentinel: simulated if any of them is (K9).
    catchSimulated: traps.some((p) => p.is_simulated),
    top: traps.reduce<Point | null>((best, p) => (!best || p.catch!.week_to_date > best.catch!.week_to_date ? p : best), null),
    rain,
    peat,
    offline: o.points.filter((p) => p.is_offline),
  };
}

/**
 * The series is loaded once; the overview is polled. When the series' last week is the
 * overview's current week, its average and per-sentinel values are replaced by the overview's,
 * so the "Minggu ini" bar never lags behind during the demo (W03 langkah 3, no extra requests).
 */
export function withCurrentWeek(series: CatchWeeklySeries, o: Overview): CatchWeeklySeries {
  const last = series.weeks.length - 1;
  if (last < 0 || series.weeks[last] !== o.catch.week) return series;
  const average = [...series.average];
  average[last] = o.catch.avg_per_trap;
  return {
    ...series,
    threshold: o.catch.threshold,
    average,
    sentinels: series.sentinels.map((s) => {
      const point = o.points.find((p) => p.id === s.monitoring_point_id);
      if (!point?.catch) return s;
      const values = [...s.values];
      values[last] = point.catch.week_to_date;
      return { ...s, values };
    }),
  };
}
