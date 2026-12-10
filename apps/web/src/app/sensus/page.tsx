"use client";

import { AppShell } from "@/components/app-shell";
import { CensusForm } from "@/components/census/census-form";
import { WithCooperative } from "@/components/with-cooperative";

export default function CensusPage() {
  return (
    <AppShell title="Isi sensus">
      <WithCooperative>{(id) => <CensusForm cooperativeId={id} />}</WithCooperative>
    </AppShell>
  );
}
