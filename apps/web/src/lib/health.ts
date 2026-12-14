/**
 * Kesehatan sistem (D04 L-D4, W11): Indonesian names for the scheduled jobs, "x menit lalu"
 * and the phone-clock difference. Pure functions.
 */
import type { Schemas } from "./api/client";

export type SystemHealth = Schemas["SystemHealth"];
export type HealthJob = SystemHealth["jobs"][number];
export type EvaluateScope = Schemas["DemoEvaluateRequest"]["scope"];
export type EvaluateResult = Schemas["DemoEvaluateResult"];

const JOB_NAMES: Record<string, string> = {
  message_queue: "Kirim pesan",
  device_offline: "Cek perangkat offline",
  monthly_report: "Rekap bulanan",
  daily_evaluation: "Evaluasi harian 06.00",
  weekly_evaluation: "Evaluasi mingguan Senin 00.05",
};

/** An unknown job name is shown as it came. */
export function jobLabel(name: string): string {
  return JOB_NAMES[name] ?? name;
}

/** "5 detik lalu", "3 menit lalu", "2 jam lalu", "4 hari lalu" (never negative). */
export function relativeAgo(iso: string, nowMs: number): string {
  const s = Math.max(0, Math.round((nowMs - Date.parse(iso)) / 1000));
  if (s < 60) return `${s} detik lalu`;
  if (s < 3600) return `${Math.floor(s / 60)} menit lalu`;
  if (s < 86_400) return `${Math.floor(s / 3600)} jam lalu`;
  return `${Math.floor(s / 86_400)} hari lalu`;
}

/** Phone clock vs server clock: null within one minute, otherwise a sentence. */
export function clockSkewText(serverIso: string, phoneMs: number): string | null {
  const diffS = Math.round((phoneMs - Date.parse(serverIso)) / 1000);
  if (Math.abs(diffS) <= 60) return null;
  const m = Math.round(Math.abs(diffS) / 60);
  const span = m >= 120 ? `${Math.round(m / 60)} jam` : `${m} menit`;
  return `Jam HP ini ${diffS > 0 ? "lebih cepat" : "lebih lambat"} ${span} dari server.`;
}

export const SCOPE_LABEL: Record<EvaluateScope, string> = { daily: "Evaluasi harian", weekly: "Evaluasi mingguan", all: "Evaluasi keduanya" };

/** "Evaluasi keduanya: 1 baru, 0 diperbarui, 0 ditutup". */
export function evaluateText(r: EvaluateResult): string {
  return `${SCOPE_LABEL[r.scope]}: ${r.alerts_created} baru, ${r.alerts_updated} diperbarui, ${r.alerts_resolved} ditutup`;
}
