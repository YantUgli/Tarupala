"use client";

import { ModuleIcon } from "@/components/home/module-icon";
import { PeatZoneChip } from "@/components/home/badges";
import { PeatScale } from "@/components/home/peat-scale";
import { SimBadge } from "@/components/sim-badge";
import type { Overview, Schemas } from "@/lib/api/client";
import { useLivePeatSeries, useOverview } from "@/lib/api/queries";
import { DEFAULT_TZ, fmtClock, fmtDate, fmtNum, localDate, tzAbbr } from "@/lib/format";
import { peatScaleMax } from "@/lib/garden";
import { useSession } from "@/lib/session/context";

/** Hours shown (D04 L-G2: getPeatDepthSeries?hours=48). */
export const PEAT_HOURS = 48;

type Series = Schemas["PeatDepthSeries"];
const W = 420;
const H = 260;
const PAD = { l: 36, r: 10, t: 12, b: 30 };

/** Axis top-to-bottom: 0 at the top, depth grows downward (like the well). */
function depthMax(s: Series): number {
  const deepest = Math.max(s.max_depth_cm, ...s.readings.map((r) => r.depth_cm));
  return Math.max(10, Math.ceil((deepest + 5) / 10) * 10);
}

/**
 * Water depth line over the last 48 h. The two dashed reference lines come from the response
 * (`warning_line_cm`, `max_depth_cm`), not from numbers in the code. Only neutral colours:
 * the zone is the state of the reading and alerts are shown elsewhere (D01/D04).
 */
function DepthLine({ series, timeZone }: { series: Series; timeZone: string }) {
  const rs = series.readings;
  const end = rs.length ? Date.parse(rs[rs.length - 1].measured_at) : 0;
  const start = end - PEAT_HOURS * 3600_000;
  const top = depthMax(series);
  const x = (t: number) => PAD.l + ((t - start) / (end - start)) * (W - PAD.l - PAD.r);
  const y = (d: number) => PAD.t + (d / top) * (H - PAD.t - PAD.b);
  const pts = rs.map((r) => `${x(Date.parse(r.measured_at)).toFixed(1)},${y(r.depth_cm).toFixed(1)}`);
  const lines = [
    { cm: series.warning_line_cm, label: `peringatan ${fmtNum(series.warning_line_cm)} cm`, id: "warning" },
    { cm: series.max_depth_cm, label: `batas ${fmtNum(series.max_depth_cm)} cm`, id: "max" },
  ];
  const ticks = [0, top / 2, top];
  const lastReading = rs[rs.length - 1];
  const stamp = (t: number) => `${fmtDate(localDate(new Date(t).toISOString(), timeZone)).replace(/ \d{4}$/, "")} ${fmtClock(new Date(t).toISOString(), timeZone)}`;
  return (
    <svg
      data-testid="peat-line"
      role="img"
      viewBox={`0 0 ${W} ${H}`}
      className="mx-auto h-auto w-full max-w-[720px]"
      aria-label={`Muka air ${series.code} ${PEAT_HOURS} jam terakhir, kedalaman ke bawah, garis peringatan ${fmtNum(series.warning_line_cm)} cm, batas ${fmtNum(series.max_depth_cm)} cm${
        lastReading ? `, terakhir ${fmtNum(lastReading.depth_cm)} cm` : ""
      }`}
    >
      {ticks.map((t) => (
        <g key={t}>
          <line x1={PAD.l} x2={W - PAD.r} y1={y(t)} y2={y(t)} className="stroke-border" strokeWidth={t === 0 ? 2 : 1} />
          <text x={PAD.l - 6} y={y(t) + 4} textAnchor="end" className="fill-muted-foreground text-[14px] tabular">{fmtNum(t)}</text>
        </g>
      ))}
      {lines.map((l) => (
        <g key={l.id} data-testid={`peat-ref-${l.id}`} data-cm={l.cm}>
          <line x1={PAD.l} x2={W - PAD.r} y1={y(l.cm)} y2={y(l.cm)} className="stroke-foreground" strokeWidth={2} strokeDasharray="6 5" />
          <text x={W - PAD.r - 2} y={l.id === "warning" ? y(l.cm) - 6 : y(l.cm) + 17} textAnchor="end" className="fill-foreground text-[14px] font-bold">{l.label}</text>
        </g>
      ))}
      {pts.length > 1 && <polyline points={pts.join(" ")} fill="none" className="stroke-earth" strokeWidth={3} strokeLinejoin="round" />}
      {rs.length > 0 && rs.length <= 60 && rs.map((r, i) => <circle key={r.measured_at} cx={x(Date.parse(r.measured_at))} cy={y(r.depth_cm)} r={i === rs.length - 1 ? 5 : 3} className="fill-earth" />)}
      {rs.length > 60 && lastReading && <circle cx={x(end)} cy={y(lastReading.depth_cm)} r={5} className="fill-earth" />}
      {rs.length > 0 && (
        <g className="fill-muted-foreground text-[14px] tabular">
          <text x={PAD.l} y={H - 8}>{stamp(start)}</text>
          <text x={W - PAD.r} y={H - 8} textAnchor="end">{stamp(end)} {tzAbbr(timeZone)}</text>
        </g>
      )}
    </svg>
  );
}

function WellCard({ pointId, overview, timeZone }: { pointId: string; overview: Overview; timeZone: string }) {
  const { cooperative } = useSession();
  const query = useLivePeatSeries(cooperative.id, pointId, PEAT_HOURS);
  const point = overview.points.find((p) => p.id === pointId);
  const series = query.data;
  if (query.isPending) return <div role="status" className="h-48 animate-pulse rounded-lg bg-muted"><span className="sr-only">Memuat air gambut…</span></div>;
  if (!series) return <p className="text-body">Grafik air gambut belum bisa dimuat. Coba lagi sebentar.</p>;
  const now = point?.peat ?? null;
  return (
    <section data-testid={`peat-${series.code}`} className="rounded-lg border border-border bg-card p-4 lg:p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-body-lg font-bold">Sumur {series.code}</h3>
        {series.is_simulated && <SimBadge />}
      </div>
      {now ? (
        <div className="mt-2">
          <p className="flex flex-wrap items-center gap-x-3 gap-y-1 leading-none">
            <span data-testid="peat-now" className="text-metric font-extrabold tabular">{fmtNum(now.depth_cm)}</span>
            <span className="text-body text-muted-foreground">cm di bawah permukaan</span>
            <PeatZoneChip zone={now.zone} />
          </p>
          <PeatScale depth={now.depth_cm} limit={series.max_depth_cm} max={peatScaleMax(series.max_depth_cm, now.depth_cm)} />
        </div>
      ) : (
        <p className="mt-2 text-body text-muted-foreground">Belum ada bacaan terbaru.</p>
      )}
      <div className="mt-5">
        {series.readings.length ? (
          <DepthLine series={series} timeZone={timeZone} />
        ) : (
          <p data-testid="peat-empty" className="text-body text-muted-foreground">Tidak ada bacaan dalam {PEAT_HOURS} jam terakhir.</p>
        )}
      </div>
      <p className="mt-2 text-label text-muted-foreground">Kedalaman makin ke bawah berarti air makin jauh dari permukaan. Waktu dalam {tzAbbr(timeZone)}.</p>
    </section>
  );
}

/** L-G2 "Air gambut": one chart per peat well, reloaded when its overview depth changes. */
export function PeatSection() {
  const { cooperative } = useSession();
  const overview = useOverview(cooperative.id);
  const timeZone = overview.data?.cooperative.timezone ?? cooperative.timezone ?? DEFAULT_TZ;
  const wells = overview.data?.points.filter((p) => p.kind === "peat_well") ?? [];
  return (
    <section id="gambut" data-testid="peat-section" aria-labelledby="peat-title" className="scroll-mt-4 space-y-4">
      <div className="flex items-center gap-3">
        <ModuleIcon module="peat" />
        <h2 id="peat-title" className="text-title-mobile lg:text-title">Air gambut</h2>
      </div>
      {!overview.data ? (
        <div role="status" className="h-48 animate-pulse rounded-lg bg-muted"><span className="sr-only">Memuat air gambut…</span></div>
      ) : !wells.length ? (
        <p className="text-body text-muted-foreground">Belum ada sumur pantau.</p>
      ) : (
        wells.map((p) => <WellCard key={p.id} pointId={p.id} overview={overview.data!} timeZone={timeZone} />)
      )}
    </section>
  );
}
