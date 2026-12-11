import Link from "next/link";
import { initials } from "@/components/shell/account";
import type { Overview, Schemas } from "@/lib/api/client";
import { fmtClock } from "@/lib/format";
import { cn } from "@/lib/utils";

type Notification = Overview["latest_notifications"][number];

/** Delivery status in words, never a colour (D04 L-B1: `failed` is written out). */
const STATUS_WORD: Record<Schemas["NotificationStatus"], string> = {
  queued: "Menunggu dikirim",
  sent: "Terkirim",
  delivered: "Sampai",
  read: "Dibaca",
  failed: "Gagal dikirim",
};

function statusTime(n: Notification): string {
  return (n.status === "sent" && n.sent_at) || n.status_updated_at || n.created_at;
}

/**
 * Latest WhatsApp / preview message (K28): full text from `whatsapp/templates.py`, recipient +
 * role, delivery status in words, and quiet preview footnote when `channel === "preview"`.
 * Never rendered for field officers (K46: their overview has no messages).
 *
 * - `anchored` (Option B — Beranda desktop & Mode panggung): deep forest-green header band
 *   anchoring the right column with sprout indicator dot (K44: accent-sprout on primary),
 *   crisp white paper body, and warm-cream footer strip.
 * - `embedded` (Rincian peringatan): clean card with muted recipient header bar and quiet footer.
 */
export function LatestMessage({
  message,
  timeZone,
  variant = "embedded",
  heading = "Pesan terakhir",
  archiveHref,
  className,
}: {
  message: Notification;
  timeZone: string;
  variant?: "anchored" | "embedded";
  heading?: string;
  archiveHref?: string;
  className?: string;
}) {
  const statusText = `${STATUS_WORD[message.status]} ${fmtClock(statusTime(message), timeZone)}`;
  const isPreview = message.channel === "preview";

  if (variant === "anchored") {
    return (
      <article
        data-testid="latest-message"
        className={cn("flex flex-col overflow-hidden rounded-lg border border-border bg-card", className)}
      >
        <header className="flex items-center justify-between gap-3 bg-primary px-5 py-3.5 text-primary-foreground stage:px-5 stage:py-3.5">
          <div className="flex min-w-0 items-center gap-2.5">
            <span aria-hidden className="size-2.5 shrink-0 rounded-full bg-accent-sprout stage:size-3" />
            <h2 className="truncate text-body-lg font-bold tracking-tight text-primary-foreground stage:text-stage-heading">
              {heading}
            </h2>
          </div>
          <span
            data-testid="message-status"
            className="shrink-0 text-label whitespace-nowrap text-primary-muted-foreground tabular stage:text-stage-label"
          >
            {statusText}
          </span>
        </header>

        <div className="flex flex-1 flex-col px-5 py-4 stage:px-5 stage:py-4">
          <div className="flex items-center gap-3 border-b border-border pb-3.5 stage:pb-3">
            <span
              aria-hidden
              className="grid size-10 shrink-0 place-items-center rounded-full bg-primary-subtle text-label font-bold text-primary stage:hidden"
            >
              {initials(message.recipient.name)}
            </span>
            <p className="min-w-0 text-body leading-snug text-foreground stage:text-stage-body">
              <span className="font-bold">Ke {message.recipient.name}</span>{" "}
              <span className="text-label font-medium text-muted-foreground stage:text-stage-label">
                ({message.recipient.role_label})
              </span>
            </p>
          </div>

          {message.status === "failed" && message.error && (
            <p className="mt-3 rounded-md bg-muted px-3.5 py-2.5 text-label font-semibold text-foreground">
              Alasan: {message.error}
            </p>
          )}

          <p className="mt-3.5 text-body leading-relaxed whitespace-pre-line text-foreground stage:mt-3 stage:leading-[1.4]">
            {message.rendered_text}
          </p>
        </div>

        {(isPreview || archiveHref) && (
          <footer className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1.5 border-t border-border bg-muted px-5 py-3 stage:px-5 stage:py-3">
            {isPreview && (
              <span className="text-label text-muted-foreground stage:text-stage-label">
                pratinjau, tidak lewat WhatsApp
              </span>
            )}
            {archiveHref && (
              <Link
                href={archiveHref}
                className="ml-auto text-label font-semibold text-primary underline underline-offset-4 hover:text-primary-raised focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring stage:hidden"
              >
                Buka daftar pesan
              </Link>
            )}
          </footer>
        )}
      </article>
    );
  }

  return (
    <article
      data-testid="latest-message"
      className={cn("overflow-hidden rounded-lg border border-border bg-card", className)}
    >
      <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1.5 border-b border-border bg-muted px-4 py-3">
        <div className="flex min-w-0 items-center gap-2.5">
          <span
            aria-hidden
            className="grid size-8 shrink-0 place-items-center rounded-full bg-primary-subtle text-label font-bold text-primary stage:hidden"
          >
            {initials(message.recipient.name)}
          </span>
          <p className="min-w-0 text-label text-foreground">
            <span className="font-bold">Ke {message.recipient.name}</span>{" "}
            <span className="font-medium text-muted-foreground">({message.recipient.role_label})</span>
          </p>
        </div>
        <span data-testid="message-status" className="text-label whitespace-nowrap text-muted-foreground tabular">
          {statusText}
        </span>
      </div>

      <div className="space-y-2.5 px-4 py-3.5">
        {message.status === "failed" && message.error && (
          <p className="rounded-md bg-muted px-3 py-2 text-label font-semibold text-foreground">
            Alasan: {message.error}
          </p>
        )}
        <p className="text-body leading-relaxed whitespace-pre-line text-foreground">{message.rendered_text}</p>
      </div>

      {isPreview && (
        <footer className="border-t border-border bg-muted px-4 py-2 text-label text-muted-foreground">
          pratinjau, tidak lewat WhatsApp
        </footer>
      )}
    </article>
  );
}

export function NoMessage({ anchored = false, heading = "Pesan terakhir" }: { anchored?: boolean; heading?: string }) {
  if (anchored) {
    return (
      <section className="overflow-hidden rounded-lg border border-border bg-card">
        <header className="flex items-center gap-2.5 bg-primary px-5 py-3.5 text-primary-foreground">
          <span aria-hidden className="size-2.5 shrink-0 rounded-full bg-accent-sprout stage:size-3" />
          <h2 className="text-body-lg font-bold tracking-tight text-primary-foreground stage:text-stage-heading">
            {heading}
          </h2>
        </header>
        <p className="px-5 py-5 text-body text-muted-foreground">Belum ada pesan.</p>
      </section>
    );
  }
  return <p className="text-body text-muted-foreground">Belum ada pesan.</p>;
}
