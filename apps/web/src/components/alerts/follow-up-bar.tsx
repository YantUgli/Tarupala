"use client";

import Link from "next/link";
import { useState } from "react";
import { ErrorLine } from "@/components/states/error-line";
import { Button, buttonVariants } from "@/components/ui/button";
import { canAcknowledge, canClose, closeHref, recordHref, type AlertDetail } from "@/lib/alerts";
import type { Schemas } from "@/lib/api/client";
import { useAcknowledgeAlert } from "@/lib/api/queries";
import { useSession } from "@/lib/session/context";
import { followUpError } from "./close-form";

/**
 * The buttons under an alert (L-A2/L-A3/L-A4, W09), by role from getMe, never by guess (K33):
 * manager, ICS, admin → "Sedang ditangani" (secondary) and "Tutup peringatan"; an info notice
 * only for the admin; field officer → "Catat hasil cek" (also on a closed alert). On phones the
 * row sticks above the bottom tabs; a 403 from the server still reads as a plain sentence.
 */
export function FollowUpBar({ alert, role, qs }: { alert: AlertDetail; role: Schemas["Role"]; qs: string }) {
  const { cooperative } = useSession();
  const acknowledge = useAcknowledgeAlert(cooperative.id, alert.id);
  const [error, setError] = useState<string | null>(null);

  if (role === "field_officer") {
    return (
      <div data-testid="follow-up" className="space-y-3 border-t border-border pt-3">
        {alert.status !== "resolved" && <p className="text-body text-muted-foreground">Pengurus yang menutup peringatan ini.</p>}
        <Link href={recordHref(alert.id)} className={buttonVariants({ className: "h-14 w-full lg:w-auto" })}>
          Catat hasil cek
        </Link>
      </div>
    );
  }

  const close = canClose(alert, role);
  const ack = canAcknowledge(alert, role);
  if (!close && !ack) {
    if (alert.level === "info" && alert.status !== "resolved") {
      return (
        <p data-testid="follow-up" className="border-t border-border pt-3 text-body text-muted-foreground">
          Pemberitahuan ini ditutup otomatis oleh sistem.
        </p>
      );
    }
    return null;
  }

  return (
    <div data-testid="follow-up" className="border-t border-border pt-3">
      <ErrorLine message={error} testId="follow-up-error" />
      <div className="mt-2 flex gap-3 [&>*]:flex-1 max-lg:sticky max-lg:bottom-[calc(4rem+1px+env(safe-area-inset-bottom))] max-lg:-mx-4 max-lg:border-t max-lg:border-border max-lg:bg-background max-lg:px-4 max-lg:py-3 lg:[&>*]:flex-none">
        {ack && (
          <Button
            variant="secondary"
            disabled={acknowledge.isPending}
            onClick={() => {
              setError(null);
              acknowledge.mutate(undefined, { onError: (e) => setError(followUpError(e, "tandai")) });
            }}
          >
            {acknowledge.isPending ? "Menandai…" : "Sedang ditangani"}
          </Button>
        )}
        {close && (
          <Link href={`${closeHref(alert.id)}${qs}`} className={buttonVariants({})}>
            Tutup peringatan
          </Link>
        )}
      </div>
    </div>
  );
}
