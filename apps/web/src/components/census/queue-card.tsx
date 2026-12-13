"use client";

import { useQueryClient } from "@tanstack/react-query";
import { CircleCheck, HardDriveDownload } from "lucide-react";
import { useEffect } from "react";
import { Button } from "@/components/ui/button";
import {
  dismissDroppedNotice,
  dismissSentNotice,
  flushQueue,
  useCensusQueue,
  useCensusSync,
} from "@/lib/census-sync";
import { fmtClock, fmtDate } from "@/lib/format";
import { useSession } from "@/lib/session/context";

/** How long the "Terkirim 09.14" line stays (it is a notice, not a message to dismiss). */
export const SENT_NOTICE_MS = 8000;

/**
 * L-C5 on the field officer's Beranda (W08): the isian waiting on this phone, and a short
 * "Terkirim 09.14" once they have all gone through. Neutral card, never Kuning or Merah; an
 * isian in the queue is not a census the server has, so it never counts as one (Merah sensus
 * only appears after the server accepted it).
 */
export function QueueCard() {
  const { cooperative } = useSession();
  const queryClient = useQueryClient();
  const { items } = useCensusQueue(cooperative.id);
  const sync = useCensusSync();
  const tz = cooperative.timezone;
  const sentAt = sync.notice?.receivedAt;

  useEffect(() => {
    if (!sentAt) return;
    const timer = setTimeout(dismissSentNotice, SENT_NOTICE_MS);
    return () => clearTimeout(timer);
  }, [sentAt]);

  return (
    <>
      {items.length > 0 && (
        <section data-testid="queue-card" aria-label="Isian belum terkirim" className="mt-4 rounded-lg border border-border bg-muted px-5 py-4">
          <div className="flex items-start gap-3">
            <HardDriveDownload aria-hidden className="mt-0.5 size-6 shrink-0 text-primary" />
            <div className="min-w-0 flex-1">
              <h2 className="text-heading">{items.length} isian belum terkirim</h2>
              <p className="mt-1 text-body text-muted-foreground">Tersimpan di HP ini. Terkirim sendiri begitu ada sambungan.</p>
            </div>
          </div>
          <ul data-testid="queue-list" className="mt-3 divide-y divide-border rounded-md border border-border bg-card">
            {items.map((q) => (
              <li key={q.id} className="px-3 py-2.5 text-body">
                <span className="font-bold">Blok {q.block_code || "—"}</span>
                <span className="block text-label text-muted-foreground">
                  Isian {fmtDate(q.payload.surveyed_at)} · disimpan {fmtClock(q.saved_at, tz)}
                </span>
              </li>
            ))}
          </ul>
          {sync.lastFailed && !sync.flushing && (
            <p className="mt-3 text-body text-muted-foreground">Belum tersambung ke server. Isian tetap tersimpan.</p>
          )}
          <Button className="mt-4 w-full lg:w-auto" disabled={sync.flushing} onClick={() => void flushQueue(cooperative.id, queryClient)}>
            {sync.flushing ? "Mengirim…" : "Coba kirim sekarang"}
          </Button>
        </section>
      )}

      {items.length === 0 && sentAt && (
        <p role="status" data-testid="queue-sent-notice" className="mt-4 flex items-center gap-2 rounded-lg border border-border bg-primary-subtle px-4 py-3 text-body-lg">
          <CircleCheck aria-hidden className="size-5 shrink-0 text-primary" />
          Terkirim {fmtClock(sentAt, tz)}
        </p>
      )}

      {sync.droppedNotice > 0 && (
        <div role="status" data-testid="queue-dropped-notice" className="mt-4 rounded-lg border border-border bg-muted px-4 py-3 text-body">
          <p>
            {sync.droppedNotice} isian tidak dikirim: server tidak menerimanya (nomor isian sudah dipakai dengan angka lain, atau isian tidak sah).
            Isi lagi bila perlu.
          </p>
          <Button variant="secondary" className="mt-3" onClick={dismissDroppedNotice}>
            Mengerti
          </Button>
        </div>
      )}
    </>
  );
}
