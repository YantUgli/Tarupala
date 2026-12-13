import type { ReactNode } from "react";
import { DemoChip } from "@/components/states/demo-chip";
import { SentinelMotif } from "@/components/states/sentinel-motif";
import { TarupalaEmblem } from "./logo";

/**
 * Header (D04 4.0, DESIGN.md Do): only the logo, the cooperative name, "Diperbarui HH.MM" and
 * the PERAGAAN chip. Never a yellow/red status badge.
 * - Mobile (<1024) & Mode panggung: full-width deep forest-green brand bar with the official
 *   negative Tarupala emblem (Brandsheet Slide 7).
 * - Desktop (≥1024, non-stage): airy warm-cream workspace bar beside the anchored forest sidebar.
 */
export function AppHeader({
  cooperativeName,
  updatedAt,
  demoMode,
  account,
}: {
  cooperativeName: string;
  updatedAt: string | null;
  demoMode: boolean;
  account?: ReactNode;
}) {
  return (
    <header
      data-testid="app-header"
      className="sticky top-0 z-20 bg-primary text-primary-foreground lg:static lg:border-b lg:border-border lg:bg-background lg:text-foreground stage:sticky stage:border-b-0 stage:bg-primary stage:text-primary-foreground print:hidden"
    >
      <div className="flex h-16 items-center gap-2.5 px-3 sm:gap-3 sm:px-4 lg:mx-auto lg:h-14 lg:max-w-[1424px] lg:px-8 stage:mx-0 stage:h-[84px] stage:max-w-none stage:px-6">
        <TarupalaEmblem variant="negative" className="size-10 lg:hidden stage:block stage:size-12" />
        <span className="hidden text-stage-heading font-bold tracking-tight stage:inline">Tarupala</span>
        <span aria-hidden className="hidden h-7 w-px bg-primary-raised stage:block" />
        <div className="min-w-0 flex-1 lg:flex lg:flex-none lg:items-baseline lg:gap-3 stage:block stage:flex-none">
          <p className="line-clamp-2 text-label leading-tight font-semibold lg:truncate lg:text-body lg:font-bold lg:text-foreground stage:truncate stage:text-stage-body-lg stage:font-bold stage:text-primary-foreground">
            {cooperativeName}
          </p>
          {updatedAt && (
            <p data-testid="updated-at-mobile" className="text-label whitespace-nowrap text-primary-muted-foreground tabular lg:hidden">
              Diperbarui {updatedAt}
            </p>
          )}
        </div>
        <SentinelMotif count={5} className="hidden text-accent-sprout stage:block" />
        <div className="ml-auto flex shrink-0 items-center gap-2 sm:gap-3 lg:gap-4">
          {updatedAt && (
            <span
              data-testid="updated-at"
              className="hidden text-label text-muted-foreground tabular lg:inline stage:text-body stage:text-primary-muted-foreground"
            >
              Diperbarui {updatedAt}
            </span>
          )}
          {demoMode && <DemoChip />}
          {account}
        </div>
      </div>
    </header>
  );
}
