"use client";

import { Bar, BarChart, Cell, ReferenceLine, YAxis } from "recharts";
import { fmtDate, fmtDec, isoWeekBounds } from "@/lib/format";
import type { CatchWeeklySeries } from "@/lib/garden";

const WIDTH = 156;
const HEIGHT = 60;

/** "2026-W43" → "19 Okt" (Monday of the week, without the year). */
function weekStartLabel(week: string): string {
  return fmtDate(isoWeekBounds(week)[0]).replace(/ \d{4}$/, "");
}

/**
 * Small 9-week chart in the Kumbang tile (D06 layar 1): this week `primary`, earlier weeks
 * `chart-mid`, the limit as a dashed line, labels "19 Okt" and "Minggu ini" only (RR8).
 * No animation (numbers that change are not animated, D04 4.0). A hidden list carries every
 * value for screen readers, since the bars have no labels.
 */
export function WeeklyChart({ series }: { series: CatchWeeklySeries }) {
  const last = series.weeks.length - 1;
  const data = series.weeks.map((week, i) => ({ week, avg: series.average[i] }));
  const max = Math.max(series.threshold, ...series.average.map((v) => v ?? 0));
  return (
    <figure data-testid="weekly-chart" className="mt-auto pt-2">
      <BarChart width={WIDTH} height={HEIGHT} data={data} margin={{ top: 4, right: 0, bottom: 0, left: 0 }} barCategoryGap="22%" accessibilityLayer={false}>
        <YAxis hide domain={[0, Math.ceil(max * 1.08)]} />
        <ReferenceLine y={series.threshold} stroke="var(--foreground)" strokeDasharray="4 4" strokeWidth={1.5} ifOverflow="extendDomain" />
        <Bar dataKey="avg" isAnimationActive={false} radius={[2, 2, 0, 0]}>
          {data.map((d, i) => (
            <Cell key={d.week} fill={i === last ? "var(--primary)" : "var(--chart-mid)"} />
          ))}
        </Bar>
      </BarChart>
      <figcaption className="mt-1 flex justify-between text-label">
        <span className="text-muted-foreground">{series.weeks.length ? weekStartLabel(series.weeks[0]) : ""}</span>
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
