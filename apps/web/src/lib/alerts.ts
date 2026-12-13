/**
 * Display text for alert cards (D03, decided by Bryant 10 Dec 2026): a short title and one
 * action sentence per alert type. This is screen text only: `title` from the API and the
 * WhatsApp templates are unchanged. Types without an entry fall back to the API title.
 */
import type { Overview, Schemas } from "./api/client";
import { fmtDec, fmtNum } from "./format";

export type AlertSummary = Schemas["AlertSummary"];
export type AlertDetail = Schemas["AlertDetail"];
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

/** Alert id from /dasbor/peringatan/<id> or its /tutup screen (null on the list itself). */
export function alertIdFromPath(pathname: string): string | null {
  const m = /^\/dasbor\/peringatan\/([^/]+?)(?:\/tutup)?$/.exec(pathname);
  return m ? decodeURIComponent(m[1]) : null;
}

/** L-A3: the close form of an alert (phone: its own screen; desktop: inside the detail panel). */
export function closeHref(id: string): string {
  return `${alertHref(id)}/tutup`;
}

export function isClosePath(pathname: string): boolean {
  return /^\/dasbor\/peringatan\/[^/]+\/tutup$/.test(pathname);
}

/** L-A4: "Catat hasil cek", opened from an alert (its id and block fill in) or without one. */
export const RECORD_HREF = "/dasbor/catat";
export function recordHref(alertId?: string): string {
  return alertId ? `${RECORD_HREF}?alert=${encodeURIComponent(alertId)}` : RECORD_HREF;
}

/**
 * Who may close (K33, contract x-roles): manager, ICS and admin; an info notice only the admin
 * (the others get 403 auto_resolve_only). Field officers never. Already resolved: nobody.
 */
export function canClose(alert: Pick<AlertSummary, "level" | "status">, role: Schemas["Role"]): boolean {
  if (alert.status === "resolved" || role === "field_officer") return false;
  return alert.level !== "info" || role === "tarupala_admin";
}

/** "Sedang ditangani" only while the alert is still open, for the same people who may close it. */
export function canAcknowledge(alert: Pick<AlertSummary, "level" | "status">, role: Schemas["Role"]): boolean {
  return alert.status === "open" && canClose(alert, role);
}

export const STATUS_WORD: Record<Schemas["AlertStatus"], string> = {
  open: "Terbuka",
  acknowledged: "Sedang ditangani",
  resolved: "Selesai",
};

export const ACTION_TYPE_WORD: Record<Schemas["ActionType"], string> = {
  inspection: "Pengecekan",
  larvae_collection: "Larva dikumpulkan",
  breeding_site_destroyed: "Tempat berkembang biak dimusnahkan",
  insecticide_applied: "Insektisida diberikan",
  pheromone_replaced: "Feromon diganti",
  replanting: "Tanam ulang",
  trap_maintenance: "Perawatan perangkap",
  other: "Lainnya",
};

// ---------------------------------------------------------------------------------------
// Evidence (docs/04 Bagian 4): an open object in the contract, so every field is read
// defensively. Missing fields mean "not shown", never a made-up value.
// ---------------------------------------------------------------------------------------

type Evidence = Record<string, unknown>;
const num = (v: unknown): number | null => (typeof v === "number" && Number.isFinite(v) ? v : null);
const str = (v: unknown): string | null => (typeof v === "string" ? v : null);
const obj = (v: unknown): Evidence => (v && typeof v === "object" && !Array.isArray(v) ? (v as Evidence) : {});

export type EvidencePoint = { code: string; block: string | null; catch: number; simulated: boolean };

/** evidence.points[] of a catch alert (S1 13 fisik, S2–S4 simulasi). */
export function evidencePoints(evidence: Evidence): EvidencePoint[] {
  const raw = Array.isArray(evidence.points) ? evidence.points : [];
  return raw.flatMap((p) => {
    const o = obj(p);
    const code = str(o.code);
    const n = num(o.catch);
    return code && n !== null ? [{ code, block: str(o.block), catch: n, simulated: o.simulated === true }] : [];
  });
}

export type PeatReading = { measured_at: string; depth_cm: number };

/** evidence.readings[] of a peat alert, oldest first (AlertDetailPeatYellow: 36 then 37 cm). */
export function peatReadings(evidence: Evidence): PeatReading[] {
  const raw = Array.isArray(evidence.readings) ? evidence.readings : [];
  return raw
    .flatMap((r) => {
      const o = obj(r);
      const at = str(o.measured_at);
      const depth = num(o.depth_cm);
      return at && depth !== null ? [{ measured_at: at, depth_cm: depth }] : [];
    })
    .sort((a, b) => a.measured_at.localeCompare(b.measured_at));
}

/** The one main number of an alert with its limit (D04 L-A2 "10,3 / batas 10"). */
export type AlertMetric = { value: number; limit: number | null; unit: string; text: string };

/** One decimal everywhere ("10,3", "6,0"); peat depth like the Beranda ("37", "37,5"). */
function metric(value: number, limit: number | null, unit: string, whole = false): AlertMetric {
  return { value, limit, unit, text: whole ? fmtNum(value) : fmtDec(value) };
}

export function alertMetric(type: Schemas["AlertType"], evidence: Evidence): AlertMetric | null {
  const t = obj(evidence.thresholds);
  switch (type) {
    case "catch_yellow": {
      const value = num(evidence.avg_per_trap);
      return value === null ? null : metric(value, num(t.catch_yellow_per_trap_week), "ekor per perangkap");
    }
    case "census_red": {
      const by = Array.isArray(evidence.triggered_by) ? evidence.triggered_by : [];
      const palms = num(evidence.attacked_palms_per_ha);
      const fronds = num(evidence.damaged_frond_pct);
      if (palms !== null && (by.includes("attacked_palms_per_ha") || fronds === null)) {
        return metric(palms, num(t.census_red_palms_per_ha), "pokok terserang per ha");
      }
      return fronds === null ? null : metric(fronds, num(t.census_red_frond_pct), "% pelepah rusak");
    }
    case "peat_water_low": {
      const readings = Array.isArray(evidence.readings) ? evidence.readings : [];
      const value = num(obj(readings[readings.length - 1]).depth_cm);
      return value === null ? null : metric(value, num(t.peat_max_depth_cm), "cm di bawah permukaan", true);
    }
    default:
      return null;
  }
}

/** One plain sentence under the main number ("Rata-rata 4 perangkap minggu ini. …"). */
export function metricSentence(type: Schemas["AlertType"], evidence: Evidence): string | null {
  if (type === "catch_yellow") {
    const points = evidencePoints(evidence);
    const top = points.find((p) => p.code === str(evidence.top_point));
    if (!points.length) return null;
    return `Rata-rata ${points.length} perangkap minggu ini.${top ? ` Paling banyak di ${top.code}: ${top.catch} ekor.` : ""}`;
  }
  if (type === "peat_water_low") {
    const n = Array.isArray(evidence.readings) ? evidence.readings.length : 0;
    return n ? `${n} bacaan terakhir di bawah garis peringatan.` : null;
  }
  return null;
}

/**
 * "Yang harus dilakukan" (D04 L-A2): the same type map as the alert cards, as a full
 * instruction. A cooperative-wide catch alert names evidence.top_point and its block.
 */
export function alertTodo(alert: AlertDetail, points: readonly Point[]): string | null {
  if (alert.type === "catch_yellow") {
    const top = evidencePoints(alert.evidence).find((p) => p.code === str(alert.evidence.top_point));
    if (top) return `Cek pucuk tanaman di dekat ${top.code}${top.block ? `, blok ${top.block}` : ""}, minggu ini. Lalu catat hasilnya.`;
  }
  const { action } = alertText(alert, points);
  return action ? `${action}. Lalu catat hasilnya.` : null;
}
