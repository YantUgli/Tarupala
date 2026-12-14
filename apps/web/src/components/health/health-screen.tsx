"use client";

import { CircleX, Clock, RefreshCw, WifiOff } from "lucide-react";
import Link from "next/link";
import { SimBadge } from "@/components/sim-badge";
import { ErrorLine } from "@/components/states/error-line";
import { PageSkeleton } from "@/components/states/skeleton";
import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/api/client";
import { useSystemHealth } from "@/lib/api/queries";
import { fmtDateTime, fmtTime } from "@/lib/format";
import { clockSkewText, jobLabel, relativeAgo, type HealthJob, type SystemHealth } from "@/lib/health";
import { useSession } from "@/lib/session/context";

type HealthDevice = SystemHealth["devices"][number];

const NEUTRAL = "inline-flex items-center gap-1.5 font-semibold whitespace-nowrap";

/** Same words and marks as the Perangkat screen (L-D2); offline is neutral, never red. */
function DeviceState({ d }: { d: HealthDevice }) {
  if (!d.last_seen_at)
    return (
      <span data-testid="health-device-state" className={`${NEUTRAL} text-muted-foreground`}>
        <Clock aria-hidden className="size-4 shrink-0" />
        Belum pernah mengirim
      </span>
    );
  if (d.is_offline)
    return (
      <span data-testid="health-device-state" className={`${NEUTRAL} text-muted-foreground`}>
        <WifiOff aria-hidden className="size-4 shrink-0" />
        Offline
      </span>
    );
  return (
    <span data-testid="health-device-state" className={`${NEUTRAL} text-foreground`}>
      <span aria-hidden className="size-2.5 shrink-0 rounded-full bg-primary" />
      Online
    </span>
  );
}

function seen(d: HealthDevice, tz: string, now: number): string {
  if (!d.last_seen_at) return "belum ada";
  return `${relativeAgo(d.last_seen_at, now)} (${fmtTime(d.last_seen_at, tz, true)})`;
}

function JobState({ job }: { job: HealthJob }) {
  if (job.last_run_at === null)
    return (
      <span data-testid="health-job-state" className="text-muted-foreground">
        Belum pernah berjalan
      </span>
    );
  if (job.last_status === "error")
    return (
      <span data-testid="health-job-state" className={`${NEUTRAL} text-foreground`}>
        <CircleX aria-hidden className="size-4 shrink-0" />
        Gagal
      </span>
    );
  return (
    <span data-testid="health-job-state" className="font-semibold">
      Berhasil
    </span>
  );
}

function jobTime(job: HealthJob, tz: string, now: number): string {
  return job.last_run_at ? `${relativeAgo(job.last_run_at, now)} (${fmtDateTime(job.last_run_at, tz)})` : "—";
}

const PANEL = "rounded-lg border border-border bg-card p-4";

/**
 * L-D4 Kesehatan sistem (admin): devices, the message queue and the scheduled jobs. Loaded
 * when the screen opens and by "Muat ulang" only (K34). Everything is neutral: no yellow/red.
 */
export function HealthScreen() {
  const { cooperative } = useSession();
  const health = useSystemHealth(cooperative.id);
  const tz = cooperative.timezone;

  if (health.isPending) return <PageSkeleton label="Memuat kesehatan sistem…" />;
  if (!health.data) {
    const e = health.error;
    const message =
      e instanceof ApiError && e.status === 403
        ? "Layar ini hanya untuk admin Tarupala."
        : "Kesehatan sistem belum bisa diambil. Coba lagi sebentar.";
    return (
      <div>
        <ErrorLine message={message} testId="health-error" />
        <Button variant="secondary" className="mt-3 h-14 w-full lg:h-12 lg:w-auto" onClick={() => void health.refetch()}>
          Muat ulang
        </Button>
      </div>
    );
  }

  const h = health.data;
  // "Now" is the moment the data was loaded: the page does not tick (K34), so ages stay consistent with it.
  const now = health.dataUpdatedAt;
  const skew = clockSkewText(h.server_time, health.dataUpdatedAt);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2">
        <div>
          <p data-testid="health-server-time" className="text-body">
            Waktu server <strong className="font-semibold tabular">{fmtTime(h.server_time, tz, true)}</strong>
          </p>
          {skew && (
            <p data-testid="health-skew" className="text-body text-muted-foreground">
              {skew}
            </p>
          )}
          <p data-testid="health-updated" className="text-label text-muted-foreground">
            Diperbarui {fmtTime(new Date(health.dataUpdatedAt).toISOString(), tz, true)}
          </p>
        </div>
        <Button variant="secondary" className="h-14 w-full gap-2 sm:w-auto lg:h-12" disabled={health.isFetching} onClick={() => void health.refetch()}>
          <RefreshCw aria-hidden className="size-5" />
          Muat ulang
        </Button>
      </div>
      {health.isError && <ErrorLine message="Muat ulang belum berhasil. Data di bawah dari pemuatan sebelumnya." testId="health-error" />}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <section data-testid="health-devices" aria-labelledby="health-devices-title" className={PANEL}>
          <h2 id="health-devices-title" className="text-heading">
            Perangkat
          </h2>
          <ul className="mt-2 divide-y divide-border">
            {h.devices.map((d) => (
              <li key={d.device_uid} data-testid={`health-device-${d.device_uid}`} className="space-y-1 py-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-semibold">{d.device_uid}</span>
                  <DeviceState d={d} />
                </div>
                <div className="flex flex-wrap items-center gap-x-3 text-body text-muted-foreground">
                  <span>Terakhir terlihat {seen(d, tz, now)}</span>
                  {d.is_simulated && <SimBadge />}
                </div>
              </li>
            ))}
          </ul>
        </section>

        <section data-testid="health-queue" aria-labelledby="health-queue-title" className={PANEL}>
          <h2 id="health-queue-title" className="text-heading">
            Antrean pesan
          </h2>
          <dl className="mt-2 grid grid-cols-2 gap-4">
            <div>
              <dt className="text-body text-muted-foreground">Menunggu</dt>
              <dd data-testid="health-queued" className="text-title-mobile font-bold tabular">
                {h.notifications.queued}
              </dd>
            </div>
            <div>
              <dt className="text-body text-muted-foreground">Gagal</dt>
              <dd data-testid="health-failed" className="text-title-mobile font-bold tabular">
                {h.notifications.failed}
              </dd>
            </div>
          </dl>
          {h.notifications.failed > 0 && (
            <Link data-testid="health-messages-link" href="/dasbor/pesan" className="mt-3 inline-block text-body font-semibold underline underline-offset-4">
              Lihat di layar Pesan
            </Link>
          )}
        </section>

        <section data-testid="health-jobs" aria-labelledby="health-jobs-title" className={PANEL}>
          <h2 id="health-jobs-title" className="text-heading">
            Jadwal
          </h2>
          <ul className="mt-2 divide-y divide-border">
            {h.jobs.map((j) => (
              <li key={j.name} data-testid={`health-job-${j.name}`} className="space-y-1 py-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-semibold">{jobLabel(j.name)}</span>
                  <JobState job={j} />
                </div>
                <p className="text-body text-muted-foreground">Terakhir berjalan {jobTime(j, tz, now)}</p>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}
