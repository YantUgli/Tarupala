"use client";

import { AppShell } from "@/components/app-shell";
import { OverviewPanel } from "@/components/dashboard/overview-panel";
import { WithCooperative } from "@/components/with-cooperative";

export default function DashboardPage() {
  return (
    <AppShell title="Dasbor">
      <WithCooperative>{(id) => <OverviewPanel cooperativeId={id} />}</WithCooperative>
    </AppShell>
  );
}
