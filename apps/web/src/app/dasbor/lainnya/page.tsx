"use client";

import { ChevronRight } from "lucide-react";
import Link from "next/link";
import { AccountSummary, SignOutButton } from "@/components/shell/account";
import { NAV_ICONS } from "@/components/shell/icons";
import { Screen } from "@/components/shell/screen";
import { moreDestinations } from "@/lib/nav";
import { useSession } from "@/lib/session/context";

/** Admin "Lainnya": a labelled list, not a hidden menu (D04 Bagian 3, RR9), plus the account. */
export default function MorePage() {
  const { me } = useSession();
  return (
    <Screen title="Lainnya">
      <ul className="divide-y divide-border overflow-hidden rounded-lg border border-border bg-card">
        {moreDestinations().map((d) => {
          const Icon = NAV_ICONS[d.icon];
          return (
            <li key={d.id}>
              <Link href={d.href} className="flex min-h-14 items-center gap-3 px-4 text-body-lg font-medium hover:bg-muted">
                <Icon aria-hidden className="size-6 shrink-0 text-primary" />
                <span className="flex-1">{d.label === "Sensus" ? "Isi sensus" : d.label}</span>
                <ChevronRight aria-hidden className="size-5 text-muted-foreground" />
              </Link>
            </li>
          );
        })}
      </ul>
      <section aria-label="Akun" className="mt-6 flex items-center justify-between gap-4 rounded-lg border border-border bg-card p-4">
        <AccountSummary me={me} />
        <SignOutButton />
      </section>
    </Screen>
  );
}
