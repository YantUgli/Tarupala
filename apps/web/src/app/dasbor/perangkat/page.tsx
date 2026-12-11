"use client";

import { DevicesScreen } from "@/components/devices/devices-screen";
import { Screen } from "@/components/shell/screen";

/** L-D2 Perangkat (admin, read only). */
export default function DevicesPage() {
  return (
    <Screen title="Perangkat">
      <DevicesScreen />
    </Screen>
  );
}
