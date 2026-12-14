"use client";

import { useInfiniteQuery, useMutation, useQueries, useQuery, useQueryClient } from "@tanstack/react-query";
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
export function useMonitoringPoints(cooperativeId: string | undefined, { fresh = false }: { fresh?: boolean } = {}) {
  return useQuery({
    queryKey: ["monitoring-points", cooperativeId],
    queryFn: () =>
      unwrap(
        api.GET("/cooperatives/{cooperative_id}/monitoring-points", { params: { path: { cooperative_id: cooperativeId! } } }),
      ),
    enabled: Boolean(cooperativeId),
    // `fresh`: the Blok screen shows the source of each point, which another device (the demo
    // panel on a phone) may have switched since this one cached the list.
    staleTime: fresh ? 0 : Infinity,
  });
}

/** Reload interval of the Perangkat screen (W06): the only poll besides getOverview. */
export const DEVICES_POLL_MS = 5000;

/**
 * listDevices. Loaded once by default; the Perangkat screen passes `poll` so it reloads every
 * 5 s while that screen is open (TanStack stops the interval when its last observer unmounts).
 */
export function useDevices(cooperativeId: string | undefined, { poll = false, fresh = false }: { poll?: boolean; fresh?: boolean } = {}) {
  return useQuery({
    queryKey: ["devices", cooperativeId],
    queryFn: () =>
      unwrap(api.GET("/cooperatives/{cooperative_id}/devices", { params: { path: { cooperative_id: cooperativeId! } } })),
    enabled: Boolean(cooperativeId),
    staleTime: poll || fresh ? 0 : Infinity,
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
export function useCatchWeeklySeries(cooperativeId: string | undefined, weeks: number, { fresh = false }: { fresh?: boolean } = {}) {
  return useQuery({
    queryKey: ["catch-weekly", cooperativeId, weeks],
    queryFn: () =>
      unwrap(
        api.GET("/cooperatives/{cooperative_id}/series/catch-weekly", {
          params: { path: { cooperative_id: cooperativeId! }, query: { weeks } },
        }),
      ),
    enabled: Boolean(cooperativeId),
    staleTime: fresh ? 0 : Infinity,
  });
}

/**
 * The Grafik screen's series (L-G1): loaded once and reloaded only when the polled overview's
 * `catch.avg_per_trap` changes (K34, K43), never on its own timer. Shares its cache entry with
 * the Beranda chart when the week count is the same.
 */
export function useLiveCatchSeries(cooperativeId: string | undefined, weeks: number) {
  const overview = useOverview(cooperativeId);
  const query = useCatchWeeklySeries(cooperativeId, weeks, { fresh: true });
  const avg = overview.data?.catch.avg_per_trap;
  const signature = overview.data ? String(avg ?? "none") : undefined;
  const { refetch } = query;
  useOnChange(signature, () => void refetch());
  return query;
}

/** Overview points of one kind, for the reload signatures below (no extra request). */
function overviewPoints(o: Overview | undefined, kind: "rain_gauge" | "peat_well") {
  return o?.points.filter((p) => p.kind === kind) ?? [];
}

/**
 * Daily rain for the Grafik "Hujan" part (L-G2): loaded when the screen opens and reloaded only
 * when a rain gauge's `rain.today_mm` in the polled overview changes (K34, K43); no timer.
 */
export function useLiveRainSeries(cooperativeId: string | undefined, days: number) {
  const overview = useOverview(cooperativeId);
  const query = useQuery({
    queryKey: ["rain-daily", cooperativeId, days],
    queryFn: () =>
      unwrap(api.GET("/cooperatives/{cooperative_id}/series/rain-daily", { params: { path: { cooperative_id: cooperativeId! }, query: { days } } })),
    enabled: Boolean(cooperativeId),
    staleTime: 0,
    retry: false,
  });
  const signature = overview.data
    ? overviewPoints(overview.data, "rain_gauge")
        .map((p) => `${p.id}:${p.rain?.today_mm ?? "none"}`)
        .join("|")
    : undefined;
  const { refetch } = query;
  useOnChange(signature, () => void refetch());
  return query;
}

/**
 * Peat water depth of one well (L-G2): reloaded when that point's `peat.depth_cm` or
 * `measured_at` changes in the polled overview, never on a timer.
 */
export function useLivePeatSeries(cooperativeId: string | undefined, pointId: string, hours: number) {
  const overview = useOverview(cooperativeId);
  const query = useQuery({
    queryKey: ["peat-depth", cooperativeId, pointId, hours],
    queryFn: () =>
      unwrap(
        api.GET("/cooperatives/{cooperative_id}/series/peat-depth", {
          params: { path: { cooperative_id: cooperativeId! }, query: { monitoring_point_id: pointId, hours } },
        }),
      ),
    enabled: Boolean(cooperativeId),
    staleTime: 0,
    retry: false,
  });
  const peat = overview.data?.points.find((p) => p.id === pointId)?.peat;
  const signature = overview.data ? `${peat?.depth_cm ?? "none"}|${peat?.measured_at ?? ""}` : undefined;
  const { refetch } = query;
  useOnChange(signature, () => void refetch());
  return query;
}

export const CENSUS_PAGE_SIZE = 20;

/** listCensusSurveys, newest first; `blockId` null = all blocks. Paged by `before = next_before`. */
export function useCensusSurveys(cooperativeId: string | undefined, blockId: string | null) {
  return useInfiniteQuery({
    queryKey: ["census-surveys", cooperativeId, blockId],
    queryFn: ({ pageParam }) =>
      unwrap(
        api.GET("/cooperatives/{cooperative_id}/census-surveys", {
          params: {
            path: { cooperative_id: cooperativeId! },
            query: { block_id: blockId ?? undefined, limit: CENSUS_PAGE_SIZE, before: pageParam ?? undefined },
          },
        }),
      ),
    initialPageParam: null as string | null,
    getNextPageParam: (last) => last.next_before,
    enabled: Boolean(cooperativeId),
    staleTime: 0,
    retry: false,
  });
}

/** The newest survey of one block (the summary above the list); one small request per block. */
export function useLatestCensusPerBlock(cooperativeId: string | undefined, blockIds: readonly string[]) {
  return useQueries({
    queries: blockIds.map((id) => ({
      queryKey: ["census-surveys", cooperativeId, "latest", id],
      queryFn: () =>
        unwrap(
          api.GET("/cooperatives/{cooperative_id}/census-surveys", {
            params: { path: { cooperative_id: cooperativeId! }, query: { block_id: id, limit: 1 } },
          }),
        ),
      enabled: Boolean(cooperativeId),
      staleTime: 0,
      retry: false,
    })),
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

/** Page size of the message list (contract default 50). */
export const NOTIFICATIONS_PAGE_SIZE = 20;

/** What of the overview's latest messages should make the message list reload (new, or a new status). */
function notificationSignature(n: Overview["latest_notifications"][number]): string {
  return `${n.id}:${n.status}:${n.attempt_count}:${n.status_updated_at}`;
}

/**
 * listNotifications for an optional status filter, page by page (`before` = next_before).
 * Loaded on open (never stale, so a message that arrived while another screen was open shows),
 * never polled (K34): reloads all loaded pages when overview.latest_notifications changes. Office roles only (K46); `enabled` keeps a field officer from asking.
 */
export function useNotificationList(cooperativeId: string | undefined, status: Schemas["NotificationStatus"] | null, enabled: boolean) {
  const overview = useOverview(cooperativeId);
  const query = useInfiniteQuery({
    queryKey: ["notifications", cooperativeId, status],
    queryFn: ({ pageParam }) =>
      unwrap(
        api.GET("/cooperatives/{cooperative_id}/notifications", {
          params: {
            path: { cooperative_id: cooperativeId! },
            query: { status: status ? [status] : undefined, limit: NOTIFICATIONS_PAGE_SIZE, before: pageParam ?? undefined },
          },
        }),
      ),
    initialPageParam: null as string | null,
    getNextPageParam: (last) => last.next_before,
    enabled: Boolean(cooperativeId) && enabled,
    staleTime: 0,
    retry: false,
  });
  const signature = overview.data?.latest_notifications.map(notificationSignature).join("|");
  const { refetch } = query;
  useOnChange(signature, () => void refetch());
  return query;
}

// ── Follow-up (W09): acknowledge, resolve, record actions, report PDF ───────────────────────

type ActionCreate = Schemas["ActionCreate"];

/** After any change to an alert: its detail, the lists and the overview reload (no new poll). */
function useRefreshAlerts(cooperativeId: string | undefined) {
  const client = useQueryClient();
  return (alertId?: string) =>
    Promise.all([
      alertId ? client.invalidateQueries({ queryKey: ["alert", cooperativeId, alertId] }) : undefined,
      client.invalidateQueries({ queryKey: ["alerts", cooperativeId] }),
      client.invalidateQueries({ queryKey: ["overview", cooperativeId] }),
      client.invalidateQueries({ queryKey: ["actions", cooperativeId] }),
      client.invalidateQueries({ queryKey: ["monthly-report", cooperativeId] }),
    ]);
}

/** acknowledgeAlert (open → acknowledged). Manager, ICS, admin. */
export function useAcknowledgeAlert(cooperativeId: string, alertId: string) {
  const refresh = useRefreshAlerts(cooperativeId);
  return useMutation({
    mutationFn: () =>
      unwrap(
        api.POST("/cooperatives/{cooperative_id}/alerts/{alert_id}/acknowledge", {
          params: { path: { cooperative_id: cooperativeId, alert_id: alertId } },
        }),
      ),
    onSettled: () => refresh(alertId),
  });
}

/** resolveAlert: a required note and, optionally, the action recorded in the same request. */
export function useResolveAlert(cooperativeId: string, alertId: string) {
  const refresh = useRefreshAlerts(cooperativeId);
  return useMutation({
    mutationFn: (body: Schemas["ResolveAlertRequest"]) =>
      unwrap(
        api.POST("/cooperatives/{cooperative_id}/alerts/{alert_id}/resolve", {
          params: { path: { cooperative_id: cooperativeId, alert_id: alertId } },
          body,
        }),
      ),
    // Also on error: a 409 means someone else closed it, so the detail must reload.
    onSettled: () => refresh(alertId),
  });
}

/** createAction (all roles). Not queued offline: the offline queue is for census only (W08). */
export function useCreateAction(cooperativeId: string) {
  const refresh = useRefreshAlerts(cooperativeId);
  return useMutation({
    mutationFn: (body: ActionCreate) =>
      unwrap(api.POST("/cooperatives/{cooperative_id}/actions", { params: { path: { cooperative_id: cooperativeId } }, body })),
    onSuccess: (_a, body) => refresh(body.alert_id ?? undefined),
  });
}

/** listMonthlyReportFiles, loaded once per visit to Rekap; generating a PDF reloads it. Office roles only. */
export function useReportFiles(cooperativeId: string | undefined, enabled: boolean) {
  return useQuery({
    queryKey: ["report-files", cooperativeId],
    queryFn: () => unwrap(api.GET("/cooperatives/{cooperative_id}/reports/monthly", { params: { path: { cooperative_id: cooperativeId! } } })),
    enabled: Boolean(cooperativeId) && enabled,
    staleTime: 0,
    retry: false,
  });
}

/** generateMonthlyReportPdf for one month (the server builds it now, 01 Bagian 3e). */
export function useGenerateReportPdf(cooperativeId: string, period: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () =>
      unwrap(api.POST("/cooperatives/{cooperative_id}/reports/monthly/{period}/pdf", { params: { path: { cooperative_id: cooperativeId, period } } })),
    onSuccess: () => client.invalidateQueries({ queryKey: ["report-files", cooperativeId] }),
  });
}

/** L-D4 Kesehatan sistem: loaded when the screen opens, then only by "Muat ulang" (K34, no polling). */
export function useSystemHealth(cooperativeId: string | undefined) {
  return useQuery({
    queryKey: ["system-health", cooperativeId],
    queryFn: () =>
      unwrap(api.GET("/cooperatives/{cooperative_id}/system-health", { params: { path: { cooperative_id: cooperativeId! } } })),
    enabled: Boolean(cooperativeId),
    staleTime: 0,
    retry: false,
  });
}
