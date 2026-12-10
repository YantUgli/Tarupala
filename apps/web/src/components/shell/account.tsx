"use client";

import { CircleUserRound, LogOut } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ROLE_LABEL, type Me } from "@/lib/nav";
import { useSignOut } from "./use-sign-out";

/** Name + role of the signed-in user (L-U2). */
export function AccountSummary({ me }: { me: Me }) {
  return (
    <div data-testid="account-summary">
      <p className="text-body-lg">{me.user.name}</p>
      <p className="text-label text-muted-foreground">{ROLE_LABEL[me.user.role]}</p>
    </div>
  );
}

export function SignOutButton({ className }: { className?: string }) {
  const { signOut, pending } = useSignOut();
  return (
    <Button variant="ghost" className={className} onClick={signOut} disabled={pending}>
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
