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
      className="group flex items-center gap-3 rounded-lg border border-border bg-card px-4 py-3.5 transition-colors duration-150 hover:border-primary lg:px-5 lg:py-3.5 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring stage:items-start stage:px-4 stage:py-3"
    >
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2 stage:gap-3">
          <LevelBadge level={alert.level} />
          {isNew && <NewBadge />}
          {alert.involves_simulated && <SimBadge />}
        </div>
        <div className="mt-2 xl:flex xl:items-baseline xl:justify-between xl:gap-4 stage:mt-1.5 stage:block">
          <p className="text-heading leading-tight stage:text-stage-alert-title stage:tracking-tight">{title}</p>
          {action && (
            <p className="mt-1 flex shrink-0 items-center gap-2 text-body font-semibold text-primary-raised xl:mt-0 xl:gap-1.5 stage:mt-1 stage:gap-1.5 stage:text-stage-body-lg stage:font-medium">
              <ArrowRight
                aria-hidden
                className="size-5 shrink-0 transition-transform duration-150 group-hover:translate-x-0.5 xl:hidden stage:inline stage:size-[1em]"
              />
              <span>{action}</span>
              <ArrowRight
                aria-hidden
                className="hidden size-5 shrink-0 transition-transform duration-150 group-hover:translate-x-0.5 xl:inline stage:hidden"
              />
            </p>
          )}
        </div>
      </div>
      <ChevronRight
        aria-hidden
        className="size-6 shrink-0 text-muted-foreground transition-transform duration-150 group-hover:translate-x-0.5 group-hover:text-primary xl:hidden stage:hidden"
      />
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
