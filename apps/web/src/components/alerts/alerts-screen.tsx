"use client";

import { ChevronLeft } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { LevelBadge } from "@/components/home/badges";
import { EmptyState } from "@/components/states/empty-state";
import { PageSkeleton } from "@/components/states/skeleton";
import { Button } from "@/components/ui/button";
import { alertHref, alertIdFromPath, alertText, canClose, isClosePath, sortAlerts } from "@/lib/alerts";
import { ApiError } from "@/lib/api/client";
import { useAlert, useAlertList, useOverview, type AlertTab } from "@/lib/api/queries";
import { DEFAULT_TZ } from "@/lib/format";
import { useSession } from "@/lib/session/context";
import { DESKTOP_QUERY, useMediaQuery } from "@/lib/use-media-query";
import { AlertListPanel, LEVEL_OPTIONS, type LevelFilter } from "./alert-list";
import { AlertDetailView } from "./alert-detail";
import { CloseAlertForm } from "./close-form";

const LIST_PATH = "/dasbor/peringatan";

/*
 * Tab and level filter live in the URL (?tab=selesai&tingkat=merah), so opening a row on the
 * desktop (a new route, /dasbor/peringatan/<id>) and the phone's back link keep them.
 */
const TAB_PARAM: Record<AlertTab, string | null> = { open: null, resolved: "selesai" };
const LEVEL_PARAM: Record<LevelFilter, string | null> = { all: null, red: "merah", yellow: "kuning", info: "pemberitahuan" };

function readTab(q: URLSearchParams): AlertTab {
  return q.get("tab") === TAB_PARAM.resolved ? "resolved" : "open";
}
function readLevel(q: URLSearchParams): LevelFilter {
  const v = q.get("tingkat");
  return LEVEL_OPTIONS.find((o) => LEVEL_PARAM[o.value] === v)?.value ?? "all";
}
function query(tab: AlertTab, level: LevelFilter): string {
  const q = new URLSearchParams();
  if (TAB_PARAM[tab]) q.set("tab", TAB_PARAM[tab]);
  if (LEVEL_PARAM[level]) q.set("tingkat", LEVEL_PARAM[level]);
  const s = q.toString();
  return s ? `?${s}` : "";
}

/** getAlert for one id, with the neutral states (404 = detail not available yet). */
function DetailLoader({ id, wide, closing, qs }: { id: string; wide: boolean; closing: boolean; qs: string }) {
  const { me, cooperative } = useSession();
  const router = useRouter();
  const overview = useOverview(cooperative.id);
  const detail = useAlert(cooperative.id, id);
  const timeZone = overview.data?.cooperative.timezone ?? cooperative.timezone ?? DEFAULT_TZ;

  if (detail.isPending) return <PageSkeleton label="Memuat rincian…" />;
  if (!detail.data) {
    if (detail.error instanceof ApiError && detail.error.status === 404) {
      return <EmptyState>Rincian peringatan ini belum tersedia.</EmptyState>;
    }
    return (
      <div className="space-y-3">
        <p className="text-body">Rincian peringatan belum bisa diambil.</p>
        <Button variant="secondary" onClick={() => detail.refetch()}>
          Coba lagi
        </Button>
      </div>
    );
  }
  const back = () => router.replace(`${alertHref(id)}${qs}`);
  if (closing && !wide) {
    // L-A3 on a phone: its own screen under the detail (v3 3-peringatan-tutup).
    const a = detail.data;
    const allowed = canClose(a, me.user.role);
    return (
      <div data-testid="close-screen" className="space-y-5">
        <Link
          href={`${alertHref(id)}${qs}`}
          aria-label="Kembali ke rincian"
          className="-ml-2 inline-flex min-h-12 items-center gap-1 rounded-md px-2 text-body-lg focus-visible:outline-2 focus-visible:outline-ring"
        >
          <ChevronLeft aria-hidden className="size-6" />
          Rincian
        </Link>
        <h1 className="text-title-mobile">Tutup peringatan</h1>
        <div className="flex flex-wrap items-center gap-3">
          <LevelBadge level={a.level} />
          <p className="text-body-lg">{alertText(a, overview.data?.points ?? []).title}</p>
        </div>
        {allowed || a.status === "resolved" ? (
          <CloseAlertForm alert={a} onDone={back} onCancel={back} />
        ) : (
          <p className="text-body">Peringatan ini tidak bisa ditutup dari akun Anda.</p>
        )}
      </div>
    );
  }
  return (
    <AlertDetailView
      alert={detail.data}
      points={overview.data?.points ?? []}
      timeZone={timeZone}
      role={me.user.role}
      wide={wide}
      headingLevel={wide ? 2 : 1}
      qs={qs}
      closing={closing && wide && canClose(detail.data, me.user.role)}
      onCloseDone={back}
      onCloseCancel={back}
    />
  );
}

/**
 * L-A1 + L-A2. Phone (<1024): /dasbor/peringatan is the list, /dasbor/peringatan/<id> the
 * detail with a back link. Desktop (≥1024, D06 layar 2): list 368 px + detail panel on both
 * routes; without a chosen id the first alert (Merah) is open. Mode panggung has no alert
 * screen of its own; this one only gets larger type there (no text under 18 px).
 */
export function AlertsScreen() {
  const { cooperative } = useSession();
  const pathname = usePathname();
  const router = useRouter();
  const search = useSearchParams();
  const desktop = useMediaQuery(DESKTOP_QUERY);
  const overview = useOverview(cooperative.id);

  const routeId = alertIdFromPath(pathname);
  const closing = isClosePath(pathname);
  const tab = readTab(search);
  const level = readLevel(search);
  const qs = query(tab, level);
  const list = useAlertList(desktop || !routeId ? cooperative.id : undefined, tab, level === "all" ? null : level);

  const items = list.data?.pages.flatMap((p) => p.items);
  const first = items ? sortAlerts(items)[0] : undefined;
  const selectedId = routeId ?? (desktop ? (first?.id ?? null) : null);
  const timeZone = overview.data?.cooperative.timezone ?? cooperative.timezone ?? DEFAULT_TZ;

  // Changing tab or level starts from the list again (the old selection may not be in it).
  const go = (t: AlertTab, l: LevelFilter) => router.replace(`${LIST_PATH}${query(t, l)}`);

  const listPanel = (
    <AlertListPanel
      tab={tab}
      level={level}
      onTab={(t) => go(t, level)}
      onLevel={(l) => go(tab, l)}
      items={items}
      loading={list.isPending}
      failed={list.isError}
      onRetry={() => list.refetch()}
      hasMore={Boolean(list.hasNextPage)}
      loadingMore={list.isFetchingNextPage}
      onMore={() => list.fetchNextPage()}
      points={overview.data?.points ?? []}
      hrefFor={(id) => `${alertHref(id)}${qs}`}
      selectedId={desktop ? selectedId : null}
      timeZone={timeZone}
      now={overview.data?.server_time}
    />
  );

  if (!desktop) {
    if (routeId) {
      return (
        <>
          <Link
            href={`${LIST_PATH}${qs}`}
            aria-label="Kembali ke Peringatan"
            data-testid="back-link"
            className="-ml-2 mb-3 inline-flex min-h-12 items-center gap-1 rounded-md px-2 text-body-lg focus-visible:outline-2 focus-visible:outline-ring"
          >
            <ChevronLeft aria-hidden className="size-6" />
            Peringatan
          </Link>
          <DetailLoader id={routeId} wide={false} closing={closing} qs={qs} />
        </>
      );
    }
    return (
      <>
        <h1 className="mb-4 text-title-mobile">Peringatan</h1>
        {listPanel}
      </>
    );
  }

  return (
    <div className="mx-auto grid max-w-[1360px] grid-cols-[368px_minmax(0,1fr)] items-start gap-6">
      <div data-testid="alerts-list-column" className="min-w-0">
        <h1 className="mb-4 text-title">Peringatan</h1>
        {listPanel}
      </div>
      <div
        data-testid="alert-panel"
        className="sticky top-6 max-h-[calc(100dvh-3rem)] min-w-0 overflow-y-auto rounded-lg border border-border bg-card p-6"
      >
        {selectedId ? (
          <DetailLoader key={selectedId} id={selectedId} wide closing={closing && selectedId === routeId} qs={qs} />
        ) : list.isPending ? (
          <PageSkeleton label="Memuat rincian…" />
        ) : (
          <p className="text-body text-muted-foreground">Pilih peringatan di daftar untuk melihat rinciannya.</p>
        )}
      </div>
    </div>
  );
}
