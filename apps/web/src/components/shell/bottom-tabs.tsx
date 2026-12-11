"use client";

import Link from "next/link";
import { activeHref, tabsFor, type Role } from "@/lib/nav";
import { cn } from "@/lib/utils";
import { NAV_ICONS } from "./icons";

/** Bottom tabs for phones and tablets (<1024 px): icon + label, targets ≥48 px (D04 5a). */
export function BottomTabs({ role, pathname }: { role: Role; pathname: string }) {
  const items = tabsFor(role);
  const active = activeHref(items, pathname);
  return (
    <nav
      aria-label="Navigasi utama"
      data-testid="bottom-tabs"
      className="fixed inset-x-0 bottom-0 z-10 border-t border-border bg-card pb-[env(safe-area-inset-bottom)] lg:hidden stage:hidden print:hidden"
    >
      <ul className="mx-auto grid max-w-xl" style={{ gridTemplateColumns: `repeat(${items.length}, minmax(0, 1fr))` }}>
        {items.map((d) => {
          const Icon = NAV_ICONS[d.icon];
          const current = d.href === active;
          return (
            <li key={d.id}>
              <Link
                href={d.href}
                aria-current={current ? "page" : undefined}
                className={cn(
                  "flex min-h-16 flex-col items-center justify-center gap-1 px-1 text-label text-muted-foreground",
                  current && "text-primary",
                )}
              >
                <span className={cn("grid h-8 w-14 place-items-center rounded-full", current && "bg-primary-subtle")}>
                  <Icon aria-hidden className="size-6" />
                </span>
                <span className={cn(current && "font-bold")}>{d.label}</span>
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
