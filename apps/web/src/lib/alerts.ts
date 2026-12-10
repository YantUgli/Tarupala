/**
 * Display text for alert cards (D03, decided by Bryant 10 Dec 2026): a short title and one
 * action sentence per alert type. This is screen text only: `title` from the API and the
 * WhatsApp templates are unchanged. Types without an entry fall back to the API title.
 */
import type { Overview, Schemas } from "./api/client";

export type AlertSummary = Overview["open_alerts"]["items"][number];
export type AlertLevel = Schemas["AlertLevel"];
type Point = Overview["points"][number];

const LEVEL_ORDER: Record<AlertLevel, number> = { red: 0, yellow: 1, info: 2 };

/** Red → yellow → info (D04 5d.4); within a level the newest first. */
export function sortAlerts(items: readonly AlertSummary[]): AlertSummary[] {
  return [...items].sort(
    (a, b) => LEVEL_ORDER[a.level] - LEVEL_ORDER[b.level] || b.opened_at.localeCompare(a.opened_at),
  );
}

/**
 * Sentinel with the highest catch this week: the place to check first for a cooperative-wide
 * catch alert (docs/04 8a `top_point`). AlertSummary has no evidence, so it is read from the
 * overview points the alert was computed from.
 */
export function topSentinel(points: readonly Point[]): Point | null {
  let best: Point | null = null;
  for (const p of points) {
    if (!p.catch) continue;
    if (!best || p.catch.week_to_date > best.catch!.week_to_date) best = p;
  }
  return best;
}

export type AlertText = { title: string; action: string | null };

/** Short title + action sentence (D03 table); unknown types keep the API title, no action. */
export function alertText(alert: AlertSummary, points: readonly Point[]): AlertText {
  switch (alert.type) {
    case "census_red":
      return {
        title: "Banyak pokok terserang",
        action: alert.block_code ? `Kendalikan kumbang di blok ${alert.block_code}` : "Kendalikan kumbang di blok yang disensus",
      };
    case "peat_water_low":
      return {
        title: "Air gambut turun",
        action: alert.monitoring_point_code
          ? `Periksa sekat kanal dekat ${alert.monitoring_point_code}`
          : "Periksa sekat kanal dekat sumur pantau",
      };
    case "catch_yellow": {
      const place = alert.monitoring_point_code ?? topSentinel(points)?.code;
      return {
        title: "Kumbang banyak tertangkap",
        action: place ? `Cek pucuk tanaman dekat ${place}` : "Cek pucuk tanaman di sekitar perangkap",
      };
    }
    default:
      return { title: alert.title, action: null };
  }
}

export const LEVEL_WORD: Record<AlertLevel, string> = { red: "Merah", yellow: "Kuning", info: "Pemberitahuan" };

/** "3 hal perlu dicek" / "Tidak ada yang perlu dicek" (L-B1). */
export function checkHeading(count: number): string {
  return count > 0 ? `${count} hal perlu dicek` : "Tidak ada yang perlu dicek";
}

export function alertHref(id: string): string {
  return `/dasbor/peringatan/${id}`;
}
