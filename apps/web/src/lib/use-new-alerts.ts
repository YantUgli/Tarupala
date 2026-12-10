"use client";

import { useEffect, useRef, useState } from "react";

/** How long the neutral BARU badge stays on an alert that arrived through polling (D06, RR11). */
export const NEW_BADGE_MS = 10_000;

type Track = { key: string | null; seen: ReadonlySet<string> | null; fresh: ReadonlySet<string> };

/**
 * Ids of alerts that appeared in `open_alerts.items` through a later poll, not on the first
 * load (W03 langkah 5). Each id stays "new" for NEW_BADGE_MS, then drops out; no animation.
 * `ids` is undefined while the first overview is loading.
 */
export function useNewAlertIds(ids: readonly string[] | undefined): ReadonlySet<string> {
  const [track, setTrack] = useState<Track>({ key: null, seen: null, fresh: new Set() });

  // Derive from the polled ids during render (React's "adjust state on prop change" pattern).
  const key = ids ? ids.join(",") : null;
  if (ids && key !== track.key) {
    const fresh = new Set(track.fresh);
    if (track.seen) for (const id of ids) if (!track.seen.has(id)) fresh.add(id);
    setTrack({ key, seen: new Set([...(track.seen ?? []), ...ids]), fresh });
  }

  // One timer per fresh id, started when it first shows up.
  const timers = useRef(new Map<string, ReturnType<typeof setTimeout>>());
  useEffect(() => {
    const map = timers.current;
    for (const id of track.fresh) {
      if (map.has(id)) continue;
      map.set(
        id,
        setTimeout(() => {
          map.delete(id);
          setTrack((t) => {
            const fresh = new Set(t.fresh);
            fresh.delete(id);
            return { ...t, fresh };
          });
        }, NEW_BADGE_MS),
      );
    }
  }, [track.fresh]);
  useEffect(() => {
    const map = timers.current;
    return () => {
      map.forEach(clearTimeout);
      map.clear();
    };
  }, []);

  return track.fresh;
}
