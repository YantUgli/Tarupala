"use client";

import { OverviewPanel } from "@/components/dashboard/overview-panel";
import { Screen } from "@/components/shell/screen";
import { useSession } from "@/lib/session/context";

/** L-B1 Beranda. Final layout (3 hal perlu dicek, Keadaan kebun, Pesan terakhir) is W03. */
export default function HomePage() {
  const { cooperative } = useSession();
  return (
    <Screen title="Beranda">
      <OverviewPanel cooperativeId={cooperative.id} />
    </Screen>
  );
}
