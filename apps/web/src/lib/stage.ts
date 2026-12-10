"use client";

import { useSyncExternalStore } from "react";
import { STAGE_KEY } from "./stage-boot";

/**
 * Mode panggung (K43, D04 5c, NOTES D06): a `data-stage` attribute on <html>, kept per device
 * in localStorage. CSS in globals.css remaps the type scale to the stage-* tokens and hides
 * the navigation; data, order, wording and colours do not change.
 * The inline script in app/layout.tsx (stage-boot.ts) applies the stored value before first paint.
 */

const listeners = new Set<() => void>();

export function isStage(): boolean {
  return typeof document !== "undefined" && document.documentElement.hasAttribute("data-stage");
}

export function setStage(on: boolean) {
  const root = document.documentElement;
  if (on) root.setAttribute("data-stage", "");
  else root.removeAttribute("data-stage");
  try {
    if (on) localStorage.setItem(STAGE_KEY, "1");
    else localStorage.removeItem(STAGE_KEY);
  } catch {
    // private mode: the switch still works for this page view
  }
  listeners.forEach((l) => l());
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function useStage(): boolean {
  return useSyncExternalStore(subscribe, isStage, () => false);
}
