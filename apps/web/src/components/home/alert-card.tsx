import { ArrowRight, ChevronRight } from "lucide-react";
import Link from "next/link";
import { SimBadge } from "@/components/sim-badge";
import { alertHref, alertText, sortAlerts, type AlertSummary } from "@/lib/alerts";
import type { Overview } from "@/lib/api/client";
import { cn } from "@/lib/utils";
import { LevelBadge, NewBadge } from "./badges";

type Point = Overview["points"][number];

/**
 * One open alert (D03 "Kartu peringatan HP"): level badge (word + shape), BARU for ±10 s,
 * SIMULASI when involves_simulated, short title, one action sentence. Links to the detail (W04).
 */
export function AlertCard({ alert, points, isNew }: { alert: AlertSummary; points: readonly Point[]; isNew: boolean }) {
  const { title, action } = alertText(alert, points);
  return (
    <Link
      href={alertHref(alert.id)}
      data-testid="alert-card"
      data-level={alert.level}
      className="flex items-start gap-2 rounded-lg border border-border bg-card px-4 py-3 hover:border-primary-raised lg:py-2.5 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring stage:px-4 stage:py-2.5"
    >
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2 stage:gap-3">
          <LevelBadge level={alert.level} />
          {isNew && <NewBadge />}
          {alert.involves_simulated && <SimBadge />}
        </div>
        <p className="mt-1.5 text-heading leading-tight stage:mt-1 stage:text-stage-alert-title stage:tracking-tight">{title}</p>
        {action && (
          <p className="mt-1 flex items-center gap-2 text-body font-semibold text-primary-raised stage:gap-1.5 stage:text-stage-body-lg stage:font-medium">
            <ArrowRight aria-hidden className="size-5 shrink-0 stage:size-[1em]" />
            {action}
          </p>
        )}
      </div>
      <ChevronRight aria-hidden className="mt-1 size-6 shrink-0 text-muted-foreground stage:hidden" />
    </Link>
  );
}

/** Open alerts, red → yellow → info. With `limit`, the rest is one "dan N lainnya" line. */
export function AlertList({
  items,
  points,
  newIds,
  limit,
  className,
}: {
  items: readonly AlertSummary[];
  points: readonly Point[];
  newIds: ReadonlySet<string>;
  limit?: number;
  className?: string;
}) {
  const sorted = sortAlerts(items);
  const shown = limit ? sorted.slice(0, limit) : sorted;
  const rest = sorted.length - shown.length;
  if (!shown.length) return null;
  return (
    <div className={cn("space-y-2 stage:space-y-2.5", className)}>
      <ul className="space-y-2 stage:space-y-2.5">
        {shown.map((a) => (
          <li key={a.id}>
            <AlertCard alert={a} points={points} isNew={newIds.has(a.id)} />
          </li>
        ))}
      </ul>
      {rest > 0 && (
        <p data-testid="alerts-more" className="text-body-lg text-foreground">
          dan {rest} lainnya
        </p>
      )}
    </div>
  );
}
