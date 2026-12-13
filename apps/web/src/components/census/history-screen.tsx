"use client";

import { useState } from "react";
import { PageSkeleton } from "@/components/states/skeleton";
import { EmptyState } from "@/components/states/empty-state";
import { Button } from "@/components/ui/button";
import type { Schemas } from "@/lib/api/client";
import { useBlocks, useCensusSurveys, useLatestCensusPerBlock, useOverview } from "@/lib/api/queries";
import { DEFAULT_TZ, fmtDate, fmtDec, fmtNum, localDate } from "@/lib/format";
import { useSession } from "@/lib/session/context";
import { DESKTOP_QUERY, useMediaQuery } from "@/lib/use-media-query";

type Survey = Schemas["CensusSurvey"];

/** `damaged_frond_pct` is null when no fronds were observed: a dash, never 0 %. */
export const frondText = (s: Survey) => (s.damaged_frond_pct === null ? "–" : `${fmtDec(s.damaged_frond_pct)}%`);

/** "Sensus terakhir per blok": the newest survey date of each block, and who has none this month. */
function Summary({ timeZone }: { timeZone: string }) {
  const { cooperative } = useSession();
  const blocks = useBlocks(cooperative.id);
  const items = blocks.data?.items ?? [];
  const latest = useLatestCensusPerBlock(
    cooperative.id,
    items.map((b) => b.id),
  );
  if (!items.length) return null;
  const month = localDate(new Date().toISOString(), timeZone).slice(0, 7);
  const rows = items.map((b, i) => {
    const q = latest[i];
    const date = q?.data?.items[0]?.surveyed_at ?? null;
    return { block: b, date, loading: q?.isPending ?? true, failed: q?.isError ?? false, thisMonth: date?.startsWith(month) ?? false };
  });
  if (rows.some((r) => r.loading)) return <div role="status" className="h-24 animate-pulse rounded-lg bg-muted"><span className="sr-only">Memuat ringkasan…</span></div>;
  const missing = rows.filter((r) => !r.failed && !r.thisMonth).map((r) => r.block.code);
  return (
    <section data-testid="census-summary" aria-labelledby="census-summary-title" className="rounded-lg border border-border bg-card p-4">
      <h2 id="census-summary-title" className="text-heading">Sensus terakhir per blok</h2>
      {missing.length > 0 && (
        <p data-testid="census-missing" className="mt-2 text-body">
          Belum disensus bulan ini: <span className="font-bold">{missing.join(", ")}</span>
        </p>
      )}
      <ul className="mt-3 divide-y divide-border">
        {rows.map((r) => (
          <li key={r.block.id} data-testid={`census-last-${r.block.code}`} className="flex flex-wrap items-baseline justify-between gap-x-4 py-2">
            <span className="text-body-lg font-bold">Blok {r.block.code}</span>
            <span className="text-body text-muted-foreground">
              {r.failed ? "belum bisa diambil" : r.date ? fmtDate(r.date) : "belum pernah disensus"}
              {!r.failed && !r.thisMonth && r.date ? " · belum bulan ini" : ""}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}

function SurveyCard({ s }: { s: Survey }) {
  return (
    <li data-testid="census-item" className="rounded-lg border border-border bg-card px-4 py-3">
      <div className="flex items-baseline justify-between gap-3">
        <p className="text-body-lg font-bold">Blok {s.block_code}</p>
        <p className="text-body text-muted-foreground">{fmtDate(s.surveyed_at)}</p>
      </div>
      <p className="mt-1 text-body">
        <span className="font-bold tabular">{fmtNum(s.palms_attacked)}</span> dari <span className="tabular">{fmtNum(s.palms_observed)}</span> pokok terserang ·{" "}
        <span className="font-bold tabular">{fmtDec(s.attacked_palms_per_ha)}</span> per ha
      </p>
      <p className="text-body">Pelepah rusak: <span className="font-bold tabular">{frondText(s)}</span></p>
      <p className="text-label text-muted-foreground">{s.surveyor.name}</p>
    </li>
  );
}

function SurveyTable({ items }: { items: Survey[] }) {
  const th = "px-4 py-3 font-semibold whitespace-nowrap";
  return (
    <div className="overflow-x-auto rounded-lg border border-border bg-card">
      <table data-testid="census-table" className="w-full text-left text-body">
        <caption className="sr-only">Riwayat sensus, isian terbaru di atas</caption>
        <thead className="border-b border-border bg-muted text-label text-muted-foreground">
          <tr>
            <th scope="col" className={th}>Blok</th>
            <th scope="col" className={th}>Tanggal</th>
            <th scope="col" className={`${th} text-right`}>Pokok diamati</th>
            <th scope="col" className={`${th} text-right`}>Terserang</th>
            <th scope="col" className={`${th} text-right`}>Terserang per ha</th>
            <th scope="col" className={`${th} text-right`}>Pelepah rusak</th>
            <th scope="col" className={th}>Petugas</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {items.map((s) => (
            <tr key={s.id} data-testid="census-item">
              <th scope="row" className="px-4 py-2.5 font-bold whitespace-nowrap">{s.block_code}</th>
              <td className="px-4 py-2.5 whitespace-nowrap">{fmtDate(s.surveyed_at)}</td>
              <td className="px-4 py-2.5 text-right tabular">{fmtNum(s.palms_observed)}</td>
              <td className="px-4 py-2.5 text-right tabular">{fmtNum(s.palms_attacked)}</td>
              <td className="px-4 py-2.5 text-right tabular">{fmtDec(s.attacked_palms_per_ha)}</td>
              <td className="px-4 py-2.5 text-right tabular">{frondText(s)}</td>
              <td className="px-4 py-2.5 whitespace-nowrap">{s.surveyor.name}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/**
 * L-C6 Riwayat sensus (all roles): summary per block, a block filter and the list, newest first
 * (phone: cards, desktop: table). Surveys still in the phone's offline queue are not here (W08).
 */
export function CensusHistoryScreen() {
  const { cooperative } = useSession();
  const overview = useOverview(cooperative.id);
  const blocks = useBlocks(cooperative.id);
  const desktop = useMediaQuery(DESKTOP_QUERY);
  const [blockId, setBlockId] = useState<string | null>(null);
  const list = useCensusSurveys(cooperative.id, blockId);
  const timeZone = overview.data?.cooperative.timezone ?? cooperative.timezone ?? DEFAULT_TZ;
  const items = list.data?.pages.flatMap((p) => p.items) ?? [];

  return (
    <div className="mx-auto max-w-[1360px] space-y-5">
      <h1 className="text-title-mobile lg:text-title">Riwayat sensus</h1>
      <Summary timeZone={timeZone} />
      <div>
        <label htmlFor="census-block" className="block text-label text-muted-foreground">Blok</label>
        <select
          id="census-block"
          value={blockId ?? ""}
          onChange={(e) => setBlockId(e.target.value || null)}
          className="mt-1 h-12 w-full max-w-xs rounded-md border border-input bg-card px-3 text-body-lg focus-visible:outline-2 focus-visible:outline-ring"
        >
          <option value="">Semua blok</option>
          {(blocks.data?.items ?? []).map((b) => (
            <option key={b.id} value={b.id}>
              Blok {b.code}
            </option>
          ))}
        </select>
      </div>
      {list.isPending ? (
        <PageSkeleton label="Memuat riwayat…" />
      ) : list.isError ? (
        <div className="space-y-3">
          <p className="text-body">Riwayat sensus belum bisa diambil. Coba lagi sebentar.</p>
          <Button variant="secondary" onClick={() => void list.refetch()}>
            Coba lagi
          </Button>
        </div>
      ) : !items.length ? (
        <EmptyState>{blockId ? "Belum ada isian sensus untuk blok ini." : "Belum ada isian sensus."}</EmptyState>
      ) : (
        <>
          {desktop ? (
            <SurveyTable items={items} />
          ) : (
            <ul data-testid="census-list" className="space-y-3">
              {items.map((s) => (
                <SurveyCard key={s.id} s={s} />
              ))}
            </ul>
          )}
          {list.hasNextPage && (
            <Button variant="secondary" onClick={() => void list.fetchNextPage()} disabled={list.isFetchingNextPage}>
              {list.isFetchingNextPage ? "Memuat…" : "Muat lebih banyak"}
            </Button>
          )}
        </>
      )}
    </div>
  );
}
