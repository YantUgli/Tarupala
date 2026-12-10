"use client";

import type { ReactNode } from "react";
import { useApiReady } from "@/components/providers";
import { useMe } from "@/lib/api/queries";

/**
 * Resolves the cooperative of the signed-in user from GET /auth/me.
 * W01 has no real login: with MSW this is the contract example MeManager. Login is W02.
 */
export function WithCooperative({ children }: { children: (cooperativeId: string) => ReactNode }) {
  const ready = useApiReady();
  const { data, isPending, error } = useMe(ready);
  if (!ready || isPending) return <p className="text-body text-muted-foreground">Memuat…</p>;
  if (error) return <p className="text-body">Belum masuk. Buka halaman Masuk.</p>;
  return <>{children(data.user.cooperative_id ?? data.cooperatives[0].id)}</>;
}
