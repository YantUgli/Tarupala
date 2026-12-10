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
 * The latest message, full text (K28): "pratinjau, tidak lewat WhatsApp" when the channel is
 * preview, recipient and status with time. Text comes from the API as is (whatsapp/templates.py).
 * Never rendered for field officers (K46: their overview has no messages).
 */
export function LatestMessage({ message, timeZone, className }: { message: Notification; timeZone: string; className?: string }) {
  return (
    <article data-testid="latest-message" className={cn("space-y-2 stage:space-y-3", className)}>
      {message.channel === "preview" && (
        <p className="inline-flex rounded-sm border-2 border-foreground px-2.5 py-0.5 text-label font-bold text-foreground">
          pratinjau, tidak lewat WhatsApp
        </p>
      )}
      <p className="flex flex-wrap justify-between gap-x-3 text-label text-muted-foreground">
        <span className="text-foreground stage:text-muted-foreground">
          Ke {message.recipient.name} ({message.recipient.role_label})
        </span>
        <span data-testid="message-status">
          {STATUS_WORD[message.status]} {fmtClock(statusTime(message), timeZone)}
        </span>
      </p>
      {message.status === "failed" && message.error && <p className="text-label text-foreground">Alasan: {message.error}</p>}
      <p className="rounded-md bg-muted px-3.5 py-2.5 text-body whitespace-pre-line text-foreground stage:px-5 stage:py-4 stage:leading-[1.4]">
        {message.rendered_text}
      </p>
    </article>
  );
}

export function NoMessage() {
  return <p className="text-body text-muted-foreground">Belum ada pesan.</p>;
}
