import type { ReactNode } from "react";
import { DemoChip } from "@/components/states/demo-chip";
import { SentinelMotif } from "@/components/states/sentinel-motif";
import { LogoMark } from "./logo";

/**
 * Header (D04 4.0, DESIGN.md Do): only the logo, the cooperative name, "Diperbarui HH.MM" and
 * the PERAGAAN chip. Never a yellow/red status badge. `account` is the labelled account
 * button on phones (L-U2); on desktop the account sits under the side navigation.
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
    <header data-testid="app-header" className="bg-primary text-primary-foreground print:hidden">
      <div className="flex h-16 items-center gap-2 px-3 sm:gap-3 sm:px-4 lg:px-6 stage:h-[84px]">
        <LogoMark />
        <span className="hidden text-heading lg:inline stage:text-stage-heading">Tarupala</span>
        <span aria-hidden className="hidden h-8 w-px bg-primary-raised lg:block" />
        <div className="min-w-0 flex-1 lg:flex-none">
          <p className="truncate text-label lg:text-body stage:text-stage-body-lg stage:font-bold">{cooperativeName}</p>
          {updatedAt && (
            <p data-testid="updated-at-mobile" className="text-label whitespace-nowrap text-primary-muted-foreground lg:hidden">
              Diperbarui {updatedAt}
            </p>
          )}
        </div>
        <SentinelMotif count={5} className="hidden text-accent-sprout stage:block" />
        <div className="ml-auto flex shrink-0 items-center gap-2 sm:gap-3 lg:gap-4">
          {updatedAt && (
            <span data-testid="updated-at" className="hidden text-body text-primary-muted-foreground lg:inline">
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
