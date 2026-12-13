"use client";

import { useEffect, useState } from "react";
import { AboveThresholdBadge } from "@/components/home/badges";
import { SimBadge } from "@/components/sim-badge";
import { PageSkeleton } from "@/components/states/skeleton";
import { Button } from "@/components/ui/button";
import { useLiveCatchSeries, useOverview } from "@/lib/api/queries";
import { fmtDec, fmtIsoWeek, fmtNum } from "@/lib/format";
import { withCurrentWeek, type CatchWeeklySeries } from "@/lib/garden";
import { useSession } from "@/lib/session/context";
import { useStage } from "@/lib/stage";
import { DESKTOP_QUERY, useMediaQuery } from "@/lib/use-media-query";
import { axisCeiling, CatchBars } from "./catch-bars";
import { PeatSection } from "./peat-section";
import { RainSection } from "./rain-section";

/** Weeks shown (D04 L-G1: getCatchWeeklySeries?weeks=9). */
export const CHART_WEEKS = 9;

type Sentinel = CatchWeeklySeries["sentinels"][number];

/** Sentinel code → "blok B3", read from the polled overview (no extra request). */
type BlockOf = (s: Sentinel) => string | null;

const avgText = (v: number | null) => (v === null ? "—" : fmtDec(v));
const valueText = (v: number | null) => (v === null ? "—" : fmtNum(v));

/** Strictly above the limit, like the alert rule ("lebih dari"); a neutral marker, not an alert. */
const above = (v: number | null, threshold: number) => v !== null && v > threshold;

export const ALL_OFFLINE_TEXT = "Belum ada rata-rata: semua perangkap offline";

/**
 * True when every sentinel is offline this week (overview.catch.offline_points lists them all)
 * and so there is no average. Then "tidak ada data" would mislead: the table still has numbers.
 */
export function allTrapsOffline(series: CatchWeeklySeries, offlinePoints: string[] | undefined): boolean {
  const last = series.weeks.length - 1;
  if (last < 0 || series.average[last] !== null || !series.sentinels.length || !offlinePoints) return false;
  return series.sentinels.every((s) => offlinePoints.includes(s.code));
}

function WeekReadout({ series, index, allOffline }: { series: CatchWeeklySeries; index: number; allOffline: boolean }) {
  const last = series.weeks.length - 1;
  const avg = series.average[index];
  return (
    <p data-testid="week-readout" aria-live="polite" className="text-body">
      <span className="font-bold">{index === last ? "Minggu ini" : `Minggu ${fmtIsoWeek(series.weeks[index])}`}:</span>{" "}
      {avg === null ? (allOffline && index === last ? ALL_OFFLINE_TEXT : "tidak ada data") : `${fmtDec(avg)} ekor per perangkap`}
      <span className="block text-label text-muted-foreground tabular">
        {series.sentinels.map((s) => `${s.code}: ${valueText(s.values[index])}`).join(" · ")}
      </span>
    </p>
  );
}

/** "Per perangkap, minggu ini": one row per sentinel with block, SIMULASI and the neutral marker. */
function PerTrapList({ series, blockOf }: { series: CatchWeeklySeries; blockOf: BlockOf }) {
  const last = series.weeks.length - 1;
  return (
    <ul data-testid="per-trap" className="divide-y divide-border rounded-lg border border-border bg-card">
      {series.sentinels.map((s) => {
        const v = s.values[last];
        const block = blockOf(s);
        const marker = above(v, series.threshold);
        // Two badges plus the number do not fit one line on stage: the badges take a line below.
        const both = marker && s.is_simulated;
        const badges = (
          <>
            {marker && <AboveThresholdBadge />}
            {s.is_simulated && <SimBadge />}
          </>
        );
        const value = (
          <p className="min-w-[4.5rem] text-right whitespace-nowrap">
            <span className="text-heading tabular">{valueText(v)}</span> <span className="text-body text-muted-foreground">ekor</span>
          </p>
        );
        return (
          <li key={s.code} data-testid={`per-trap-${s.code}`} className="flex flex-wrap items-center gap-x-3 gap-y-2 px-4 py-3">
            <div className="mr-auto">
              <p className="text-body-lg font-bold">{s.code}</p>
              {block && <p className="text-label text-muted-foreground">blok {block}</p>}
            </div>
            {both ? (
              <>
                {value}
                <div className="flex basis-full flex-wrap items-center gap-2">{badges}</div>
              </>
            ) : (
              <>
                {badges}
                {value}
              </>
            )}
          </li>
        );
      })}
    </ul>
  );
}

/** Table week × sentinel (aria: the same numbers as the bars, D03b). */
function WeekTable({ series }: { series: CatchWeeklySeries }) {
  const last = series.weeks.length - 1;
  return (
    <div className="overflow-x-auto rounded-lg border border-border bg-card">
      <table data-testid="week-table" className="w-full text-left text-body">
        <caption className="sr-only">Tangkapan kumbang per minggu: rata-rata dan tiap sentinel, ekor per perangkap</caption>
        <thead className="border-b border-border bg-muted text-label text-muted-foreground">
          <tr>
            <th scope="col" className="px-4 py-3 font-semibold whitespace-nowrap">Minggu</th>
            <th scope="col" className="px-4 py-3 text-right font-semibold whitespace-nowrap">Rata-rata</th>
            {series.sentinels.map((s) => (
              <th key={s.code} scope="col" className="px-4 py-3 text-right font-semibold whitespace-nowrap">
                {s.code}
                {s.is_simulated && <span className="block text-badge font-bold uppercase">simulasi</span>}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {series.weeks.map((week, i) => (
            <tr key={week} className={i === last ? "bg-primary-subtle font-semibold" : undefined}>
              <th scope="row" className="px-4 py-2.5 font-normal whitespace-nowrap">
                {i === last ? "Minggu ini" : fmtIsoWeek(week).replace(/ \d{4}$/, "")}
              </th>
              <td className="px-4 py-2.5 text-right tabular">{avgText(series.average[i])}</td>
              {series.sentinels.map((s) => (
                <td key={s.code} className="px-4 py-2.5 text-right tabular">
                  {valueText(s.values[i])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** The average card: this week's number + limit, the bars, and the line that explains the tap. */
function AverageCard({
  series,
  simulated,
  plotClass,
  selected,
  onSelect,
  allOffline,
  stage = false,
}: {
  series: CatchWeeklySeries;
  simulated: boolean;
  plotClass: string;
  selected: number | null;
  onSelect: (i: number) => void;
  allOffline: boolean;
  stage?: boolean;
}) {
  const last = series.weeks.length - 1;
  const current = series.average[last] ?? null;
  const ceiling = axisCeiling(series.threshold, series.average);
  return (
    <section data-testid="catch-card" className="rounded-lg border border-border bg-card p-4 lg:p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-body-lg font-bold">Rata-rata per perangkap</h2>
        {simulated && <SimBadge />}
      </div>
      <p className="mt-2 flex flex-wrap items-baseline gap-x-3 leading-none">
        <span data-testid="chart-avg" className="text-metric font-extrabold tabular">{avgText(current)}</span>
        <span className="text-body text-muted-foreground">ekor, minggu ini</span>
      </p>
      {allOffline && (
        <p data-testid="all-offline" className="mt-2 text-body">
          {ALL_OFFLINE_TEXT}
        </p>
      )}
      <p className="mt-2 text-body">
        Batas <span className="font-bold tabular">{fmtNum(series.threshold)}</span> ekor per perangkap per minggu.
        {above(current, series.threshold) && <span className="ml-2 align-middle"><AboveThresholdBadge /></span>}
      </p>
      <div className="mt-5">
        <CatchBars
          weeks={series.weeks}
          values={series.average}
          threshold={series.threshold}
          ceiling={ceiling}
          plotClass={plotClass}
          onSelect={stage ? undefined : onSelect}
          selected={selected}
          valueLabels
          stageSimCaption={stage && simulated}
        />
      </div>
      {!stage && (
        <div className="mt-4 space-y-1">
          <WeekReadout series={series} index={selected ?? last} allOffline={allOffline} />
          <p className="text-label text-muted-foreground">
            {simulated ? "Sebagian data simulasi. " : ""}Ketuk batang untuk melihat angkanya.
          </p>
        </div>
      )}
    </section>
  );
}

/** One small chart per sentinel, all on the same axis so heights compare (D04 L-G1 desktop). */
function SentinelSmalls({ series, blockOf, ceiling }: { series: CatchWeeklySeries; blockOf: BlockOf; ceiling: number }) {
  return (
    <div data-testid="sentinel-charts" className="grid grid-cols-4 gap-4">
      {series.sentinels.map((s) => {
        const block = blockOf(s);
        return (
          <section key={s.code} data-testid={`sentinel-chart-${s.code}`} className="rounded-lg border border-border bg-card p-4">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-body-lg font-bold">
                {s.code}
                {block && <span className="ml-2 text-label font-normal text-muted-foreground">blok {block}</span>}
              </h3>
              {s.is_simulated ? <SimBadge /> : <span className="text-label text-muted-foreground">fisik</span>}
            </div>
            <div className="mt-3">
              <CatchBars weeks={series.weeks} values={s.values} threshold={series.threshold} ceiling={ceiling} plotClass="h-[120px]" axisLabels={false} />
            </div>
          </section>
        );
      })}
    </div>
  );
}

/** Mode panggung (D06, 15-proyektor-grafik + the per-sentinel table so K16 is visible). */
function StageView({ series, simulated, blockOf, allOffline }: { series: CatchWeeklySeries; simulated: boolean; blockOf: BlockOf; allOffline: boolean }) {
  const last = series.weeks.length - 1;
  const counted = series.sentinels.map((s) => s.values[last]);
  const sum = counted.every((v) => v !== null) ? counted.reduce<number>((a, v) => a + v!, 0) : null;
  // Show the sum only when it is the average on screen (a sentinel that stopped reporting is out of the average, K9).
  const avg = series.average[last];
  const showSum = sum !== null && avg !== null && Math.abs(sum / counted.length - avg) < 0.05;
  return (
    <div data-testid="charts-stage" className="grid grid-cols-[minmax(0,1fr)_620px] items-start gap-6">
      <div className="space-y-3">
        <h1 className="text-title font-bold leading-tight">Tangkapan kumbang</h1>
        <AverageCard series={series} simulated={simulated} plotClass="h-[250px]" selected={null} onSelect={() => {}} allOffline={allOffline} stage />
      </div>
      <div className="space-y-3">
        <h2 className="text-title font-bold leading-tight">Per perangkap, minggu ini</h2>
        <PerTrapList series={series} blockOf={blockOf} />
        <p data-testid="stage-average-sum" className="rounded-lg border border-border bg-card px-4 py-3 text-body-lg">
          {showSum && (
            <span className="tabular">
              ({counted.map((v) => fmtNum(v!)).join(" + ")}) ÷ {counted.length} ={" "}
            </span>
          )}
          <span className="font-bold tabular">{avgText(series.average[last])}</span> rata-rata
        </p>
      </div>
    </div>
  );
}

/**
 * L-G1 Grafik kumbang (all roles): phone (1 column, bars + per-trap list + "Lihat sebagai tabel"),
 * desktop (wide chart, four small charts on one axis, table) or Mode panggung. Loaded once and
 * reloaded only when overview.catch.avg_per_trap changes (K34, K43): no polling of its own.
 */
export function ChartsScreen() {
  const { cooperative } = useSession();
  const overview = useOverview(cooperative.id);
  const query = useLiveCatchSeries(cooperative.id, CHART_WEEKS);
  const desktop = useMediaQuery(DESKTOP_QUERY);
  const stage = useStage();
  const [selected, setSelected] = useState<number | null>(null);
  const [asTable, setAsTable] = useState(false);

  const ready = Boolean(query.data) && !stage;
  // /dasbor/grafik#hujan and #gambut (Beranda rows): the sections exist only after the catch
  // series is in, so the browser's own jump on load would miss them.
  useEffect(() => {
    if (!ready) return;
    const id = window.location.hash.slice(1);
    if (id === "hujan" || id === "gambut") document.getElementById(id)?.scrollIntoView();
  }, [ready]);

  if (query.isPending || overview.isPending) return <PageSkeleton label="Memuat grafik…" />;
  if (!query.data) return <p className="text-body">Grafik belum bisa dimuat. Coba lagi sebentar.</p>;
  const series = overview.data ? withCurrentWeek(query.data, overview.data) : query.data;
  const simulated = series.sentinels.some((s) => s.is_simulated);
  const blockOf: BlockOf = (s) => overview.data?.points.find((p) => p.id === s.monitoring_point_id)?.block_code ?? null;

  const allOffline = allTrapsOffline(series, overview.data?.catch.offline_points);

  if (!series.weeks.length) return <p className="text-body">Belum ada data tangkapan.</p>;
  if (stage) return <StageView series={series} simulated={simulated} blockOf={blockOf} allOffline={allOffline} />;

  if (desktop) {
    const all = series.sentinels.flatMap((s) => s.values);
    return (
      <div className="mx-auto max-w-[1360px] space-y-5">
        <h1 className="text-title">Tangkapan kumbang</h1>
        <AverageCard series={series} simulated={simulated} plotClass="h-[260px]" selected={selected} onSelect={setSelected} allOffline={allOffline} />
        <h2 className="text-heading">Per sentinel</h2>
        <SentinelSmalls series={series} blockOf={blockOf} ceiling={axisCeiling(series.threshold, all)} />
        <h2 className="text-heading">Minggu × sentinel</h2>
        <WeekTable series={series} />
        <RainSection />
        <PeatSection />
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <h1 className="text-title-mobile">Tangkapan kumbang</h1>
      <AverageCard series={series} simulated={simulated} plotClass="h-[200px]" selected={selected} onSelect={setSelected} allOffline={allOffline} />
      <h2 className="text-heading">Per perangkap, minggu ini</h2>
      <PerTrapList series={series} blockOf={blockOf} />
      <Button variant="secondary" aria-expanded={asTable} aria-controls="catch-table" onClick={() => setAsTable((v) => !v)}>
        {asTable ? "Sembunyikan tabel" : "Lihat sebagai tabel"}
      </Button>
      {asTable && (
        <div id="catch-table">
          <WeekTable series={series} />
        </div>
      )}
      <RainSection />
      <PeatSection />
    </div>
  );
}
