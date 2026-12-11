"use client";

import { ClipboardList } from "lucide-react";
import Link from "next/link";
import { buttonVariants } from "@/components/ui/button";
import { activeHref, canUseStage, DESTINATIONS, hasCensusButton, sideNavFor, type Me } from "@/lib/nav";
import { cn } from "@/lib/utils";
import { AccountSummary, SignOutButton } from "./account";
import { NAV_ICONS } from "./icons";
import { StageToggle } from "./stage-toggle";

/** Labelled left navigation on desktop (≥1024 px), name + role at the bottom (D06 layar 1). */
export function SideNav({ me, pathname }: { me: Me; pathname: string }) {
  const items = sideNavFor(me.user.role);
  const active = activeHref(items, pathname);
  return (
    <aside data-testid="side-nav" className="hidden border-r border-border lg:flex lg:flex-col stage:hidden print:hidden">
      <nav aria-label="Navigasi utama" className="flex-1 p-3">
        <ul className="space-y-1">
          {items.map((d) => {
            const Icon = NAV_ICONS[d.icon];
            const current = d.href === active;
            return (
              <li key={d.id}>
                <Link
                  href={d.href}
                  aria-current={current ? "page" : undefined}
                  className={cn(
                    "flex h-12 items-center gap-3 rounded-md px-3 text-body-lg font-medium text-foreground hover:bg-muted",
                    current && "bg-primary-subtle font-bold text-primary hover:bg-primary-subtle",
                  )}
                >
                  <Icon aria-hidden className="size-6 shrink-0" />
                  {d.label}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>
      <div className="space-y-2 p-3">
        {hasCensusButton(me.user.role) && (
          <Link href={DESTINATIONS.census.href} className={cn(buttonVariants({ variant: "secondary" }), "w-full border-2 border-primary")}>
            <ClipboardList aria-hidden />
            Isi sensus
          </Link>
        )}
        {canUseStage(me.user.role) && <StageToggle />}
      </div>
      <div className="space-y-2 border-t border-border p-4">
        <AccountSummary me={me} />
        <SignOutButton className="-ml-3" />
      </div>
    </aside>
  );
}
