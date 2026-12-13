"use client";

import { fmtDate, fmtIsoWeek, fmtNum, isoWeekBounds } from "@/lib/format";
import { cn } from "@/lib/utils";

/** Round the top of the axis up to a tidy tick so bars and the limit line both fit. */
export function axisCeiling(threshold: number, values: readonly (number | null)[]): number {
  const max = Math.max(threshold * 1.2, ...values.map((v) => (v ?? 0) * 1.05));
  const step = max <= 20 ? 5 : 10;
  return Math.max(step, Math.ceil(max / step) * step);
}

function ticks(ceiling: number): number[] {
  const step = ceiling <= 20 ? 5 : 10;
  const out: number[] = [];
  for (let v = 0; v <= ceiling; v += step) out.push(v);
  return out;
}

/** "2026-W51" → "14–20 Des 2026" without the year: "14–20 Des". */
function weekLabel(week: string): string {
  return fmtIsoWeek(week).replace(/ \d{4}$/, "");
}

/** First day of the week as "19 Okt" for the axis. */
function weekStart(week: string): string {
  return fmtDate(isoWeekBounds(week)[0]).replace(/ \d{4}$/, "");
}

export type CatchBarsProps = {
  weeks: readonly string[];
  values: readonly (number | null)[];
  threshold: number;
  ceiling: number;
  /** Height of the plot area, e.g. "h-[220px]". */
  plotClass: string;
  /** Tap a bar to read its week (phone and wide chart). Without it the chart is decorative. */
  onSelect?: (index: number) => void;
  selected?: number | null;
  /** Direct value labels on the peak and on this week (D04 L-G1 a). */
  valueLabels?: boolean;
  axisLabels?: boolean;
  /** Caption "simulasi" under this week's label, stage only (own class, not text-badge). */
  stageSimCaption?: boolean;
  unit?: string;
};

/**
 * Bar chart of one weekly series with the limit as a dashed line (RR8: position and length,
 * no pie/gauge). This week is `primary`, earlier weeks `chart-mid`; bars above the limit keep
 * the same neutral colours (principle 3). Bars are buttons when `onSelect` is given.
 */
export function CatchBars({
  weeks,
  values,
  threshold,
  ceiling,
  plotClass,
  onSelect,
  selected = null,
  valueLabels = false,
  axisLabels = true,
  stageSimCaption = false,
  unit = "ekor per perangkap",
}: CatchBarsProps) {
  const n = weeks.length;
  const last = n - 1;
  const pct = (v: number) => `${Math.min(100, Math.max(0, (v / ceiling) * 100))}%`;
  let peak = -1;
  values.forEach((v, i) => {
    if (v !== null && (peak < 0 || v > (values[peak] ?? -1))) peak = i;
  });
  const labelled = (i: number) => valueLabels && values[i] !== null && (i === last || i === peak);
  const mid = n > 4 ? Math.floor(last / 2) : -1;

  return (
    <div data-testid="catch-bars" className="flex gap-2">
      {axisLabels && (
        <div aria-hidden className={cn("relative w-7 shrink-0 text-label text-muted-foreground tabular", plotClass)}>
          {ticks(ceiling).map((t) => (
            <span key={t} className="absolute right-0 translate-y-1/2 leading-none" style={{ bottom: pct(t) }}>
              {t}
            </span>
          ))}
        </div>
      )}
      <div className="min-w-0 flex-1">
        <div className={cn("relative border-b-2 border-border", plotClass)}>
          {ticks(ceiling)
            .filter((t) => t > 0)
            .map((t) => (
              <div key={t} aria-hidden className="absolute inset-x-0 border-t border-border" style={{ bottom: pct(t) }} />
            ))}
          <div className="absolute inset-0 flex items-end gap-[3%] px-[1%]">
            {weeks.map((week, i) => {
              const v = values[i];
              const isLast = i === last;
              const text = v === null ? "tidak ada data" : `${fmtNum(v)} ${unit}`;
              const bar = (
                <>
                  {labelled(i) && (
                    <span className="absolute bottom-full left-1/2 mb-1 -translate-x-1/2 bg-card px-0.5 text-label font-bold whitespace-nowrap tabular">
                      {fmtNum(v!)}
                    </span>
                  )}
                  <span
                    aria-hidden
                    className={cn(
                      "block h-full w-full rounded-t-sm",
                      isLast ? "bg-primary" : "bg-chart-mid",
                      selected === i && "outline-2 outline-offset-2 outline-foreground",
                    )}
                  />
                </>
              );
              const style = { height: v === null ? "0%" : pct(v), minHeight: v !== null && v > 0 ? 2 : 0 };
              const common = "relative min-w-0 flex-1";
              return onSelect ? (
                <button
                  key={week}
                  type="button"
                  onClick={() => onSelect(i)}
                  aria-pressed={selected === i}
                  aria-label={`${isLast ? "Minggu ini, " : ""}minggu ${weekLabel(week)}: ${text}`}
                  data-testid={isLast ? "bar-current" : "bar"}
                  data-week={week}
                  className={cn(common, "cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring")}
                  style={style}
                >
                  {bar}
                </button>
              ) : (
                <div key={week} aria-hidden data-week={week} className={common} style={style}>
                  {bar}
                </div>
              );
            })}
          </div>
          <div aria-hidden className="absolute inset-x-0 border-t-2 border-dashed border-foreground" style={{ bottom: pct(threshold) }}>
            {valueLabels && <span className="absolute bottom-1 left-0 text-label font-bold">batas {fmtNum(threshold)}</span>}
          </div>
        </div>
        {axisLabels && n > 0 && (
          <div aria-hidden className="mt-1.5 flex items-start justify-between gap-2 text-label whitespace-nowrap text-muted-foreground tabular">
            <span>{weekStart(weeks[0])}</span>
            {mid > 0 && <span>{weekStart(weeks[mid])}</span>}
            <span className="text-right font-bold text-primary">
              Minggu ini
              {stageSimCaption && <span className="sim-label-stage block text-foreground">simulasi</span>}
            </span>
          </div>
        )}
      </div>
    </div>
  );
}
