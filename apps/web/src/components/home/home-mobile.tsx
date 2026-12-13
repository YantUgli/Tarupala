import { ChevronRight, ClipboardList, WifiOff } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";
import { SimBadge } from "@/components/sim-badge";
import { buttonVariants } from "@/components/ui/button";
import { checkHeading } from "@/lib/alerts";
import type { Overview } from "@/lib/api/client";
import { fmtClock, fmtDec, fmtNum } from "@/lib/format";
import { garden } from "@/lib/garden";
import { DESTINATIONS } from "@/lib/nav";
import { cn } from "@/lib/utils";
import { AlertList } from "./alert-card";
import { PeatZoneChip } from "./badges";
import { ModuleIcon, type Module } from "./module-icon";

export function openCount(o: Overview): number {
  const c = o.open_alerts.count_by_level;
  return c.red + c.yellow + c.info;
}

function GardenRow({
  module,
  name,
  sub,
  value,
  unit,
  href,
  testId,
  valueTestId,
}: {
  module: Module;
  name: string;
  sub: ReactNode;
  value: string;
  unit: string;
  href?: string;
  testId: string;
  valueTestId?: string;
}) {
  // Two rows: name + value on top, the notes (limit, badges, zone chip) full width below,
  // so a long chip never runs into the big number at 360 px.
  const body = (
    <>
      <ModuleIcon module={module} className="row-span-2 self-center" />
      <p className="self-end text-body-lg">{name}</p>
      <p className="self-end text-right whitespace-nowrap">
        <span data-testid={valueTestId} className="text-title tabular">
          {value}
        </span>{" "}
        <span className="text-body text-muted-foreground">{unit}</span>
      </p>
      {href ? (
        <ChevronRight aria-hidden className="row-span-2 size-6 self-center text-muted-foreground" />
      ) : (
        <span className="row-span-2 w-6" />
      )}
      <div className="col-span-2 col-start-2 flex flex-wrap items-center gap-x-2 gap-y-1 text-label text-muted-foreground">{sub}</div>
    </>
  );
  const cls = "grid min-h-[72px] grid-cols-[auto_minmax(0,1fr)_auto_auto] gap-x-3 gap-y-1 px-4 py-3";
  return (
    <li data-testid={testId} className="border-t border-border first:border-t-0">
      {href ? (
        <Link href={href} className={cn(cls, "transition-colors duration-150 hover:bg-muted focus-visible:outline-2 focus-visible:outline-ring")}>
          {body}
        </Link>
      ) : (
        <div className={cls}>{body}</div>
      )}
    </li>
  );
}

/** "Keadaan kebun": 3 rows (L-B1 HP), plus a neutral line per offline point (P1 device_offline). */
export function GardenRows({ overview, chartHref }: { overview: Overview; chartHref?: string }) {
  const g = garden(overview);
  const tz = overview.cooperative.timezone;
  return (
    <>
      <ul className="overflow-hidden rounded-lg border border-border bg-card">
        <GardenRow
          testId="garden-catch"
          valueTestId="avg-per-trap"
          module="catch"
          name="Kumbang"
          href={chartHref}
          sub={
            <>
              <span>batas {fmtNum(g.catch.threshold)}</span>
              {g.catchSimulated && <SimBadge />}
            </>
          }
          value={g.catch.avg_per_trap === null ? "—" : fmtDec(g.catch.avg_per_trap)}
          unit="ekor"
        />
        {g.rain?.rain && (
          <GardenRow
            testId="garden-rain"
            module="rain"
            name="Hujan"
            href={chartHref && `${chartHref}#hujan`}
            sub={
              <>
                <span>
                  hari ini · <span className="tabular">{fmtDec(g.rain.rain.week_to_date_mm)}</span> mm minggu ini
                </span>
                {g.rain.is_simulated && <SimBadge />}
              </>
            }
            value={fmtDec(g.rain.rain.today_mm)}
            unit="mm"
          />
        )}
        {g.peat?.peat && (
          <GardenRow
            testId="garden-peat"
            module="peat"
            name="Air gambut"
            href={chartHref && `${chartHref}#gambut`}
            sub={
              <>
                <PeatZoneChip zone={g.peat.peat.zone} />
                {g.peat.is_simulated && <SimBadge />}
              </>
            }
            value={fmtNum(g.peat.peat.depth_cm)}
            unit="cm"
          />
        )}
      </ul>
      {g.offline.map((p) => (
        <p key={p.id} data-testid="offline-point" className="mt-2 flex items-center gap-2 text-label text-muted-foreground">
          <WifiOff aria-hidden className="size-4 shrink-0" />
          {p.code} tidak mengirim data{p.last_reading_at ? ` sejak ${fmtClock(p.last_reading_at, tz)}` : ""}
        </p>
      ))}
    </>
  );
}

/** L-B1 on phones and tablets (<1024 px, v3 1-beranda.png): one column. */
export function HomeMobile({
  overview,
  newIds,
  showCensus,
  chartHref,
}: {
  overview: Overview;
  newIds: ReadonlySet<string>;
  showCensus: boolean;
  chartHref?: string;
}) {
  return (
    <div className="mx-auto max-w-[640px]">
      <h1 className="mb-4 text-title-mobile">{checkHeading(openCount(overview))}</h1>
      <AlertList items={overview.open_alerts.items} points={overview.points} newIds={newIds} />
      <h2 className="mt-8 mb-3 text-heading">Keadaan kebun</h2>
      <GardenRows overview={overview} chartHref={chartHref} />
      {showCensus && (
        <Link href={DESTINATIONS.census.href} className={cn(buttonVariants({ variant: "secondary" }), "mt-4 h-14 w-full border-2 border-primary")}>
          <ClipboardList aria-hidden />
          Isi sensus
        </Link>
      )}
    </div>
  );
}
