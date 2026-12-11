"use client";

import { EmptyState } from "@/components/states/empty-state";
import { PageSkeleton } from "@/components/states/skeleton";
import { Button } from "@/components/ui/button";
import { sortAlerts, type AlertLevel, type AlertSummary } from "@/lib/alerts";
import type { Overview } from "@/lib/api/client";
import type { AlertTab } from "@/lib/api/queries";
import { cn } from "@/lib/utils";
import { AlertRow } from "./alert-row";

type Point = Overview["points"][number];

/** Labelled segment buttons (tabs "Terbuka"/"Selesai", level filter). Neutral colours only. */
export function Segments<T extends string>({
  label,
  options,
  value,
  onChange,
  role = "radiogroup",
  testId,
}: {
  label: string;
  options: readonly { value: T; label: string }[];
  value: T;
  onChange: (v: T) => void;
  role?: "tablist" | "radiogroup";
  testId?: string;
}) {
  const item = role === "tablist" ? "tab" : "radio";
  return (
    <div role={role} aria-label={label} data-testid={testId} className="flex flex-wrap gap-1 rounded-lg border border-border bg-card p-1">
      {options.map((o) => {
        const active = o.value === value;
        return (
          <button
            key={o.value}
            type="button"
            role={item}
            aria-selected={item === "tab" ? active : undefined}
            aria-checked={item === "radio" ? active : undefined}
            onClick={() => onChange(o.value)}
            className={cn(
              "min-h-11 flex-auto cursor-pointer rounded-md px-3 text-label whitespace-nowrap transition-colors duration-150 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring",
              active ? "bg-primary-subtle font-bold text-primary" : "text-muted-foreground hover:bg-muted hover:text-foreground",
            )}
          >
            {o.label}
          </button>
        );
      })}
    </div>
  );
}

export const TAB_OPTIONS = [
  { value: "open", label: "Terbuka" },
  { value: "resolved", label: "Selesai" },
] as const satisfies readonly { value: AlertTab; label: string }[];

export type LevelFilter = AlertLevel | "all";
export const LEVEL_OPTIONS = [
  { value: "all", label: "Semua" },
  { value: "red", label: "Merah" },
  { value: "yellow", label: "Kuning" },
  { value: "info", label: "Pemberitahuan" },
] as const satisfies readonly { value: LevelFilter; label: string }[];

const EMPTY: Record<AlertTab, string> = {
  open: "Tidak ada peringatan terbuka.",
  resolved: "Belum ada peringatan yang selesai.",
};

/**
 * The rows of one tab: Merah → Kuning first, then `info` notices grouped under a neutral
 * "Pemberitahuan" heading so yellow and red stay rare (D04 L-A1, PRODUCT.md principle 4).
 */
export function AlertRows({
  items,
  points,
  tab,
  filtered,
  hrefFor,
  selectedId,
  timeZone,
  now,
}: {
  items: readonly AlertSummary[];
  points: readonly Point[];
  tab: AlertTab;
  filtered: boolean;
  hrefFor: (id: string) => string;
  selectedId: string | null;
  timeZone: string;
  now: string | undefined;
}) {
  const sorted = sortAlerts(items);
  const alerts = sorted.filter((a) => a.level !== "info");
  const notices = sorted.filter((a) => a.level === "info");
  if (!sorted.length) return <EmptyState>{filtered ? "Tidak ada peringatan dengan tingkat ini." : EMPTY[tab]}</EmptyState>;
  const row = (a: AlertSummary) => (
    <li key={a.id}>
      <AlertRow alert={a} points={points} href={hrefFor(a.id)} selected={a.id === selectedId} timeZone={timeZone} now={now} />
    </li>
  );
  return (
    <div className="space-y-4">
      {alerts.length > 0 && <ul className="space-y-2">{alerts.map(row)}</ul>}
      {notices.length > 0 && (
        <section data-testid="notices" aria-labelledby="notices-heading">
          <h2 id="notices-heading" className="mb-2 text-heading">
            Pemberitahuan
          </h2>
          <ul className="space-y-2">{notices.map(row)}</ul>
        </section>
      )}
    </div>
  );
}

/** Tabs + level filter + rows + "Muat lebih banyak" (L-A1). */
export function AlertListPanel({
  tab,
  level,
  onTab,
  onLevel,
  items,
  loading,
  failed,
  onRetry,
  hasMore,
  loadingMore,
  onMore,
  ...rows
}: {
  tab: AlertTab;
  level: LevelFilter;
  onTab: (t: AlertTab) => void;
  onLevel: (l: LevelFilter) => void;
  items: readonly AlertSummary[] | undefined;
  loading: boolean;
  failed: boolean;
  onRetry: () => void;
  hasMore: boolean;
  loadingMore: boolean;
  onMore: () => void;
  points: readonly Point[];
  hrefFor: (id: string) => string;
  selectedId: string | null;
  timeZone: string;
  now: string | undefined;
}) {
  return (
    <div className="space-y-3">
      <Segments label="Peringatan" role="tablist" options={TAB_OPTIONS} value={tab} onChange={onTab} testId="alert-tabs" />
      <Segments label="Saring tingkat" options={LEVEL_OPTIONS} value={level} onChange={onLevel} testId="level-filter" />
      {loading ? (
        <PageSkeleton label="Memuat peringatan…" />
      ) : failed && !items ? (
        <div className="space-y-3">
          <p className="text-body">Daftar peringatan belum bisa diambil.</p>
          <Button variant="secondary" onClick={onRetry}>
            Coba lagi
          </Button>
        </div>
      ) : (
        <>
          <AlertRows items={items ?? []} tab={tab} filtered={level !== "all"} {...rows} />
          {hasMore && (
            <Button variant="secondary" className="w-full" onClick={onMore} disabled={loadingMore}>
              {loadingMore ? "Memuat…" : "Muat lebih banyak"}
            </Button>
          )}
        </>
      )}
    </div>
  );
}
