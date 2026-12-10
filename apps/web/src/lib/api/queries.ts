"use client";

import { useQuery } from "@tanstack/react-query";
import { useOptionalSession } from "@/lib/session/context";
import type { Overview } from "./client";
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
