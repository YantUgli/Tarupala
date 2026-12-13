"use client";

import { CircleUserRound, LogOut } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useCensusQueue } from "@/lib/census-sync";
import { useOptionalSession } from "@/lib/session/context";
import { ROLE_LABEL, type Me } from "@/lib/nav";
import { cn } from "@/lib/utils";
import { useSignOut } from "./use-sign-out";

/** Two-letter initials for compact avatar chips. */
export function initials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (!parts.length) return "TP";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[1][0]).toUpperCase();
}

/** Name + role of the signed-in user (L-U2). */
export function AccountSummary({ me, tone = "light" }: { me: Me; tone?: "light" | "dark" }) {
  const dark = tone === "dark";
  return (
    <div data-testid="account-summary" className="min-w-0">
      <p className={cn("truncate text-body-lg leading-snug", dark && "text-primary-foreground")}>{me.user.name}</p>
      <p className={cn("truncate text-label", dark ? "text-primary-muted-foreground" : "text-muted-foreground")}>
        {ROLE_LABEL[me.user.role]}
      </p>
    </div>
  );
}

/** Sentence shown before signing out while isian sensus wait on this phone (W08). */
export const queuedSignOutWarning = (n: number) =>
  `Ada ${n} isian yang belum terkirim. Bila keluar, isian tetap tersimpan di HP ini.`;

export function SignOutButton({ className }: { className?: string }) {
  const { signOut, pending } = useSignOut();
  const { items } = useCensusQueue(useOptionalSession()?.cooperative.id);
  // The queue belongs to the phone, not the session: signing out never clears it, but say so first.
  const confirmAndSignOut = () => {
    if (items.length && !window.confirm(queuedSignOutWarning(items.length))) return;
    void signOut();
  };
  return (
    <Button variant="ghost" className={className} onClick={confirmAndSignOut} disabled={pending}>
      <LogOut aria-hidden />
      Keluar
    </Button>
  );
}

/** Labelled account button in the phone header (L-U2: "ikon akun berlabel di kepala"). */
export function AccountButton({ open, onToggle }: { open: boolean; onToggle: () => void }) {
  return (
    <button
      type="button"
      aria-expanded={open}
      aria-controls="account-panel"
      onClick={onToggle}
      className="flex h-12 min-w-12 flex-col items-center justify-center rounded-md px-1 text-primary-foreground hover:bg-primary-raised focus-visible:outline-2 focus-visible:outline-primary-foreground stage:hidden"
    >
      <CircleUserRound aria-hidden className="size-5" />
      <span className="text-label">Akun</span>
    </button>
  );
}

/** Panel under the phone header with name, role and Keluar. */
export function AccountPanel({ me }: { me: Me }) {
  return (
    <section id="account-panel" aria-label="Akun" className="border-b border-border bg-card">
      <div className="flex items-center justify-between gap-4 px-4 py-3">
        <AccountSummary me={me} />
        <SignOutButton />
      </div>
    </section>
  );
}
