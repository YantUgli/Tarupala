"use client";

import { DemoPanel } from "@/components/demo/demo-panel";
import { Screen } from "@/components/shell/screen";

/** L-D1 Panel peragaan (admin only, see nav.ts). Never projected. */
export default function DemoPanelPage() {
  return (
    <Screen title="Panel peragaan">
      <DemoPanel />
    </Screen>
  );
}
