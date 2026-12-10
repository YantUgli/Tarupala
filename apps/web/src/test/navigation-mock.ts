/**
 * Test stand-in for next/navigation: a tiny in-memory router so the real pages, layouts and
 * redirects run under Vitest. Use with `vi.mock("next/navigation", () => navigationMock)`.
 */
import { useSyncExternalStore } from "react";

const listeners = new Set<() => void>();
let url = new URL("http://localhost/masuk");

export const location = {
  get pathname() {
    return url.pathname;
  },
  get search() {
    return url.search;
  },
  go(to: string) {
    url = new URL(to, url);
    listeners.forEach((l) => l());
  },
};

function subscribe(l: () => void) {
  listeners.add(l);
  return () => listeners.delete(l);
}

const router = {
  push: (to: string) => location.go(to),
  replace: (to: string) => location.go(to),
  back: () => {},
  forward: () => {},
  refresh: () => {},
  prefetch: () => {},
};

export const navigationMock = {
  useRouter: () => router,
  usePathname: () => useSyncExternalStore(subscribe, () => url.pathname),
  useSearchParams: () => {
    const search = useSyncExternalStore(subscribe, () => url.search);
    return new URLSearchParams(search);
  },
  redirect: (to: string) => location.go(to),
};

export function useLocationKey() {
  return useSyncExternalStore(subscribe, () => url.pathname + url.search);
}
