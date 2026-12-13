"use client";

import { useState } from "react";
import { SimBadge } from "@/components/sim-badge";
import { EmptyState } from "@/components/states/empty-state";
import { PageSkeleton } from "@/components/states/skeleton";
import { useBlocks, useDevices, useMonitoringPoints } from "@/lib/api/queries";
import type { Schemas } from "@/lib/api/client";
import { isServerVirtualDevice, onlineWord } from "@/lib/demo";
import { fmtDate, fmtNum } from "@/lib/format";
import { useSession } from "@/lib/session/context";
import { DESKTOP_QUERY, useMediaQuery } from "@/lib/use-media-query";
import { cn } from "@/lib/utils";

type Block = Schemas["Block"];
type Point = Schemas["MonitoringPoint"];

const LAND_WORD: Record<Schemas["LandType"], string> = { mineral: "Tanah mineral", peat: "Gambut" };
const KIND_WORD: Record<Schemas["PointKind"], string> = { sentinel: "Kumbang", rain_gauge: "Hujan", peat_well: "Gambut" };

/** High-risk window as neutral text, never a colour (D04 L-D3). */
export function riskText(b: Block): string {
  if (!b.planting_date) return "Belum ditanam";
  if (!b.high_risk_window) return "Tidak sedang masa rawan";
  return `Masa rawan bulan ke-${b.high_risk_window.month_no}, sampai ${fmtDate(b.high_risk_window.ends_on)}`;
}

type Device = Schemas["Device"];

/**
 * What feeds the point now, in words: "Papan TRP-D01", "Simulasi TRP-SIM-02", or offline. A
 * board that is offline or has never reported says so, with the same words as the Perangkat
 * screen (`onlineWord` from listDevices: is_offline, last_seen_at; never counted here).
 * The server's own virtual device does not report on its own, so it gets no such word.
 */
export function sourceWord(p: Point, devices: Device[] | undefined): string {
  if (!p.is_active) return "Tidak aktif";
  if (!p.source) return "Offline: belum ada sensor yang dipetakan";
  const base = `${p.source.is_simulated ? "Simulasi" : "Papan"} ${p.source.device_uid}`;
  const device = devices?.find((d) => d.id === p.source!.device_id);
  if (!device || isServerVirtualDevice(device)) return base;
  const word = onlineWord(device);
  return word === "Online" ? base : `${base} · ${word.toLowerCase()}`;
}

function PointRow({ p, devices }: { p: Point; devices: Device[] | undefined }) {
  return (
    <li data-testid={`block-point-${p.code}`} className="py-2.5">
      <div className="flex items-center gap-3">
        <span className="w-10 font-bold">{p.code}</span>
        <span className="mr-auto text-muted-foreground">{KIND_WORD[p.kind]}</span>
        {p.source?.is_simulated && p.is_active && <SimBadge />}
      </div>
      <p data-testid="point-source" className="mt-0.5 pl-[3.25rem]">
        {sourceWord(p, devices)}
      </p>
    </li>
  );
}

function PointList({ points, devices }: { points: Point[]; devices: Device[] | undefined }) {
  if (!points.length) return <p className="text-body text-muted-foreground">Belum ada titik pantau di blok ini.</p>;
  return <ul className="divide-y divide-border text-body">{points.map((p) => <PointRow key={p.id} p={p} devices={devices} />)}</ul>;
}

function Facts({ b }: { b: Block }) {
  return (
    <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-body">
      <dt className="text-muted-foreground">Luas</dt>
      <dd className="tabular">{fmtNum(b.area_ha)} ha</dd>
      <dt className="text-muted-foreground">Jenis lahan</dt>
      <dd>{LAND_WORD[b.land_type]}</dd>
      <dt className="text-muted-foreground">Tanam</dt>
      <dd>{b.planting_date ? fmtDate(b.planting_date) : "Belum ditanam"}</dd>
      <dt className="text-muted-foreground">Masa rawan</dt>
      <dd data-testid="risk-text">{riskText(b)}</dd>
    </dl>
  );
}

/**
 * L-D3 Blok & titik pantau (admin, read only): a card per block on phones, a table with a detail
 * panel from 1024 px (RR7). Adding or changing blocks and points is P1: no buttons for it.
 */
export function BlocksScreen() {
  const { cooperative } = useSession();
  const blocks = useBlocks(cooperative.id);
  const points = useMonitoringPoints(cooperative.id, { fresh: true });
  // Offline words come from listDevices; if it cannot be read the screen still shows the sources.
  const devices = useDevices(cooperative.id, { fresh: true });
  const desktop = useMediaQuery(DESKTOP_QUERY);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  if (blocks.isPending || points.isPending) return <PageSkeleton label="Memuat blok…" />;
  if (!blocks.data || !points.data) return <p className="text-body">Daftar blok belum bisa diambil. Coba lagi sebentar.</p>;
  const items = blocks.data.items;
  if (!items.length) return <EmptyState>Belum ada blok.</EmptyState>;
  const pointsOf = (b: Block) => points.data.items.filter((p) => p.block_id === b.id);

  if (!desktop) {
    return (
      <ul className="space-y-3">
        {items.map((b) => (
          <li key={b.id} data-testid={`block-${b.code}`} className="rounded-lg border border-border bg-card p-4">
            <h2 className="text-heading">
              {b.code} <span className="text-body font-normal text-muted-foreground">{b.name}</span>
            </h2>
            <div className="mt-3 border-t border-border pt-3">
              <Facts b={b} />
            </div>
            <h3 className="mt-4 text-body-lg font-bold">Titik pantau</h3>
            <PointList points={pointsOf(b)} devices={devices.data?.items} />
          </li>
        ))}
      </ul>
    );
  }

  const selected = items.find((b) => b.id === selectedId) ?? items[0];
  return (
    <div className="mx-auto grid max-w-[1360px] grid-cols-[minmax(0,3fr)_minmax(0,2fr)] items-start gap-5">
      <div className="overflow-x-auto rounded-lg border border-border bg-card">
        <table className="w-full text-left text-body">
          <thead className="border-b border-border bg-muted text-label text-muted-foreground">
            <tr>
              <th scope="col" className="px-4 py-3 font-semibold">Blok</th>
              <th scope="col" className="px-4 py-3 font-semibold whitespace-nowrap">Luas</th>
              <th scope="col" className="px-4 py-3 font-semibold">Lahan</th>
              <th scope="col" className="px-4 py-3 font-semibold">Masa rawan</th>
              <th scope="col" className="px-4 py-3 font-semibold">Titik</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {items.map((b) => (
              <tr key={b.id} data-testid={`block-${b.code}`} aria-selected={b.id === selected.id} className={cn("transition-colors duration-150", b.id === selected.id ? "bg-primary-subtle" : "hover:bg-muted")}>
                <td className="px-4 py-3.5">
                  <button
                    type="button"
                    onClick={() => setSelectedId(b.id)}
                    className="text-left font-semibold underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
                  >
                    {b.code}
                  </button>
                  <span className="block text-label font-normal text-muted-foreground">{b.name}</span>
                </td>
                <td className="px-4 py-3.5 whitespace-nowrap tabular">{fmtNum(b.area_ha)} ha</td>
                <td className="px-4 py-3.5">{LAND_WORD[b.land_type]}</td>
                <td className="px-4 py-3.5 text-muted-foreground">{riskText(b)}</td>
                <td className="px-4 py-3.5 tabular">{pointsOf(b).map((p) => p.code).join(", ") || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <section data-testid="block-detail" aria-label={`Rincian blok ${selected.code}`} className="rounded-lg border border-border bg-card p-5">
        <h2 className="text-heading">
          {selected.code} <span className="text-body font-normal text-muted-foreground">{selected.name}</span>
        </h2>
        <div className="mt-3 border-t border-border pt-3">
          <Facts b={selected} />
        </div>
        <h3 className="mt-4 text-body-lg font-bold">Titik pantau</h3>
        <PointList points={pointsOf(selected)} devices={devices.data?.items} />
      </section>
    </div>
  );
}
