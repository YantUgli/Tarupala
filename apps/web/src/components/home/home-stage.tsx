import { SimBadge } from "@/components/sim-badge";
import { checkHeading } from "@/lib/alerts";
import type { Overview } from "@/lib/api/client";
import { fmtDec, fmtNum } from "@/lib/format";
import { garden } from "@/lib/garden";
import { AlertList } from "./alert-card";
import { PeatZoneChip } from "./badges";
import { openCount } from "./home-mobile";
import { LatestMessage, NoMessage } from "./latest-message";
import { ModuleIcon } from "./module-icon";

type Point = Overview["points"][number];

/** At most 3 alert cards fit the 768 px stage; the rest is "dan N lainnya" (D06 rule 5). */
export const STAGE_ALERT_LIMIT = 3;

/**
 * Bars per sentinel, scale 0–14 (or higher), dashed limit line (D06 layar 3). S1 is marked by
 * its bar crossing the line and the sentence "Paling banyak S1: 13 ekor" — no DI ATAS BATAS
 * badge on stage (D06 answer 2). "simulasi" under a bar is 18/700 text, not a badge (answer 3).
 */
function StageBars({ traps, threshold }: { traps: Point[]; threshold: number }) {
  const max = Math.max(14, threshold + 2, ...traps.map((p) => p.catch!.week_to_date + 1));
  const pct = (v: number) => `${(v / max) * 100}%`;
  return (
    <div data-testid="stage-bars" className="mt-auto">
      <div className="relative h-[118px] border-b-2 border-border">
        <div aria-hidden className="absolute inset-x-0 border-t-2 border-dashed border-foreground" style={{ bottom: pct(threshold) }}>
          <span className="absolute right-0 bottom-1 text-label font-bold">batas {fmtNum(threshold)}</span>
        </div>
        <div className="absolute inset-0 grid auto-cols-fr grid-flow-col items-end gap-5 px-2">
          {traps.map((p) => (
            <div key={p.id} aria-hidden className="mx-auto w-[52px] rounded-t-sm bg-chart-mid" style={{ height: pct(p.catch!.week_to_date) }} />
          ))}
        </div>
      </div>
      <ul className="grid auto-cols-fr grid-flow-col gap-5 px-2 pt-1 text-center">
        {traps.map((p) => (
          <li key={p.id} data-testid={`stage-bar-${p.code}`}>
            <span className="block text-heading tabular leading-tight">{p.catch!.week_to_date}</span>
            <span className="block text-label leading-tight text-muted-foreground">{p.code}</span>
            <span className="block text-label leading-tight font-bold">{p.is_simulated ? "simulasi" : "fisik"}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

/**
 * L-B1 in Mode panggung (1366×768, D06 layar 3): three zones 460 / 380 / rest, a bottom band
 * for peat and rain; no navigation, no scrolling, nothing under 18 px (stage-* tokens).
 */
export function HomeStage({ overview, newIds }: { overview: Overview; newIds: ReadonlySet<string> }) {
  const g = garden(overview);
  const tz = overview.cooperative.timezone;
  const message = overview.latest_notifications[0];
  return (
    <div data-testid="home-stage" className="flex flex-col gap-4">
      <div className="grid h-[534px] grid-cols-[460px_380px_minmax(0,1fr)] gap-5">
        <section className="min-w-0 overflow-hidden">
          <h1 className="mb-3 text-stage-title font-bold leading-tight">{checkHeading(openCount(overview))}</h1>
          <AlertList items={overview.open_alerts.items} points={overview.points} newIds={newIds} limit={STAGE_ALERT_LIMIT} />
        </section>

        <section data-testid="stage-catch" className="flex min-w-0 flex-col overflow-hidden rounded-lg border border-border bg-card p-5">
          <h2 className="text-stage-heading font-bold leading-tight">Kumbang minggu ini</h2>
          {g.catchSimulated && <SimBadge className="mt-2 self-start" />}
          <p className="mt-1 flex items-baseline gap-3 whitespace-nowrap leading-none">
            <span data-testid="avg-per-trap" className="text-stage-display font-extrabold tabular">
              {g.catch.avg_per_trap === null ? "—" : fmtDec(g.catch.avg_per_trap)}
            </span>
            <span className="text-stage-heading font-bold leading-tight">/ batas {fmtNum(g.catch.threshold)}</span>
          </p>
          <p className="mt-1 text-stage-body text-muted-foreground">
            ekor per perangkap.{g.top ? ` Paling banyak ${g.top.code}: ${g.top.catch!.week_to_date} ekor.` : ""}
          </p>
          <StageBars traps={g.traps} threshold={g.catch.threshold} />
        </section>

        <section className="min-w-0 overflow-hidden rounded-lg border border-border bg-card p-5">
          <h2 className="mb-3 text-stage-heading font-bold leading-tight">Pesan terakhir</h2>
          {message ? <LatestMessage message={message} timeZone={tz} /> : <NoMessage />}
        </section>
      </div>

      <div className="grid h-[94px] grid-cols-[minmax(0,1fr)_auto] gap-5">
        <section data-testid="stage-peat" className="flex min-w-0 items-center gap-4 rounded-lg border border-border bg-card px-5">
          <ModuleIcon module="peat" className="size-14" />
          {g.peat?.peat ? (
            <>
              <span className="text-stage-body-lg font-bold">Air gambut {g.peat.code}</span>
              <span className="whitespace-nowrap">
                <span className="text-stage-metric-sm font-extrabold tabular">{fmtNum(g.peat.peat.depth_cm)}</span>{" "}
                <span className="text-stage-body">cm</span>
              </span>
              <PeatZoneChip zone={g.peat.peat.zone} />
              {g.peat.is_simulated && <SimBadge />}
            </>
          ) : (
            <span className="text-stage-body text-muted-foreground">Belum ada sumur pantau.</span>
          )}
        </section>
        <section data-testid="stage-rain" className="flex items-center gap-4 rounded-lg border border-border bg-card px-5">
          <ModuleIcon module="rain" className="size-14" />
          {g.rain?.rain ? (
            <>
              <span className="text-stage-body-lg font-bold">Hujan</span>
              <span className="whitespace-nowrap">
                <span className="text-stage-metric-sm font-extrabold tabular">{fmtDec(g.rain.rain.today_mm)}</span>{" "}
                <span className="text-stage-body">mm hari ini</span>
              </span>
              <span className="whitespace-nowrap">
                <span className="text-stage-heading font-bold tabular">{fmtDec(g.rain.rain.week_to_date_mm)}</span>{" "}
                <span className="text-stage-body">mm minggu ini</span>
              </span>
              {g.rain.is_simulated && <SimBadge />}
            </>
          ) : (
            <span className="text-stage-body text-muted-foreground">Belum ada penakar hujan.</span>
          )}
        </section>
      </div>
    </div>
  );
}
