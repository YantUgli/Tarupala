"use client";

import { cn } from "@/lib/utils";
import { setStage, useStage } from "@/lib/stage";

/** "Mode panggung" switch under the side navigation (D06 layar 1, D04 5c). */
export function StageToggle({ tone = "light" }: { tone?: "light" | "dark" }) {
  const on = useStage();
  const dark = tone === "dark";
  return (
    <label
      className={cn(
        "flex min-h-12 cursor-pointer items-center justify-between gap-2 rounded-md px-2.5 transition-colors duration-150",
        dark ? "text-primary-muted-foreground hover:bg-primary-raised hover:text-primary-foreground" : "hover:bg-muted",
      )}
    >
      <span className="text-body whitespace-nowrap">Mode panggung</span>
      <input
        type="checkbox"
        role="switch"
        checked={on}
        onChange={(e) => setStage(e.target.checked)}
        className="peer sr-only"
      />
      <span
        aria-hidden
        className={cn(
          "relative h-7 w-11 shrink-0 rounded-full border-2 transition-colors peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2 after:absolute after:top-1/2 after:left-0.5 after:size-5 after:-translate-y-1/2 after:rounded-full after:transition-transform peer-checked:after:translate-x-4",
          dark
            ? "border-primary-muted-foreground/60 bg-primary-raised peer-checked:border-accent-sprout peer-checked:bg-accent-sprout peer-focus-visible:outline-accent-sprout after:bg-primary-foreground peer-checked:after:bg-primary"
            : "border-input bg-card peer-checked:border-primary peer-checked:bg-primary peer-focus-visible:outline-ring after:bg-input peer-checked:after:bg-primary-foreground",
        )}
      />
    </label>
  );
}

/** On stage the navigation is hidden: Esc or this skip-link style button turns it off. */
export function StageExit() {
  const on = useStage();
  if (!on) return null;
  return (
    <button
      type="button"
      onClick={() => setStage(false)}
      className="sr-only rounded-md bg-card px-4 py-2 text-body text-primary focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:outline-2 focus:outline-ring"
    >
      Matikan Mode panggung (Esc)
    </button>
  );
}
