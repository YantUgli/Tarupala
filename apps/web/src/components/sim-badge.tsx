import { cn } from "@/lib/utils";

/** The single way to mark simulated data (design-full: "Simulasi" — badge-sim). */
export function SimBadge({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-sm bg-sim px-2.5 py-1 text-badge text-sim-foreground uppercase stage:px-4 stage:py-1.5",
        className,
      )}
    >
      simulasi
    </span>
  );
}
