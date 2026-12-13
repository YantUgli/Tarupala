"use client";

import { useState } from "react";
import { ModuleIcon } from "@/components/home/module-icon";
import { SimBadge } from "@/components/sim-badge";
import { Button } from "@/components/ui/button";
import { useLiveRainSeries } from "@/lib/api/queries";
import type { Schemas } from "@/lib/api/client";
import { fmtDate, fmtDec } from "@/lib/format";
import { useSession } from "@/lib/session/context";
import { cn } from "@/lib/utils";

/** Days shown (D04 L-G2: getRainDailySeries?days=30). */
export const RAIN_DAYS = 30;

type Series = Schemas["RainDailySeries"];
type Gauge = Series["gauges"][number];

const mm = (v: number | null) => (v === null ? "tidak ada data" : `${fmtDec(v)} mm`);
const shortDate = (d: string) => fmtDate(d).replace(/ \d{4}$/, "");

/** Today (last day) and the last 7 days; a missing day counts as nothing but is not 0 in the bars. */
export function rainTotals(g: Gauge): { today: number | null; week: number | null } {
  const today = g.values_mm[g.values_mm.length - 1] ?? null;
  const last7 = g.values_mm.slice(-7).filter((v): v is number => v !== null);
  return { today, week: last7.length ? Math.round(last7.reduce((a, v) => a + v, 0) * 100) / 100 : null };
}

function ceiling(values: readonly (number | null)[]): number {
  const max = Math.max(0, ...values.map((v) => v ?? 0));
  const step = max <= 10 ? 2 : max <= 40 ? 5 : 10;
  return Math.max(step, Math.ceil(max / step) * step);
}

/** One bar per day. A day without data (`null`) is an empty slot with a dash, never a 0 mm bar. */
function RainBars({ days, values, selected, onSelect }: { days: string[]; values: (number | null)[]; selected: number; onSelect: (i: number) => void }) {
  const top = ceiling(values);
  const last = days.length - 1;
  return (
    <div data-testid="rain-chart" className="flex gap-2">
      <div aria-hidden className="relative h-[180px] w-8 shrink-0 text-label text-muted-foreground tabular">
        {[0, top / 2, top].map((t) => (
          <span key={t} className="absolute right-0 translate-y-1/2 leading-none" style={{ bottom: `${(t / top) * 100}%` }}>
            {fmtDec(t, t % 1 ? 1 : 0)}
          </span>
        ))}
      </div>
      <div className="min-w-0 flex-1">
        <div className="relative h-[180px] border-b-2 border-border">
          <div aria-hidden className="absolute inset-x-0 top-0 border-t border-border" />
          <div aria-hidden className="absolute inset-x-0 top-1/2 border-t border-border" />
          <div className="absolute inset-0 flex items-end gap-[2px]">
            {days.map((day, i) => {
              const v = values[i];
              return (
                <button
                  key={day}
                  type="button"
                  onClick={() => onSelect(i)}
                  aria-pressed={selected === i}
                  aria-label={`${i === last ? "Hari ini, " : ""}${shortDate(day)}: ${mm(v)}`}
                  data-testid={i === last ? "rain-bar-today" : "rain-bar"}
                  data-day={day}
                  data-empty={v === null ? "true" : undefined}
                  className="relative flex h-full min-w-0 flex-1 cursor-pointer items-end focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-ring"
                >
                  {v === null ? (
                    <span aria-hidden className="absolute inset-x-0 bottom-0 border-b-2 border-dotted border-muted-foreground" />
                  ) : (
                    <span
                      aria-hidden
                      data-mm={v}
                      className={cn("block w-full rounded-t-sm bg-module-rain", selected === i && "outline-2 outline-offset-1 outline-foreground")}
                      style={{ height: `${(v / top) * 100}%`, minHeight: v > 0 ? 2 : 0 }}
                    />
                  )}
                </button>
              );
            })}
          </div>
        </div>
        <div aria-hidden className="mt-1.5 flex justify-between text-label text-muted-foreground tabular">
          <span>{shortDate(days[0])}</span>
          <span className="font-bold text-foreground">Hari ini</span>
        </div>
      </div>
    </div>
  );
}

function RainTable({ series }: { series: Series }) {
  return (
    <div className="overflow-x-auto rounded-lg border border-border bg-card">
      <table data-testid="rain-table" className="w-full text-left text-body">
        <caption className="sr-only">Hujan harian dalam milimeter, tiap penakar</caption>
        <thead className="border-b border-border bg-muted text-label text-muted-foreground">
          <tr>
            <th scope="col" className="px-4 py-3 font-semibold whitespace-nowrap">Tanggal</th>
            {series.gauges.map((g) => (
              <th key={g.code} scope="col" className="px-4 py-3 text-right font-semibold whitespace-nowrap">
                {g.code} (mm)
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {[...series.days.keys()].reverse().map((i) => (
            <tr key={series.days[i]}>
              <th scope="row" className="px-4 py-2.5 font-normal whitespace-nowrap">{fmtDate(series.days[i])}</th>
              {series.gauges.map((g) => (
                <td key={g.code} className="px-4 py-2.5 text-right tabular">
                  {g.values_mm[i] === null ? <span className="text-muted-foreground">tidak ada data</span> : fmtDec(g.values_mm[i]!)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function GaugeCard({ series, gauge }: { series: Series; gauge: Gauge }) {
  const [picked, setPicked] = useState<number | null>(null);
  const last = series.days.length - 1;
  const index = picked ?? last;
  const t = rainTotals(gauge);
  return (
    <section data-testid={`rain-${gauge.code}`} className="rounded-lg border border-border bg-card p-4 lg:p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-body-lg font-bold">Penakar {gauge.code}</h3>
        {gauge.is_simulated && <SimBadge />}
      </div>
      <div className="mt-2 flex flex-wrap gap-x-8 gap-y-2">
        <p className="leading-none">
          <span data-testid="rain-today" className="text-metric font-extrabold tabular">{t.today === null ? "–" : fmtDec(t.today)}</span>{" "}
          <span className="text-body text-muted-foreground">mm hari ini</span>
        </p>
        <p className="leading-none self-end">
          <span data-testid="rain-week" className="text-title font-bold tabular">{t.week === null ? "–" : fmtDec(t.week)}</span>{" "}
          <span className="text-body text-muted-foreground">mm, 7 hari terakhir</span>
        </p>
      </div>
      <div className="mt-5">
        <RainBars days={series.days} values={gauge.values_mm} selected={index} onSelect={setPicked} />
      </div>
      <p data-testid="rain-readout" aria-live="polite" className="mt-3 text-body">
        <span className="font-bold">{index === last ? "Hari ini" : shortDate(series.days[index])}:</span> {mm(gauge.values_mm[index])}
      </p>
      <p className="text-label text-muted-foreground">Ketuk batang untuk melihat angkanya. Hari tanpa data bukan 0 mm.</p>
    </section>
  );
}

/** L-G2 "Hujan": daily mm for 30 days per gauge, reloaded when overview rain.today_mm changes. */
export function RainSection() {
  const { cooperative } = useSession();
  const query = useLiveRainSeries(cooperative.id, RAIN_DAYS);
  const [asTable, setAsTable] = useState(false);
  const series = query.data;
  return (
    <section id="hujan" data-testid="rain-section" aria-labelledby="rain-title" className="scroll-mt-4 space-y-4">
      <div className="flex items-center gap-3">
        <ModuleIcon module="rain" />
        <h2 id="rain-title" className="text-title-mobile lg:text-title">Hujan</h2>
      </div>
      {query.isPending ? (
        <div role="status" className="h-48 animate-pulse rounded-lg bg-muted"><span className="sr-only">Memuat hujan…</span></div>
      ) : !series ? (
        <p className="text-body">Grafik hujan belum bisa dimuat. Coba lagi sebentar.</p>
      ) : !series.gauges.length ? (
        <p className="text-body text-muted-foreground">Belum ada penakar hujan.</p>
      ) : (
        <>
          {series.gauges.map((g) => (
            <GaugeCard key={g.monitoring_point_id} series={series} gauge={g} />
          ))}
          <Button variant="secondary" aria-expanded={asTable} aria-controls="rain-table-box" onClick={() => setAsTable((v) => !v)}>
            {asTable ? "Sembunyikan tabel hujan" : "Lihat hujan sebagai tabel"}
          </Button>
          {asTable && (
            <div id="rain-table-box">
              <RainTable series={series} />
            </div>
          )}
        </>
      )}
    </section>
  );
}
