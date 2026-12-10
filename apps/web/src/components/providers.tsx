"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

const MOCKING = process.env.NEXT_PUBLIC_API_MOCKING === "enabled";

export function makeQueryClient() {
  return new QueryClient({
    defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: false } },
  });
}

// One start per page load: React StrictMode runs effects twice in dev, and MSW refuses to
// configure an already enabled network.
let workerStart: Promise<unknown> | null = null;
function startWorker() {
  workerStart ??= import("@/mocks/browser").then(({ worker }) =>
    worker.start({ onUnhandledFrame: "bypass", quiet: true }),
  );
  return workerStart;
}

const ApiReadyContext = createContext(true);

/** False until the MSW worker is running (only when NEXT_PUBLIC_API_MOCKING=enabled). */
export function useApiReady() {
  return useContext(ApiReadyContext);
}

export function Providers({ children }: { children: ReactNode }) {
  const [client] = useState(makeQueryClient);
  const [ready, setReady] = useState(!MOCKING);
  useEffect(() => {
    if (!MOCKING) return;
    let active = true;
    startWorker().then(() => active && setReady(true));
    return () => {
      active = false;
    };
  }, []);
  return (
    <ApiReadyContext.Provider value={ready}>
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    </ApiReadyContext.Provider>
  );
}
