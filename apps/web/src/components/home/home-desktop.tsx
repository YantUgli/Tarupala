import { ChevronRight, WifiOff } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";
import { SimBadge } from "@/components/sim-badge";
import { checkHeading } from "@/lib/alerts";
import type { Overview } from "@/lib/api/client";
import { fmtDec, fmtNum } from "@/lib/format";
import { garden, peatScaleMax, type CatchWeeklySeries } from "@/lib/garden";
import { DESTINATIONS } from "@/lib/nav";
import { AlertList } from "./alert-card";
import { AboveThresholdBadge, PeatZoneChip } from "./badges";
import { openCount } from "./home-mobile";
import { LatestMessage, NoMessage } from "./latest-message";
import { ModuleIcon, type Module } from "./module-icon";
import { PeatScale } from "./peat-scale";
import { WeeklyChart } from "./weekly-chart";

type Point = Overview["points"][number];

function Tile({ module, name, testId, href, children }: { module: Module; name: string; testId: string; href?: string; children: ReactNode }) {
  return (
    <section
      data-testid={testId}
      className="relative flex min-h-[212px] min-w-0 flex-col rounded-lg border border-border bg-card p-4 xl:p-5"
    >
      <h3 className="flex items-center gap-2.5 text-body-lg">
        <ModuleIcon module={module} className="size-9" />
        {href ? (
          // Stretched link: the whole tile opens the chart section (L-B1 → L-G2).
          <Link href={href} className="after:absolute after:inset-0 after:rounded-lg focus-visible:after:outline-2 focus-visible:after:outline-ring">
            {name}
          </Link>
        ) : (
          name
        )}
        {href && <ChevronRight aria-hidden className="ml-auto size-5 text-muted-foreground" />}
      </h3>
      {children}
    </section>
  );
}

function Metric({ value, unit, testId }: { value: string; unit: string; testId?: string }) {
  return (
    <p className="mt-3 flex items-baseline gap-1.5 whitespace-nowrap leading-none">
      <span data-testid={testId} className="text-metric tabular">
        {value}
      </span>{" "}
      <span className="text-body text-muted-foreground">{unit}</span>
    </p>
  );
}

function pointValue(p: Point): string {
  if (p.catch) return `${p.catch.week_to_date} ekor`;
  if (p.rain) return `${fmtDec(p.rain.today_mm)} mm`;
  if (p.peat) return `${fmtNum(p.peat.depth_cm)} cm`;
  return "—";
}

/** "Titik pantau": 6 rows, kode · blok, value, neutral notes (RR7, D06 layar 1). */
function PointsTable({ points }: { points: readonly Point[] }) {
  return (
    <section aria-labelledby="points-heading" className="overflow-hidden rounded-lg border border-border bg-card">
      <div className="border-b border-border px-5 py-3.5">
        <h2 id="points-heading" className="text-body-lg font-bold tracking-tight text-foreground">
          Titik pantau
        </h2>
      </div>
      <div className="px-5 py-3">
        <table className="w-full text-left text-body">
          <thead>
            <tr className="border-b border-border text-label text-muted-foreground">
              <th scope="col" className="pb-2 pr-3 font-semibold whitespace-nowrap">
                Titik
              </th>
              <th scope="col" className="pb-2 pr-3 font-semibold whitespace-nowrap">
                Angka
              </th>
              <th scope="col" className="pb-2 font-semibold">
                Keterangan
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {points.map((p) => (
              <tr key={p.id} data-testid={`point-${p.code}`}>
                <td className="py-2.5 pr-3 whitespace-nowrap align-middle">
                  <span className="font-semibold text-foreground">{p.code}</span>
                  <span className="text-muted-foreground"> · {p.block_code}</span>
                </td>
                <td className="py-2.5 pr-3 whitespace-nowrap align-middle font-medium tabular text-foreground">
                  {pointValue(p)}
                </td>
                <td className="py-2.5 align-middle">
                  <span className="flex flex-wrap items-center gap-1.5">
                    {p.catch?.above_threshold && <AboveThresholdBadge />}
                    {p.peat && <PeatZoneChip zone={p.peat.zone} />}
                    {p.rain && (
                      <span className="text-label text-muted-foreground tabular">
                        hari ini · {fmtDec(p.rain.week_to_date_mm)} mm minggu ini
                      </span>
                    )}
                    {p.is_simulated && <SimBadge />}
                    {p.is_offline && (
                      <span className="inline-flex items-center gap-1 rounded-sm bg-muted px-2 py-0.5 text-label whitespace-nowrap text-muted-foreground">
                        <WifiOff aria-hidden className="size-3.5 shrink-0" /> offline
                      </span>
                    )}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {points.some((p) => !p.is_simulated) && points.some((p) => p.is_simulated) && (
        <p className="border-t border-border bg-muted px-5 py-2.5 text-label text-muted-foreground">
          Tanpa label SIMULASI: sensor fisik di papan.
        </p>
      )}
    </section>
  );
}

/** L-B1 desktop (≥1024 px, D06 layar 1): left ±2/3 alerts + 3 module tiles, right messages + points. */
export function HomeDesktop({
  overview,
  newIds,
  series,
  peatLimit,
  chartHref,
}: {
  overview: Overview;
  newIds: ReadonlySet<string>;
  series: CatchWeeklySeries | undefined;
  peatLimit: number;
  chartHref?: string;
}) {
  const g = garden(overview);
  const tz = overview.cooperative.timezone;
  const message = overview.latest_notifications[0];
  return (
    <div className="mx-auto grid max-w-[1360px] grid-cols-[minmax(0,1fr)_380px] gap-6 xl:grid-cols-[minmax(0,1fr)_408px] xl:gap-8">
      <div className="min-w-0">
        <h1 className="mb-3 text-title leading-tight">{checkHeading(openCount(overview))}</h1>
        <AlertList items={overview.open_alerts.items} points={overview.points} newIds={newIds} />
        <h2 className="mt-6 mb-3 text-heading">Keadaan kebun</h2>
        <div className="grid grid-cols-3 gap-4">
          <Tile module="catch" name="Kumbang" testId="garden-catch">
            <Metric testId="avg-per-trap" value={g.catch.avg_per_trap === null ? "—" : fmtDec(g.catch.avg_per_trap)} unit="ekor" />
            <p className="mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-1 text-label text-muted-foreground">
              <span>batas {fmtNum(g.catch.threshold)}</span>
              {g.catchSimulated && <SimBadge />}
            </p>
            {series ? <WeeklyChart series={series} /> : <div aria-hidden className="mt-auto h-[84px] rounded-md bg-muted" />}
          </Tile>
          <Tile module="rain" name="Hujan" testId="garden-rain" href={chartHref && `${chartHref}#hujan`}>
            {g.rain?.rain ? (
              <>
                <Metric value={fmtDec(g.rain.rain.today_mm)} unit="mm" />
                <p className="mt-1.5 flex items-center gap-2 text-label text-muted-foreground">
                  <span>hari ini</span>
                  {g.rain.is_simulated && <SimBadge />}
                </p>
                <p className="mt-auto flex flex-wrap items-baseline gap-x-1.5 border-t border-border pt-3 whitespace-nowrap">
                  <span className="text-body-lg font-bold tabular text-foreground">
                    {fmtDec(g.rain.rain.week_to_date_mm)} mm
                  </span>{" "}
                  <span className="text-label text-muted-foreground">minggu ini</span>
                </p>
              </>
            ) : (
              <p className="mt-3 text-body text-muted-foreground">Belum ada penakar hujan.</p>
            )}
          </Tile>
          <Tile module="peat" name="Air gambut" testId="garden-peat" href={chartHref && `${chartHref}#gambut`}>
            {g.peat?.peat ? (
              <>
                <Metric value={fmtNum(g.peat.peat.depth_cm)} unit="cm" />
                <p className="mt-1.5 flex flex-wrap items-center gap-2">
                  <PeatZoneChip zone={g.peat.peat.zone} />
                  {g.peat.is_simulated && <SimBadge />}
                </p>
                <PeatScale depth={g.peat.peat.depth_cm} limit={peatLimit} max={peatScaleMax(peatLimit, g.peat.peat.depth_cm)} />
              </>
            ) : (
              <p className="mt-3 text-body text-muted-foreground">Belum ada sumur pantau.</p>
            )}
          </Tile>
        </div>
      </div>

      <div className="min-w-0 space-y-6">
        {message ? (
          <LatestMessage
            variant="anchored"
            message={message}
            timeZone={tz}
            archiveHref={DESTINATIONS.messages.href}
          />
        ) : (
          <NoMessage anchored />
        )}
        <PointsTable points={overview.points} />
      </div>
    </div>
  );
}
