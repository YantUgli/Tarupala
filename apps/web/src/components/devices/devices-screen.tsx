"use client";

import { Clock, WifiOff } from "lucide-react";
import { SimBadge } from "@/components/sim-badge";
import { EmptyState } from "@/components/states/empty-state";
import { PageSkeleton } from "@/components/states/skeleton";
import { useDevices, useOverview } from "@/lib/api/queries";
import { fmtInterval, HARDWARE_WORD, onlineWord, type Device } from "@/lib/demo";
import { fmtTime } from "@/lib/format";
import { useSession } from "@/lib/session/context";
import { DESKTOP_QUERY, useMediaQuery } from "@/lib/use-media-query";

function lastTime(d: Device, tz: string): string {
  return d.last_seen_at ? fmtTime(d.last_seen_at, tz, true) : "belum ada";
}

/** Server-owned virtual device (TRP-SIM-01) does not report on an interval (W06 curation note). */
function isServerVirtualDevice(d: Device): boolean {
  return d.is_simulated && d.device_uid === "TRP-SIM-01";
}

function interval(d: Device): string {
  if (isServerVirtualDevice(d)) return "Dipakai server (riwayat dan input tiruan)";
  return `tiap ${fmtInterval(d.effective_interval_s)}${d.report_interval_s !== null ? " (khusus perangkat ini)" : ""}`;
}

function Sensors({ d }: { d: Device }) {
  if (!d.sensors.length) return <span className="text-muted-foreground">Tidak memetakan titik mana pun</span>;
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-1">
      {d.sensors.map((s) => (
        <li key={s.sensor_key} className="tabular">
          {s.sensor_key} → <strong className="font-semibold">{s.monitoring_point_code}</strong>
        </li>
      ))}
    </ul>
  );
}

/** Neutral online word with distinct non-squishable icons/shapes, readable without colour (W06 curation note). */
function OnlineWord({ d }: { d: Device }) {
  const word = onlineWord(d);
  if (!d.last_seen_at) {
    return (
      <span data-testid="device-online" className="inline-flex items-center gap-1.5 font-semibold whitespace-nowrap text-muted-foreground">
        <Clock aria-hidden className="size-4 shrink-0" />
        {word}
      </span>
    );
  }
  if (d.is_offline) {
    return (
      <span data-testid="device-online" className="inline-flex items-center gap-1.5 font-semibold whitespace-nowrap text-muted-foreground">
        <WifiOff aria-hidden className="size-4 shrink-0" />
        {word}
      </span>
    );
  }
  return (
    <span data-testid="device-online" className="inline-flex items-center gap-1.5 font-semibold whitespace-nowrap text-foreground">
      <span aria-hidden className="size-2.5 shrink-0 rounded-full bg-primary" />
      {word}
    </span>
  );
}

function Kind({ d }: { d: Device }) {
  return d.is_simulated ? <SimBadge /> : <span className="whitespace-nowrap">Fisik · {HARDWARE_WORD[d.hardware]}</span>;
}

/**
 * L-D2 Perangkat (admin, read only): one card per device on phones, a table row from 1024 px.
 * listDevices reloads every 5 s only while this screen is open (W06): this is where a board
 * is checked live, and the overview poll carries neither last_seq nor the device list.
 */
export function DevicesScreen() {
  const { cooperative } = useSession();
  const overview = useOverview(cooperative.id);
  const devices = useDevices(cooperative.id, { poll: true });
  const desktop = useMediaQuery(DESKTOP_QUERY);
  const tz = overview.data?.cooperative.timezone ?? cooperative.timezone;

  if (devices.isPending) return <PageSkeleton label="Memuat perangkat…" />;
  if (!devices.data) return <p className="text-body">Daftar perangkat belum bisa diambil. Coba lagi sebentar.</p>;
  const items = devices.data.items;
  if (!items.length) return <EmptyState>Belum ada perangkat terdaftar.</EmptyState>;

  if (desktop) {
    return (
      <div className="mx-auto max-w-[1360px] overflow-x-auto rounded-lg border border-border bg-card">
        <table className="w-full text-left text-body">
          <thead className="border-b border-border bg-muted text-label text-muted-foreground">
            <tr>
              <th className="px-4 py-3 font-semibold whitespace-nowrap">Perangkat</th>
              <th className="px-4 py-3 font-semibold whitespace-nowrap">Jenis</th>
              <th className="px-4 py-3 font-semibold whitespace-nowrap">Keadaan</th>
              <th className="px-4 py-3 font-semibold whitespace-nowrap">Data terakhir</th>
              <th className="px-4 py-3 font-semibold whitespace-nowrap">seq terakhir</th>
              <th className="px-4 py-3 font-semibold whitespace-nowrap">Interval</th>
              <th className="px-4 py-3 font-semibold whitespace-nowrap">Sensor → titik</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {items.map((d) => (
              <tr key={d.id} data-testid={`device-${d.device_uid}`} className="transition-colors duration-150 hover:bg-muted">
                <td className="px-4 py-3.5 font-semibold whitespace-nowrap">{d.device_uid}</td>
                <td className="px-4 py-3.5">
                  <Kind d={d} />
                </td>
                <td className="px-4 py-3.5">
                  <OnlineWord d={d} />
                </td>
                <td className="px-4 py-3.5 whitespace-nowrap tabular">{lastTime(d, tz)}</td>
                <td className="px-4 py-3.5 whitespace-nowrap tabular">{d.last_seq ?? "—"}</td>
                <td className="px-4 py-3.5 text-muted-foreground">{interval(d)}</td>
                <td className="px-4 py-3.5">
                  <Sensors d={d} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }

  return (
    <ul className="space-y-3">
      {items.map((d) => (
        <li key={d.id} data-testid={`device-${d.device_uid}`} className="rounded-lg border border-border bg-card p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-heading">{d.device_uid}</h2>
            <OnlineWord d={d} />
          </div>
          <div className="mt-1.5 text-body">
            <Kind d={d} />
          </div>
          <dl className="mt-3.5 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 border-t border-border pt-3 text-body">
            <dt className="text-muted-foreground">Data terakhir</dt>
            <dd className="tabular">{lastTime(d, tz)}</dd>
            <dt className="text-muted-foreground">seq terakhir</dt>
            <dd className="tabular">{d.last_seq ?? "—"}</dd>
            <dt className="text-muted-foreground">Interval</dt>
            <dd>{interval(d)}</dd>
            <dt className="text-muted-foreground">Sensor</dt>
            <dd>
              <Sensors d={d} />
            </dd>
          </dl>
        </li>
      ))}
    </ul>
  );
}
