"use client";

import { AlertsScreen } from "@/components/alerts/alerts-screen";

/**
 * L-A2 Rincian peringatan (phone: detail only; desktop: the list with this alert open).
 * The id is read from the path. Field officers never see message text (K46).
 */
export default function AlertDetailPage() {
  return <AlertsScreen />;
}
