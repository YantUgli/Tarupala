"use client";

import { fmtDate, fmtDec, isoWeekBounds } from "@/lib/format";
import type { CatchWeeklySeries } from "@/lib/garden";

const VB_W = 200;
const VB_H = 64;
const TOP_PAD = 6;
const BOTTOM_PAD = 2;

/** "2026-W43" → "19 Okt" (Monday of the week, without the year). */
function weekStartLabel(week: string): string {
  return fmtDate(isoWeekBounds(week)[0]).replace(/ \d{4}$/, "");
}

/**
 * Responsive 9-week bar chart in the Kumbang tile (D06 layar 1): this week `primary`,
 * earlier weeks `chart-mid`, the limit as a dashed line, labels "19 Okt" and "Minggu ini"
 * on one crisp baseline without wrapping. No animation (D04 4.0). A hidden list carries
 * every value for screen readers.
 */
export function WeeklyChart({ series }: { series: CatchWeeklySeries }) {
  const n = series.weeks.length;
  const last = n - 1;
  const max = Math.max(series.threshold, ...series.average.map((v) => v ?? 0), 1);
  const ceiling = Math.ceil(max * 1.12);
  const plotH = VB_H - TOP_PAD - BOTTOM_PAD;
  const toY = (v: number) => TOP_PAD + plotH * (1 - Math.min(1, Math.max(0, v / ceiling)));

  const slot = n > 0 ? VB_W / n : VB_W;
  const barW = Math.max(6, slot * 0.62);
  const barOffset = (slot - barW) / 2;
  const thresholdY = toY(series.threshold);

  return (
    <figure data-testid="weekly-chart" className="mt-auto pt-3">
      <svg
        aria-hidden
        viewBox={`0 0 ${VB_W} ${VB_H}`}
        className="block h-[64px] w-full"
        preserveAspectRatio="none"
      >
        <line
          x1={0}
          x2={VB_W}
          y1={VB_H - BOTTOM_PAD}
          y2={VB_H - BOTTOM_PAD}
          stroke="var(--border)"
          strokeWidth={1}
        />
        {series.weeks.map((week, i) => {
          const val = series.average[i];
          if (val === null || val <= 0) return null;
          const y = toY(val);
          const h = Math.max(2, VB_H - BOTTOM_PAD - y);
          return (
            <rect
              key={week}
              x={i * slot + barOffset}
              y={y}
              width={barW}
              height={h}
              rx={2.5}
              fill={i === last ? "var(--primary)" : "var(--chart-mid)"}
            />
          );
        })}
        <line
          x1={0}
          x2={VB_W}
          y1={thresholdY}
          y2={thresholdY}
          stroke="var(--foreground)"
          strokeDasharray="4 4"
          strokeWidth={1.5}
        />
      </svg>
      <figcaption className="mt-1.5 flex items-center justify-between gap-2 text-label whitespace-nowrap">
        <span className="text-muted-foreground tabular">{n ? weekStartLabel(series.weeks[0]) : ""}</span>
        <span className="font-bold text-primary">Minggu ini</span>
      </figcaption>
      <ul className="sr-only">
        {series.weeks.map((week, i) => (
          <li key={week} data-testid={i === last ? "weekly-current" : undefined}>
            {i === last ? "Minggu ini" : `Minggu mulai ${weekStartLabel(week)}`}:{" "}
            {series.average[i] === null ? "tidak ada data" : `${fmtDec(series.average[i]!)} ekor per perangkap`}
          </li>
        ))}
      </ul>
    </figure>
  );
}
