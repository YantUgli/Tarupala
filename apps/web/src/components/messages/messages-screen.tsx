"use client";

import { MailX } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { EmptyState } from "@/components/states/empty-state";
import { PageSkeleton } from "@/components/states/skeleton";
import { Button } from "@/components/ui/button";
import { useNotificationList, useOverview } from "@/lib/api/queries";
import {
  PREVIEW_NOTE,
  STATUS_FILTERS,
  createdClock,
  recipientLine,
  statusLine,
  type Notification,
  type NotificationStatus,
} from "@/lib/notifications";
import { useSession } from "@/lib/session/context";
import { DESKTOP_QUERY, useMediaQuery } from "@/lib/use-media-query";
import { cn } from "@/lib/utils";

/** Status in words; `failed` gets an icon and the same neutral style, never red (principle 6). */
function StatusWord({ n, tz }: { n: Notification; tz: string }) {
  return (
    <span data-testid="notification-status" className="inline-flex items-center gap-1.5 text-label whitespace-nowrap text-muted-foreground tabular">
      {n.status === "failed" && <MailX aria-hidden className="size-4 shrink-0" />}
      {statusLine(n, tz)}
    </span>
  );
}

/** Reason, attempts and the link to the alert (D04 L-N1 b), in plain sentences. */
function Trouble({ n }: { n: Notification }) {
  if (n.status !== "failed" && !n.error) return null;
  return (
    <p data-testid="notification-error" className="rounded-md bg-muted px-3 py-2 text-label font-semibold text-foreground">
      {n.error ? `Alasan: ${n.error}. ` : ""}
      {n.status === "failed" ? `Sudah dicoba ${n.attempt_count}×.` : ""}
    </p>
  );
}

function AlertLink({ n }: { n: Notification }) {
  if (!n.alert_id) return null;
  return (
    <Link
      href={`/dasbor/peringatan/${n.alert_id}`}
      className="text-label font-semibold text-primary underline underline-offset-4 hover:text-primary-raised focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
    >
      Lihat peringatannya
    </Link>
  );
}

/** One message in full: who, status, text exactly as sent, preview note, reason, alert link. */
function MessageBody({ n, tz }: { n: Notification; tz: string }) {
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1">
        <p className="text-body font-bold">{recipientLine(n)}</p>
        <StatusWord n={n} tz={tz} />
      </div>
      <Trouble n={n} />
      <p data-testid="notification-text" className="rounded-lg rounded-tl-sm border border-border bg-muted px-4 py-3 text-body leading-relaxed whitespace-pre-line text-foreground">
        {n.rendered_text}
      </p>
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1">
        {n.channel === "preview" ? <span className="text-label text-muted-foreground">{PREVIEW_NOTE}</span> : <span />}
        <AlertLink n={n} />
      </div>
    </div>
  );
}

function StatusFilter({ value, onChange }: { value: NotificationStatus | null; onChange: (v: NotificationStatus | null) => void }) {
  return (
    <div role="group" aria-label="Saring menurut status" className="flex flex-wrap gap-2">
      {STATUS_FILTERS.map((f) => (
        <button
          key={f.value ?? "all"}
          type="button"
          aria-pressed={value === f.value}
          onClick={() => onChange(f.value)}
          className={cn(
            "min-h-10 rounded-md border px-3 text-label whitespace-nowrap focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring",
            value === f.value ? "border-primary bg-primary text-primary-foreground" : "border-border bg-card text-foreground hover:bg-muted",
          )}
        >
          {f.label}
        </button>
      ))}
    </div>
  );
}

/**
 * L-N1 Pesan WhatsApp (pengurus, ICS, admin): a plain bubble list on phones (not a copy of the
 * WhatsApp interface), table + full text side by side from 1024 px (RR6, RR7). The text is shown
 * as the API rendered it (whatsapp/templates.py); the web never rewrites it.
 */
export function MessagesScreen() {
  const { cooperative } = useSession();
  const overview = useOverview(cooperative.id);
  const desktop = useMediaQuery(DESKTOP_QUERY);
  const [status, setStatus] = useState<NotificationStatus | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const list = useNotificationList(cooperative.id, status, true);
  const tz = overview.data?.cooperative.timezone ?? cooperative.timezone;

  if (list.isPending) return <PageSkeleton label="Memuat pesan…" />;
  if (!list.data) return <p className="text-body">Daftar pesan belum bisa diambil. Coba lagi sebentar.</p>;
  const items = list.data.pages.flatMap((p) => p.items);

  const more = list.hasNextPage && (
    <Button variant="secondary" onClick={() => void list.fetchNextPage()} disabled={list.isFetchingNextPage}>
      {list.isFetchingNextPage ? "Memuat…" : "Muat lebih banyak"}
    </Button>
  );

  if (!desktop) {
    if (!items.length) return <EmptyState>Belum ada pesan.</EmptyState>;
    return (
      <div className="space-y-3">
        <ul className="space-y-3">
          {items.map((n) => (
            <li key={n.id} data-testid="notification" className="rounded-lg border border-border bg-card p-4">
              <MessageBody n={n} tz={tz} />
            </li>
          ))}
        </ul>
        {more}
      </div>
    );
  }

  const selected = items.find((n) => n.id === selectedId) ?? items[0] ?? null;
  return (
    <div className="mx-auto max-w-[1360px] space-y-4">
      <StatusFilter
        value={status}
        onChange={(v) => {
          setStatus(v);
          setSelectedId(null);
        }}
      />
      {!items.length ? (
        <EmptyState>{status ? "Tidak ada pesan dengan status ini." : "Belum ada pesan."}</EmptyState>
      ) : (
        <div className="grid grid-cols-[minmax(0,2fr)_minmax(0,3fr)] items-start gap-5">
          <div className="space-y-3">
            <div className="overflow-hidden rounded-lg border border-border bg-card">
              <table className="w-full text-left text-body">
                <thead className="border-b border-border bg-muted text-label text-muted-foreground">
                  <tr>
                    <th scope="col" className="px-4 py-3 font-semibold whitespace-nowrap">Jam</th>
                    <th scope="col" className="px-4 py-3 font-semibold">Penerima</th>
                    <th scope="col" className="px-4 py-3 font-semibold">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {items.map((n) => (
                    <tr
                      key={n.id}
                      data-testid="notification-row"
                      aria-selected={n.id === selected?.id}
                      className={cn("transition-colors duration-150", n.id === selected?.id ? "bg-primary-subtle" : "hover:bg-muted")}
                    >
                      <td className="px-4 py-3 whitespace-nowrap tabular">{createdClock(n, tz)}</td>
                      <td className="px-4 py-3">
                        <button
                          type="button"
                          onClick={() => setSelectedId(n.id)}
                          aria-label={`Buka pesan untuk ${n.recipient.name}`}
                          className="text-left font-semibold underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
                        >
                          {n.recipient.name}
                        </button>
                        <span className="block text-label font-normal text-muted-foreground">{n.recipient.role_label}</span>
                      </td>
                      <td className="px-4 py-3">
                        <StatusWord n={n} tz={tz} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {more}
          </div>
          {selected && (
            <section data-testid="notification-detail" aria-label="Isi pesan" className="rounded-lg border border-border bg-card p-5">
              <MessageBody n={selected} tz={tz} />
            </section>
          )}
        </div>
      )}
    </div>
  );
}

