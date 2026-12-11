"use client";

import { useInfiniteQuery, useQuery } from "@tanstack/react-query";
import { useEffect, useRef } from "react";
import { useOptionalSession } from "@/lib/session/context";
import type { Overview, Schemas } from "./client";
import { api, unwrap } from "./client";

/** Dashboard polling interval (K34). getOverview is the ONLY polled query (K43). */
export const OVERVIEW_POLL_MS = 3000;

export const meQueryKey = ["me"] as const;

export function fetchMe() {
  return unwrap(api.GET("/auth/me"));
}

export function useMe(enabled = true) {
  return useQuery({
    queryKey: meQueryKey,
    enabled,
    queryFn: fetchMe,
    staleTime: Infinity,
    retry: false,
  });
}

/** K46: a field officer never gets message text, even if the API sent some. */
function withoutMessages(o: Overview): Overview {
  return o.latest_notifications.length ? { ...o, latest_notifications: [] } : o;
}

/**
 * The one shared poll of GET /overview (K34). Every component that needs overview data calls
 * this hook; TanStack Query dedupes by key, so there is a single request every 3 s however
 * many components use it. Other screens reload when the overview part they show changes.
 */
export function useOverview(cooperativeId: string | undefined) {
  const role = useOptionalSession()?.me.user.role;
  return useQuery({
    queryKey: ["overview", cooperativeId],
    queryFn: () =>
      unwrap(api.GET("/cooperatives/{cooperative_id}/overview", { params: { path: { cooperative_id: cooperativeId! } } })),
    enabled: Boolean(cooperativeId),
    select: role === "field_officer" ? withoutMessages : undefined,
    refetchInterval: OVERVIEW_POLL_MS,
    refetchIntervalInBackground: false,
    // A failed poll shows the offline band at once; the next poll is the retry.
    retry: false,
  });
}

export function useMonthlyReport(cooperativeId: string | undefined, period: string) {
  return useQuery({
    queryKey: ["monthly-report", cooperativeId, period],
    queryFn: () =>
      unwrap(
        api.GET("/cooperatives/{cooperative_id}/reports/monthly/{period}", {
          params: { path: { cooperative_id: cooperativeId!, period } },
        }),
      ),
    enabled: Boolean(cooperativeId),
  });
}

/** listMonitoringPoints, loaded once; the demo panel invalidates it after a source change. */
export function useMonitoringPoints(cooperativeId: string | undefined) {
  return useQuery({
    queryKey: ["monitoring-points", cooperativeId],
    queryFn: () =>
      unwrap(
        api.GET("/cooperatives/{cooperative_id}/monitoring-points", { params: { path: { cooperative_id: cooperativeId! } } }),
      ),
    enabled: Boolean(cooperativeId),
    staleTime: Infinity,
  });
}

/** Reload interval of the Perangkat screen (W06): the only poll besides getOverview. */
export const DEVICES_POLL_MS = 5000;

/**
 * listDevices. Loaded once by default; the Perangkat screen passes `poll` so it reloads every
 * 5 s while that screen is open (TanStack stops the interval when its last observer unmounts).
 */
export function useDevices(cooperativeId: string | undefined, { poll = false }: { poll?: boolean } = {}) {
  return useQuery({
    queryKey: ["devices", cooperativeId],
    queryFn: () =>
      unwrap(api.GET("/cooperatives/{cooperative_id}/devices", { params: { path: { cooperative_id: cooperativeId! } } })),
    enabled: Boolean(cooperativeId),
    staleTime: poll ? 0 : Infinity,
    refetchInterval: poll ? DEVICES_POLL_MS : false,
    refetchIntervalInBackground: false,
  });
}

export function useBlocks(cooperativeId: string | undefined) {
  return useQuery({
    queryKey: ["blocks", cooperativeId],
    queryFn: () =>
      unwrap(api.GET("/cooperatives/{cooperative_id}/blocks", { params: { path: { cooperative_id: cooperativeId! } } })),
    enabled: Boolean(cooperativeId),
  });
}

/**
 * Weekly catch series for the Beranda chart (W03 langkah 3). Loaded once, never polled (K34);
 * the current week's bar follows the polled overview through `withCurrentWeek` instead.
 */
export function useCatchWeeklySeries(cooperativeId: string | undefined, weeks: number) {
  return useQuery({
    queryKey: ["catch-weekly", cooperativeId, weeks],
    queryFn: () =>
      unwrap(
        api.GET("/cooperatives/{cooperative_id}/series/catch-weekly", {
          params: { path: { cooperative_id: cooperativeId! }, query: { weeks } },
        }),
      ),
    enabled: Boolean(cooperativeId),
    staleTime: Infinity,
  });
}

/** Cooperative settings, read once (peat limit for the Gambut scale). Manager and admin only. */
export function useSettings(cooperativeId: string | undefined, enabled: boolean) {
  return useQuery({
    queryKey: ["settings", cooperativeId],
    queryFn: () =>
      unwrap(api.GET("/cooperatives/{cooperative_id}/settings", { params: { path: { cooperative_id: cooperativeId! } } })),
    enabled: Boolean(cooperativeId) && enabled,
    staleTime: Infinity,
    retry: false,
  });
}

/**
 * Calls `onChange` when `signature` changes after the first value (not on mount, not while
 * it is still undefined). Used to reload a screen when the part of the polled overview it
 * shows changes (K43), instead of polling that screen.
 */
function useOnChange(signature: string | undefined, onChange: () => void) {
  const last = useRef(signature);
  const callback = useRef(onChange);
  useEffect(() => {
    callback.current = onChange;
  });
  useEffect(() => {
    if (signature === undefined) return;
    if (last.current !== undefined && last.current !== signature) callback.current();
    last.current = signature;
  }, [signature]);
}

type AlertSummary = Schemas["AlertSummary"];

/** What of an open alert, as the overview shows it, should make its screens reload. */
function alertSignature(a: AlertSummary): string {
  return `${a.id}:${a.level}:${a.status}:${a.last_triggered_at}`;
}

/** "Terbuka" = open + acknowledged, "Selesai" = resolved (D04 L-A1). */
export type AlertTab = "open" | "resolved";
export const ALERT_TAB_STATUSES: Record<AlertTab, Schemas["AlertStatus"][]> = {
  open: ["open", "acknowledged"],
  resolved: ["resolved"],
};
/** Page size of the alert list (contract default 50; the demo has a handful). */
export const ALERTS_PAGE_SIZE = 20;

/**
 * listAlerts for one tab and level filter, page by page (`before` = next_before). Loaded once,
 * never polled (K34): it reloads all loaded pages when overview.open_alerts changes (an alert
 * appears, goes, changes level or is triggered again).
 */
export function useAlertList(cooperativeId: string | undefined, tab: AlertTab, level: Schemas["AlertLevel"] | null) {
  const overview = useOverview(cooperativeId);
  const query = useInfiniteQuery({
    queryKey: ["alerts", cooperativeId, tab, level],
    queryFn: ({ pageParam }) =>
      unwrap(
        api.GET("/cooperatives/{cooperative_id}/alerts", {
          params: {
            path: { cooperative_id: cooperativeId! },
            query: {
              status: ALERT_TAB_STATUSES[tab],
              level: level ? [level] : undefined,
              limit: ALERTS_PAGE_SIZE,
              before: pageParam ?? undefined,
            },
          },
        }),
      ),
    initialPageParam: null as string | null,
    getNextPageParam: (last) => last.next_before,
    enabled: Boolean(cooperativeId),
    staleTime: Infinity,
  });
  const signature = overview.data?.open_alerts.items.map(alertSignature).sort().join("|");
  const { refetch } = query;
  useOnChange(signature, () => void refetch());
  return query;
}

/** K46: a field officer never gets message text, even if the API sent some. */
function detailWithoutMessages(a: Schemas["AlertDetail"]): Schemas["AlertDetail"] {
  return a.notifications.length ? { ...a, notifications: [] } : a;
}

/**
 * getAlert, loaded once (K34). Reloads when this alert changes in overview.open_alerts (level,
 * status, last_triggered_at) or leaves it (resolved), e.g. peat Kuning → Merah at demo step 5.
 */
export function useAlert(cooperativeId: string | undefined, alertId: string | undefined) {
  const role = useOptionalSession()?.me.user.role;
  const overview = useOverview(cooperativeId);
  const query = useQuery({
    queryKey: ["alert", cooperativeId, alertId],
    queryFn: () =>
      unwrap(
        api.GET("/cooperatives/{cooperative_id}/alerts/{alert_id}", {
          params: { path: { cooperative_id: cooperativeId!, alert_id: alertId! } },
        }),
      ),
    enabled: Boolean(cooperativeId && alertId),
    select: role === "field_officer" ? detailWithoutMessages : undefined,
    staleTime: Infinity,
    retry: false,
  });
  const items = overview.data?.open_alerts.items;
  const inOverview = items?.find((a) => a.id === alertId);
  const signature = items ? (inOverview ? alertSignature(inOverview) : "absent") : undefined;
  const { refetch } = query;
  useOnChange(signature, () => void refetch());
  return query;
}
