"use client";

import { BlocksScreen } from "@/components/blocks/blocks-screen";
import { Screen } from "@/components/shell/screen";

/** L-D3 Blok dan titik pantau, baca saja (admin). Tambah/ubah adalah P1. */
export default function BlocksPage() {
  return (
    <Screen title="Blok & titik pantau">
      <BlocksScreen />
    </Screen>
  );
}
