/**
 * Rekap bulanan (D04 L-R1/L-R2, W06): month arithmetic and the words of the report.
 * The report itself is getMonthlyReportData, loaded once per month (no polling).
 */
"use client";

import { useEffect, useState } from "react";
import { flushSync } from "react-dom";
import type { Schemas } from "./api/client";
import { localDate } from "./format";

export type MonthlyReport = Schemas["MonthlyReportData"];
export type ReportAlert = MonthlyReport["alerts"][number];

/** "2026-12" + 1 → "2027-01". */
export function shiftPeriod(period: string, months: number): string {
  const [y, m] = period.split("-").map(Number);
  const index = y * 12 + (m - 1) + months;
  return `${Math.floor(index / 12)}-${String((index % 12) + 1).padStart(2, "0")}`;
}

/** The current month in the cooperative's zone, from the server clock when known. */
export function currentPeriod(nowIso: string, timeZone: string): string {
  return localDate(nowIso, timeZone).slice(0, 7);
}

/** K22: an alert still open at the end of the month is written "belum ditindaklanjuti". */
export function followUpWord(a: ReportAlert): string {
  return a.follow_up === "resolved" ? "Sudah ditutup" : "Belum ditindaklanjuti";
}

/** Any sentinel of the month's catch is simulated: the catch total carries the label (K9). */
export function catchInvolvesSimulated(r: MonthlyReport): boolean {
  return r.catch_weekly.sentinels.some((s) => s.is_simulated);
}

/**
 * True while the browser prints. The layout switches to the full tables in the same render
 * (flushSync), so printing from a phone also gets everything, not the closed folds.
 */
export function usePrinting(): boolean {
  const [printing, setPrinting] = useState(false);
  useEffect(() => {
    const on = () => flushSync(() => setPrinting(true));
    const off = () => setPrinting(false);
    window.addEventListener("beforeprint", on);
    window.addEventListener("afterprint", off);
    return () => {
      window.removeEventListener("beforeprint", on);
      window.removeEventListener("afterprint", off);
    };
  }, []);
  return printing;
}
