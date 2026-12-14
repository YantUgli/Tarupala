"use client";

import { HealthScreen } from "@/components/health/health-screen";
import { Screen } from "@/components/shell/screen";

/** L-D4 Kesehatan sistem (admin only, see nav.ts). Not part of Mode panggung. */
export default function HealthPage() {
  return (
    <Screen title="Kesehatan sistem">
      <HealthScreen />
    </Screen>
  );
}
