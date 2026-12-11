import { ArrowRight, ChevronRight } from "lucide-react";
import Link from "next/link";
import { LevelBadge } from "@/components/home/badges";
import { SimBadge } from "@/components/sim-badge";
import { alertText, STATUS_WORD, type AlertSummary } from "@/lib/alerts";
import type { Overview } from "@/lib/api/client";
import { fmtClock, fmtDate, localDate } from "@/lib/format";
import { cn } from "@/lib/utils";

type Point = Overview["points"][number];

/** "09.12" when it is today in the cooperative's zone, else "9 Des 2026 09.00". */
export function fmtWhen(isoUtc: string, timeZone: string, nowIso: string | undefined): string {
  const day = localDate(isoUtc, timeZone);
  const clock = fmtClock(isoUtc, timeZone);
  return nowIso && localDate(nowIso, timeZone) === day ? clock : `${fmtDate(day)} ${clock}`;
}

/**
 * One row of the alert list (L-A1): level badge (word + shape), SIMULASI, short title, action
 * sentence, then the status line "Terbuka · Dipicu 1× · Dibuka 09.12". The selected row on
 * desktop is marked with a 2 px primary line, never with a status colour (D06 layar 2).
 */
export function AlertRow({
  alert,
  points,
  href,
  selected,
  timeZone,
  now,
}: {
  alert: AlertSummary;
  points: readonly Point[];
  href: string;
  selected: boolean;
  timeZone: string;
  now: string | undefined;
}) {
  const { title, action } = alertText(alert, points);
  return (
    <Link
      href={href}
      data-testid="alert-row"
      data-level={alert.level}
      data-selected={selected || undefined}
      aria-current={selected ? "true" : undefined}
      className={cn(
        "group flex items-center gap-2 rounded-lg border bg-card px-4 py-3.5 transition-colors duration-150 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring",
        selected ? "border-primary ring-1 ring-primary" : "border-border hover:border-primary",
      )}
    >
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <LevelBadge level={alert.level} />
          {alert.involves_simulated && <SimBadge />}
        </div>
        <p className="mt-2 text-heading leading-tight">{title}</p>
        {action && (
          <p className="mt-1 flex items-center gap-2 text-body font-semibold text-primary-raised">
            <ArrowRight aria-hidden className="size-5 shrink-0 transition-transform duration-150 group-hover:translate-x-0.5" />
            {action}
          </p>
        )}
        <p data-testid="alert-row-status" className="mt-2.5 flex flex-wrap gap-x-4 gap-y-0.5 text-label text-muted-foreground tabular">
          <span className="font-semibold text-foreground">{STATUS_WORD[alert.status]}</span>
          <span>Dipicu {alert.trigger_count}×</span>
          <span>Dibuka {fmtWhen(alert.opened_at, timeZone, now)}</span>
        </p>
      </div>
      <ChevronRight aria-hidden className="size-6 shrink-0 text-muted-foreground transition-transform duration-150 group-hover:translate-x-0.5 group-hover:text-primary lg:hidden" />
    </Link>
  );
}
