"use client";

import { ClipboardList } from "lucide-react";
import Link from "next/link";
import { ProtectiveArcMotif } from "@/components/states/sentinel-motif";
import { activeHref, canUseStage, DESTINATIONS, hasCensusButton, sideNavFor, type Me } from "@/lib/nav";
import { cn } from "@/lib/utils";
import { AccountSummary, initials, SignOutButton } from "./account";
import { NAV_ICONS } from "./icons";
import { TarupalaEmblem } from "./logo";
import { StageToggle } from "./stage-toggle";

/**
 * Anchored forest-green left navigation rail on desktop (≥1024 px, Option B).
 * Uses the official Brandsheet negative Tarupala emblem (Slide 7) and subtle protective-arc
 * geometry (Slide 10), keeping accent-sprout strictly on primary surfaces (K44).
 */
export function SideNav({ me, cooperativeName, pathname }: { me: Me; cooperativeName: string; pathname: string }) {
  const items = sideNavFor(me.user.role);
  const active = activeHref(items, pathname);
  const dense = items.length > 6;
  return (
    <aside
      data-testid="side-nav"
      className="relative hidden overflow-hidden bg-sidebar text-sidebar-foreground lg:sticky lg:top-0 lg:flex lg:h-dvh lg:flex-col stage:hidden print:hidden"
    >
      <ProtectiveArcMotif className="absolute -top-6 -right-12 w-56 opacity-35" />

      <div className="relative flex items-center gap-3 border-b border-sidebar-border px-4 py-4">
        <TarupalaEmblem variant="negative" className="size-10" />
        <div className="min-w-0">
          <p className="text-heading leading-tight font-bold tracking-tight text-primary-foreground">Tarupala</p>
          <p className="truncate text-label text-primary-muted-foreground">{cooperativeName}</p>
        </div>
      </div>

      <nav aria-label="Navigasi utama" className={cn("relative flex-1 overflow-y-auto px-3", dense ? "py-2.5" : "py-4")}>
        <ul className={dense ? "space-y-0.5" : "space-y-1"}>
          {items.map((d) => {
            const Icon = NAV_ICONS[d.icon];
            const current = d.href === active;
            return (
              <li key={d.id}>
                <Link
                  href={d.href}
                  aria-current={current ? "page" : undefined}
                  className={cn(
                    "flex items-center gap-3 rounded-md px-3 font-medium transition-colors duration-150 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sidebar-ring",
                    dense ? "h-10 text-body" : "h-11 text-body",
                    current
                      ? "bg-primary-raised font-bold text-primary-foreground"
                      : "text-primary-muted-foreground hover:bg-primary-raised/60 hover:text-primary-foreground",
                  )}
                >
                  <Icon
                    aria-hidden
                    className={cn("size-5 shrink-0", current ? "text-accent-sprout" : "text-primary-muted-foreground")}
                  />
                  <span className="truncate">{d.label}</span>
                  {current && <span aria-hidden className="ml-auto size-2 shrink-0 rounded-full bg-accent-sprout" />}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>

      <div className={cn("relative border-t border-sidebar-border px-3", dense ? "space-y-1.5 py-2.5" : "space-y-2.5 py-3.5")}>
        {hasCensusButton(me.user.role) && (
          <Link
            href={DESTINATIONS.census.href}
            className="inline-flex h-11 w-full items-center justify-center gap-2 rounded-md border border-primary-muted-foreground/30 bg-primary-raised px-4 text-body-lg text-primary-foreground transition-colors duration-150 hover:bg-card hover:text-primary focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sidebar-ring"
          >
            <ClipboardList aria-hidden className="size-5 shrink-0" />
            Isi sensus
          </Link>
        )}
        {canUseStage(me.user.role) && <StageToggle tone="dark" />}
      </div>

      <div className={cn("relative border-t border-sidebar-border px-4", dense ? "space-y-1 py-2.5" : "space-y-2 py-3.5")}>
        <div className="flex items-center gap-3">
          <span
            aria-hidden
            className="grid size-9 shrink-0 place-items-center rounded-full border border-primary-muted-foreground/25 bg-primary-raised text-label font-bold text-primary-foreground"
          >
            {initials(me.user.name)}
          </span>
          <AccountSummary me={me} tone="dark" />
        </div>
        <SignOutButton className="-ml-3 h-10 w-full justify-start text-body text-primary-muted-foreground hover:bg-primary-raised hover:text-primary-foreground" />
      </div>
    </aside>
  );
}
