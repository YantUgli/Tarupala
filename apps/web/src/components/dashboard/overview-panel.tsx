"use client";

import { ChevronUp, WifiOff } from "lucide-react";
import type { Overview } from "@/lib/api/client";
import { useOverview } from "@/lib/api/queries";
import { fmtDec, fmtIsoWeek, fmtNum, fmtTime } from "@/lib/format";
import { SimBadge } from "@/components/sim-badge";

type Point = Overview["points"][number];

function Card({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <section className={`rounded-lg border border-border bg-card p-4 ${className}`}>{children}</section>;
}

/** Neutral marker: above_threshold is not an alert (docs/04 principle 6). */
function AboveThreshold() {
  return (
    <span className="inline-flex items-center gap-1 rounded-sm border border-border bg-card px-2.5 py-1 text-badge text-sim-foreground uppercase">
      <ChevronUp aria-hidden className="size-3.5" />
      di atas batas
    </span>
  );
}

function PointRow({ point, timeZone }: { point: Point; timeZone: string }) {
  let value = "—";
  if (point.catch) value = `${point.catch.week_to_date} ekor`;
  else if (point.rain) value = `${fmtDec(point.rain.today_mm)} mm hari ini`;
  else if (point.peat) value = `${fmtNum(point.peat.depth_cm)} cm di bawah permukaan`;
  return (
    <li data-testid={`point-${point.code}`} className="flex flex-wrap items-center gap-x-3 gap-y-1 border-t border-border py-2 first:border-t-0">
      <span className="text-body-lg tabular w-10">{point.code}</span>
      <span className="text-body text-muted-foreground">blok {point.block_code}</span>
      <span className="text-body tabular">{value}</span>
      {point.catch?.above_threshold && <AboveThreshold />}
      {point.is_simulated && <SimBadge />}
      {point.is_offline && (
        <span className="inline-flex items-center gap-1 text-label text-muted-foreground">
          <WifiOff aria-hidden className="size-4" /> offline
        </span>
      )}
      {point.last_reading_at && (
        <span className="ml-auto text-label text-muted-foreground">{fmtTime(point.last_reading_at, timeZone)}</span>
      )}
    </li>
  );
}

/** Skeleton view of GET /overview, polled every 3 s (K34). Final layout is W02/W03+. */
export function OverviewPanel({ cooperativeId }: { cooperativeId: string }) {
  const { data, error, isPending, dataUpdatedAt } = useOverview(cooperativeId);

  if (isPending) return <p className="text-body text-muted-foreground">Memuat data…</p>;
  if (error) return <p className="text-body">Data belum bisa diambil. Coba lagi sebentar.</p>;

  const tz = data.cooperative.timezone;
  const alerts = data.open_alerts.count_by_level;
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <Card>
        <p className="text-label text-muted-foreground">Rata-rata tangkapan per perangkap · {fmtIsoWeek(data.catch.week)}</p>
        <p className="mt-1 flex items-baseline gap-3">
          <span data-testid="avg-per-trap" className="text-metric tabular text-primary">
            {data.catch.avg_per_trap === null ? "—" : fmtDec(data.catch.avg_per_trap)}
          </span>
          <span className="text-body text-muted-foreground">ekor, batas {fmtNum(data.catch.threshold)}</span>
        </p>
        {data.catch.above_threshold && (
          <p className="mt-2">
            <AboveThreshold />
          </p>
        )}
        <p className="mt-2 text-label text-muted-foreground">{data.catch.sentinels_counted} sentinel dihitung</p>
      </Card>

      <Card>
        <p className="text-label text-muted-foreground">Peringatan terbuka</p>
        <p className="mt-1 text-body">
          {alerts.red} merah · {alerts.yellow} kuning · {alerts.info} pemberitahuan
        </p>
        <ul className="mt-2 space-y-1">
          {data.open_alerts.items.map((a) => (
            <li key={a.id} className="text-body">
              {a.title} {a.involves_simulated && <SimBadge />}
            </li>
          ))}
        </ul>
      </Card>

      <Card className="md:col-span-2">
        <p className="text-label text-muted-foreground">Titik pantau</p>
        <ul className="mt-2">
          {data.points.map((p) => (
            <PointRow key={p.id} point={p} timeZone={tz} />
          ))}
        </ul>
      </Card>

      <p className="text-label text-muted-foreground md:col-span-2" aria-live="polite">
        {data.cooperative.name} · waktu server {fmtTime(data.server_time, tz)} · diperbarui{" "}
        <span data-testid="updated-at">{fmtTime(new Date(dataUpdatedAt).toISOString(), tz, true)}</span> (setiap 3 detik)
      </p>
    </div>
  );
}
