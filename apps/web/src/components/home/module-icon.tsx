import { Bug, CloudRain, Droplet } from "lucide-react";
import { cn } from "@/lib/utils";

export type Module = "catch" | "rain" | "peat";

const ICON = { catch: Bug, rain: CloudRain, peat: Droplet } as const;
// Module colours are graphics on a muted tile inside a white card (D05/D06), never status.
const TINT = { catch: "text-chart-mid", rain: "text-module-rain", peat: "text-earth" } as const;

/** Module icon on a small `muted` tile (D06: the three modules look equal, green is not a status). */
export function ModuleIcon({ module, className }: { module: Module; className?: string }) {
  const Icon = ICON[module];
  return (
    <span aria-hidden className={cn("inline-flex size-12 shrink-0 items-center justify-center rounded-md bg-muted", className)}>
      <Icon className={cn("size-6", TINT[module])} />
    </span>
  );
}
