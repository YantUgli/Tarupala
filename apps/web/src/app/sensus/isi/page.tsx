"use client";

import { CensusForm } from "@/components/census/census-form";
import { Screen } from "@/components/shell/screen";
import { useSession } from "@/lib/session/context";

/** L-C1–L-C4 census. Step-by-step phone screens are W03+; this is the W01 form. */
export default function CensusFormPage() {
  const { cooperative } = useSession();
  return (
    <Screen title="Isi sensus">
      <CensusForm cooperativeId={cooperative.id} />
    </Screen>
  );
}
