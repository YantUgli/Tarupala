"use client";

import { createContext, useContext } from "react";
import type { Me } from "@/lib/nav";

export type Session = {
  me: Me;
  cooperative: Me["cooperatives"][number];
};

/** Filled by the app shell once GET /auth/me answered; null on /masuk and in bare tests. */
export const SessionContext = createContext<Session | null>(null);

export function useOptionalSession() {
  return useContext(SessionContext);
}

export function useSession(): Session {
  const s = useContext(SessionContext);
  if (!s) throw new Error("useSession outside the app shell");
  return s;
}
