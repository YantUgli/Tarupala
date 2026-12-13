"use client";

import { ChevronRight, ClipboardList, History, NotebookPen } from "lucide-react";
import Link from "next/link";
import { QueueCard } from "@/components/census/queue-card";
import { buttonVariants } from "@/components/ui/button";
import { AlertList } from "@/components/home/alert-card";
import { openCount } from "@/components/home/home-mobile";
import { PageSkeleton } from "@/components/states/skeleton";
import { checkHeading, recordHref } from "@/lib/alerts";
import { useOverview } from "@/lib/api/queries";
import { DESTINATIONS } from "@/lib/nav";
import { useSession } from "@/lib/session/context";
import { useNewAlertIds } from "@/lib/use-new-alerts";

/**
 * L-B2 Beranda petugas: a big "Isi sensus" card and the open alerts (short title + action).
 * No "Terakhir diisi" in P0 (no data source) and no message section, ever (K46).
 * Same layout on desktop, one column of at most 720 px.
 */
export default function FieldHomePage() {
  const { cooperative } = useSession();
  const overview = useOverview(cooperative.id);
  const newIds = useNewAlertIds(overview.data?.open_alerts.items.map((a) => a.id));
  const o = overview.data;

  return (
    <div className="mx-auto max-w-[720px] lg:mx-0">
      <Link
        href={DESTINATIONS.census.href}
        data-testid="census-card"
        className="group flex min-h-[88px] items-center gap-4 rounded-lg bg-primary px-5 py-4 text-primary-foreground transition-colors duration-150 hover:bg-primary-raised focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
      >
        <span aria-hidden className="inline-flex size-14 shrink-0 items-center justify-center rounded-md bg-primary-raised text-accent-sprout">
          <ClipboardList className="size-7" />
        </span>
        <span className="flex-1 text-title-mobile">Isi sensus</span>
        <ChevronRight aria-hidden className="size-7 shrink-0 transition-transform duration-150 group-hover:translate-x-0.5" />
      </Link>

      <Link href={recordHref()} data-testid="record-link" className={buttonVariants({ variant: "secondary", className: "mt-3 h-14 w-full justify-start gap-3" })}>
        <NotebookPen aria-hidden className="size-6" />
        Catat hasil cek
      </Link>

      <Link href={DESTINATIONS.censusHistory.href} data-testid="history-link" className={buttonVariants({ variant: "secondary", className: "mt-3 h-14 w-full justify-start gap-3" })}>
        <History aria-hidden className="size-6" />
        Riwayat sensus
      </Link>

      <QueueCard />

      {!o ? (
        overview.isPending ? (
          <PageSkeleton label="Memuat peringatan…" />
        ) : (
          <p className="mt-6 text-body">Data belum bisa diambil. Coba lagi sebentar.</p>
        )
      ) : (
        <>
          <h1 className="mt-8 mb-4 text-title-mobile">{checkHeading(openCount(o))}</h1>
          <AlertList items={o.open_alerts.items} points={o.points} newIds={newIds} />
        </>
      )}
    </div>
  );
}
