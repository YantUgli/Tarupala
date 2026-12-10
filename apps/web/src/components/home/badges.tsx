import { ChevronUp } from "lucide-react";
import type { AlertLevel } from "@/lib/alerts";
import type { Schemas } from "@/lib/api/client";
import { cn } from "@/lib/utils";

/*
 * Badges (DESIGN.md badge-*). Sizes follow text-badge (13 px, 30 px on stage); icons are sized
 * in em so they grow with the text on stage (W02 note). Yellow/red only for alert levels.
 */
const BASE = "inline-flex items-center gap-1.5 rounded-sm px-2.5 py-1 text-badge uppercase whitespace-nowrap stage:gap-2.5 stage:px-4 stage:py-1.5";

/** Red stop sign shape (MERAH) and warning triangle (KUNING): readable without colour. */
function Octagon() {
  return (
    <svg aria-hidden viewBox="0 0 24 24" className="size-[1.1em] shrink-0 fill-current">
      <path d="M7.5 1.5h9l6 6v9l-6 6h-9l-6-6v-9z" />
    </svg>
  );
}

function Triangle() {
  return (
    <svg aria-hidden viewBox="0 0 24 24" className="size-[1.1em] shrink-0 fill-current">
      <path d="M12 2.5 23 21.5H1z" />
    </svg>
  );
}

export function LevelBadge({ level }: { level: AlertLevel }) {
  if (level === "red") {
    return (
      <span data-level="red" className={cn(BASE, "bg-alert-red text-alert-red-foreground")}>
        <Octagon />
        Merah
      </span>
    );
  }
  if (level === "yellow") {
    return (
      <span data-level="yellow" className={cn(BASE, "bg-alert-yellow text-alert-yellow-foreground")}>
        <Triangle />
        Kuning
      </span>
    );
  }
  return (
    <span data-level="info" className={cn(BASE, "border border-muted-foreground bg-card text-sim-foreground")}>
      Pemberitahuan
    </span>
  );
}

/** Neutral BARU badge for ±10 s on an alert that arrived through polling (no blinking, RR11). */
export function NewBadge() {
  return (
    <span data-testid="new-badge" className={cn(BASE, "border-2 border-muted-foreground bg-card text-sim-foreground")}>
      Baru
    </span>
  );
}

/** above_threshold is a neutral marker, not an alert (docs/04 principle 6). */
export function AboveThresholdBadge() {
  return (
    <span className={cn(BASE, "border-2 border-muted-foreground bg-card py-0.5 text-sim-foreground")}>
      <ChevronUp aria-hidden className="size-[1.1em]" strokeWidth={3} />
      di atas batas
    </span>
  );
}

const ZONE_WORD: Record<Schemas["PeatZone"], string> = {
  safe: "aman",
  near_limit: "mendekati batas",
  over_limit: "melewati batas",
};

/** Peat zone chip: neutral peat-near with an earth line (design-full "Skala gambut"). */
export function PeatZoneChip({ zone }: { zone: Schemas["PeatZone"] }) {
  if (zone === "safe") return <span className="text-label text-muted-foreground">{ZONE_WORD.safe}</span>;
  return (
    <span data-testid="peat-zone" className={cn(BASE, "border-[1.5px] border-earth bg-peat-near text-peat-near-foreground")}>
      {ZONE_WORD[zone]}
    </span>
  );
}
