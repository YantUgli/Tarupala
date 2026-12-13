/**
 * Message list wording (D04 L-N1): delivery status in words, never a colour, and the
 * plain sentences around a message. Pure functions shared by the phone list and the desktop table.
 */
import type { Schemas } from "./api/client";
import { fmtClock } from "./format";

export type Notification = Schemas["Notification"];
export type NotificationStatus = Schemas["NotificationStatus"];

export const STATUS_FILTERS: { value: NotificationStatus | null; label: string }[] = [
  { value: null, label: "Semua" },
  { value: "queued", label: "Menunggu dikirim" },
  { value: "sent", label: "Terkirim" },
  { value: "delivered", label: "Sampai" },
  { value: "read", label: "Dibaca" },
  { value: "failed", label: "Gagal dikirim" },
];

function statusTime(n: Notification): string {
  return (n.status === "sent" && n.sent_at) || n.status_updated_at || n.created_at;
}

/** "Terkirim 09.12", "Menunggu dikirim", "Gagal dikirim, dicoba 3×". */
export function statusLine(n: Notification, timeZone: string): string {
  const at = fmtClock(statusTime(n), timeZone);
  switch (n.status) {
    case "queued":
      return "Menunggu dikirim";
    case "sent":
      return `Terkirim ${at}`;
    case "delivered":
      return `Sampai ${at}`;
    case "read":
      return `Dibaca ${at}`;
    case "failed":
      return `Gagal dikirim, dicoba ${n.attempt_count}×`;
  }
}

export const PREVIEW_NOTE = "pratinjau, tidak lewat WhatsApp";

/** "Pengurus Contoh · Pengurus". */
export function recipientLine(n: Notification): string {
  return `${n.recipient.name} · ${n.recipient.role_label}`;
}

/** The time the list sorts by, as clock text for the table ("09.12"). */
export function createdClock(n: Notification, timeZone: string): string {
  return fmtClock(n.created_at, timeZone);
}
