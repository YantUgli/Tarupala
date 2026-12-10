import type { ReactNode } from "react";
import { SentinelMotif } from "./sentinel-motif";

/** Neutral empty state: one plain sentence + a small sentinel motif (D04 4.0). */
export function EmptyState({ children, action }: { children: ReactNode; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-start gap-3 rounded-lg border border-border bg-card p-5">
      <SentinelMotif className="text-border" />
      <p className="text-body text-muted-foreground">{children}</p>
      {action}
    </div>
  );
}
