"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { setUnauthorizedHandler } from "@/lib/api/client";
// Aliased to an empty stub when mocking is off at build time (next.config.ts).
import { loadWorker } from "@/mocks/load";

/** /masuk?sesi=berakhir shows the neutral "session ended" line (D04 4.0). */
export const SESSION_ENDED_URL = "/masuk?sesi=berakhir";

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
  workerStart ??= loadWorker().then((worker) => worker.start({ onUnhandledFrame: "bypass", quiet: true }));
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
  const router = useRouter();

  // Any 401 (session gone) → back to sign-in with a neutral message; cached data is dropped.
  useEffect(() => {
    setUnauthorizedHandler(() => {
      if (window.location.pathname === "/masuk") return;
      client.clear();
      router.replace(SESSION_ENDED_URL);
    });
    return () => setUnauthorizedHandler(null);
  }, [client, router]);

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
