"use client";

import { useSyncExternalStore } from "react";

/** Tailwind `lg` (D04 5a): side navigation from 1024 px, bottom tabs below. */
export const DESKTOP_QUERY = "(min-width: 1024px)";

/** matchMedia as React state. The server snapshot is the phone layout (mobile-first). */
export function useMediaQuery(query: string): boolean {
  return useSyncExternalStore(
    (onChange) => {
      const mql = window.matchMedia(query);
      mql.addEventListener("change", onChange);
      return () => mql.removeEventListener("change", onChange);
    },
    () => window.matchMedia(query).matches,
    () => false,
  );
}
