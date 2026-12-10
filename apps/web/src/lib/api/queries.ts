"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "./client";

/** Dashboard polling interval (K34). */
export const OVERVIEW_POLL_MS = 3000;

async function unwrap<T>(p: Promise<{ data?: T; error?: unknown; response: Response }>): Promise<T> {
  const { data, error, response } = await p;
  if (error !== undefined || data === undefined) {
    throw new Error(`API ${response.status} ${response.url}`);
  }
  return data;
}

export function useMe(enabled = true) {
  return useQuery({
    queryKey: ["me"],
    enabled,
    queryFn: () => unwrap(api.GET("/auth/me")),
    staleTime: Infinity,
  });
}

export function useOverview(cooperativeId: string | undefined) {
  return useQuery({
    queryKey: ["overview", cooperativeId],
    queryFn: () =>
      unwrap(api.GET("/cooperatives/{cooperative_id}/overview", { params: { path: { cooperative_id: cooperativeId! } } })),
    enabled: Boolean(cooperativeId),
    refetchInterval: OVERVIEW_POLL_MS,
    refetchIntervalInBackground: false,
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
