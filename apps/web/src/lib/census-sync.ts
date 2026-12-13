"use client";

import type { QueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { api, type CensusSurveyCreate, type Schemas } from "@/lib/api/client";
import { listQueue, removeSurvey, subscribeQueue, type QueuedSurvey } from "@/lib/census-queue";

type CensusSurvey = Schemas["CensusSurvey"];
type Problem = { field: string; message: string };

/** How one POST ended, in the terms the queue cares about (W08 langkah 1). */
export type SubmitOutcome =
  | { kind: "ok"; survey: CensusSurvey } // 201 new, 200 the same id again
  | { kind: "network" } // no answer: no signal, server down, timeout
  | { kind: "server"; status: number } // 5xx
  | { kind: "unauthorized" } // 401: session ended
  | { kind: "conflict" } // 409: id already used with other numbers (K7: no conflict handling)
  | { kind: "invalid"; problems: Problem[] } // 422
  | { kind: "other"; status: number }; // any other 4xx

/** A request that has not answered after this long counts as "no network" (slow mobile signal). */
export const SUBMIT_TIMEOUT_MS = 20_000;

export async function submitSurvey(cooperativeId: string, body: CensusSurveyCreate): Promise<SubmitOutcome> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), SUBMIT_TIMEOUT_MS);
  try {
    const { data, error, response } = await api.POST("/cooperatives/{cooperative_id}/census-surveys", {
      params: { path: { cooperative_id: cooperativeId } },
      body,
      signal: controller.signal,
    });
    if (data) return { kind: "ok", survey: data };
    if (response.status === 401) return { kind: "unauthorized" };
    if (response.status === 409) return { kind: "conflict" };
    if (response.status >= 500) return { kind: "server", status: response.status };
    if (response.status === 422) {
      const problems = (error as { errors?: Problem[] } | undefined)?.errors ?? [];
      return { kind: "invalid", problems };
    }
    return { kind: "other", status: response.status };
  } catch {
    return { kind: "network" };
  } finally {
    clearTimeout(timer);
  }
}

/** Should an isian that ended like this wait in the queue? (network, 5xx, 401; not 4xx, K7). */
export function shouldQueue(o: SubmitOutcome): boolean {
  return o.kind === "network" || o.kind === "server" || o.kind === "unauthorized";
}

// ── What the screens show about sending, as one small external store ────────────────────────

export type Dropped = { reason: "conflict" | "invalid"; message?: string };

export type SyncState = {
  flushing: boolean;
  /** Isian sent from the queue in this page load, by id (the form screen shows its own). */
  sent: Record<string, CensusSurvey>;
  /** Isian the server will never take (409/422): removed from the queue, told to the officer. */
  dropped: Record<string, Dropped>;
  /** "Terkirim 09.14" on the Beranda: server time of the last isian that went through. */
  notice: { receivedAt: string } | null;
  /** Number of dropped isian the Beranda has not told about yet. */
  droppedNotice: number;
  /** The last flush ended on no answer / 5xx (a neutral "belum tersambung" line). */
  lastFailed: boolean;
};

const INITIAL: SyncState = { flushing: false, sent: {}, dropped: {}, notice: null, droppedNotice: 0, lastFailed: false };
let state = INITIAL;
const stateListeners = new Set<() => void>();

function setState(patch: Partial<SyncState>) {
  state = { ...state, ...patch };
  for (const fn of stateListeners) fn();
}

function subscribeState(fn: () => void) {
  stateListeners.add(fn);
  return () => stateListeners.delete(fn);
}

export function useCensusSync(): SyncState {
  return useSyncExternalStore(subscribeState, () => state, () => INITIAL);
}

export function dismissSentNotice() {
  setState({ notice: null });
}

export function dismissDroppedNotice() {
  setState({ droppedNotice: 0 });
}

/** Forget everything in memory (tests; the queue itself is in IndexedDB). */
export function resetCensusSync() {
  inFlight = null;
  state = INITIAL;
  stateListeners.clear();
}

// ── Sending the queue ───────────────────────────────────────────────────────────────────────

export type FlushResult = {
  sent: CensusSurvey[];
  dropped: { id: string; reason: Dropped["reason"] }[];
  /** Why it stopped before the end of the queue; null = went through every isian. */
  blocked: "network" | "unauthorized" | null;
};

const EMPTY: FlushResult = { sent: [], dropped: [], blocked: null };
let inFlight: Promise<FlushResult> | null = null;

/**
 * Send every queued isian of this cooperative, oldest first, one POST at a time, each with its
 * own saved `id` (so the server answers 200 for one it already has, never a second isian).
 * Only one run at a time in this page: a second trigger (online + the button, say) gets the
 * run already going instead of sending again.
 */
export function flushQueue(cooperativeId: string, queryClient: QueryClient): Promise<FlushResult> {
  inFlight ??= run(cooperativeId, queryClient).finally(() => {
    inFlight = null;
    setState({ flushing: false });
  });
  return inFlight;
}

async function run(cooperativeId: string, queryClient: QueryClient): Promise<FlushResult> {
  const items = (await listQueue()).filter((q) => q.cooperative_id === cooperativeId);
  if (!items.length) return EMPTY;
  setState({ flushing: true });
  const result: FlushResult = { sent: [], dropped: [], blocked: null };
  for (const item of items) {
    const outcome = await submitSurvey(item.cooperative_id, item.payload);
    if (outcome.kind === "ok") {
      await removeSurvey(item.id);
      result.sent.push(outcome.survey);
      setState({ sent: { ...state.sent, [item.id]: outcome.survey }, notice: { receivedAt: outcome.survey.received_at } });
    } else if (outcome.kind === "conflict" || outcome.kind === "invalid") {
      // The server will never take this one as it is. Same as W05: tell the officer, no retry.
      await removeSurvey(item.id);
      const reason = outcome.kind;
      const message = outcome.kind === "invalid" ? outcome.problems[0]?.message : undefined;
      result.dropped.push({ id: item.id, reason });
      setState({ dropped: { ...state.dropped, [item.id]: { reason, message } }, droppedNotice: state.droppedNotice + 1 });
    } else if (outcome.kind === "unauthorized") {
      result.blocked = "unauthorized"; // stays queued; the API client already sent the app to /masuk
      break;
    } else if (outcome.kind === "network" || outcome.kind === "server") {
      result.blocked = "network"; // the server is not answering: do not hammer it with the rest
      break;
    }
    // "other" (403, 404, 429…): leave this one queued and go on with the next.
  }
  setState({ lastFailed: result.blocked === "network" });
  if (result.sent.length) {
    void queryClient.invalidateQueries({ queryKey: ["overview", cooperativeId] });
    void queryClient.invalidateQueries({ queryKey: ["census-surveys", cooperativeId] });
  }
  return result;
}

// ── React hooks ─────────────────────────────────────────────────────────────────────────────

/** The queued isian of one cooperative, oldest first, kept current while the tab is open. */
export function useCensusQueue(cooperativeId: string | undefined): { items: QueuedSurvey[]; loaded: boolean } {
  const [items, setItems] = useState<QueuedSurvey[]>([]);
  const [loaded, setLoaded] = useState(false);
  useEffect(() => {
    let active = true;
    const load = () =>
      void listQueue().then((all) => {
        if (!active) return;
        setItems(all.filter((q) => q.cooperative_id === cooperativeId));
        setLoaded(true);
      });
    load();
    const off = subscribeQueue(load);
    // Another tab of the same phone may have changed the queue meanwhile.
    const onVisible = () => document.visibilityState === "visible" && load();
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      active = false;
      off();
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [cooperativeId]);
  return { items, loaded };
}

/** First retry after 15 s, doubling to at most 5 minutes (W08 langkah 2), only while the queue has isian. */
export const RETRY_FIRST_MS = 15_000;
export const RETRY_MAX_MS = 300_000;
export const retryDelay = (failures: number) => Math.min(RETRY_FIRST_MS * 2 ** failures, RETRY_MAX_MS);

/**
 * Sends the queue by itself: when the app opens, on `online`, when the tab becomes visible
 * again, and — only while the queue is not empty — on a growing timer. The timer exists
 * because `online` does not fire when only the API is down (docker compose stop api); it
 * stops as soon as the queue is empty, so it is not a poll (K34).
 */
export function useCensusAutoFlush(cooperativeId: string, queryClient: QueryClient) {
  const { items } = useCensusQueue(cooperativeId);
  const failures = useRef(0);

  const attempt = useCallback(async () => {
    const r = await flushQueue(cooperativeId, queryClient);
    failures.current = r.blocked ? failures.current + 1 : 0;
  }, [cooperativeId, queryClient]);

  useEffect(() => {
    void attempt();
    const onOnline = () => {
      failures.current = 0;
      void attempt();
    };
    const onVisible = () => document.visibilityState === "visible" && void attempt();
    window.addEventListener("online", onOnline);
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      window.removeEventListener("online", onOnline);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [attempt]);

  const waiting = items.length > 0;
  useEffect(() => {
    if (!waiting) {
      failures.current = 0;
      return;
    }
    let timer: ReturnType<typeof setTimeout>;
    let stopped = false;
    const schedule = () => {
      timer = setTimeout(async () => {
        await attempt();
        if (!stopped) schedule();
      }, retryDelay(failures.current));
    };
    schedule();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [waiting, attempt]);
}
