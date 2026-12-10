"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api } from "@/lib/api/client";

/** POST /auth/logout, then forget everything cached and go to /masuk (L-U2). */
export function useSignOut() {
  const client = useQueryClient();
  const router = useRouter();
  const [pending, setPending] = useState(false);
  async function signOut() {
    setPending(true);
    try {
      await api.POST("/auth/logout");
    } catch {
      // offline: still leave this device signed out locally
    }
    client.clear();
    router.replace("/masuk");
  }
  return { signOut, pending };
}
