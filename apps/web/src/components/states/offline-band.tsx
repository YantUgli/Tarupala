import { WifiOff } from "lucide-react";

/**
 * Neutral band when the server cannot be reached (D04 4.0, RR17). The old data stays on
 * screen; this is never yellow or red (docs/04 principle 6).
 */
export function OfflineBand({ lastTime }: { lastTime: string | null }) {
  return (
    <div role="status" data-testid="offline-band" className="border-b border-border bg-sim text-sim-foreground print:hidden">
      <p className="mx-auto flex max-w-6xl items-center gap-2 px-4 py-2 text-label lg:px-8">
        <WifiOff aria-hidden className="size-4 shrink-0" />
        {lastTime ? `Tidak tersambung. Data terakhir ${lastTime}.` : "Tidak tersambung."}
      </p>
    </div>
  );
}
