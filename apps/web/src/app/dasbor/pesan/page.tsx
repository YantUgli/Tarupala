"use client";

import { MessagesScreen } from "@/components/messages/messages-screen";
import { Screen } from "@/components/shell/screen";

/** L-N1 Pesan WhatsApp (pengurus, ICS, admin; petugas tidak, K46). */
export default function MessagesPage() {
  return (
    <Screen title="Pesan">
      <MessagesScreen />
    </Screen>
  );
}
