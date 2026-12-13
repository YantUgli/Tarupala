"use client";

import { Screen } from "@/components/shell/screen";
import { SettingsScreen } from "@/components/settings/settings-screen";

/** L-S1 Pengaturan, baca saja (pengurus, admin). L-S2/L-S3 are P1. */
export default function SettingsPage() {
  return (
    <Screen title="Pengaturan">
      <SettingsScreen />
    </Screen>
  );
}
