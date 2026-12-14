"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent, type ReactNode } from "react";
import { ModuleIcon, type Module } from "@/components/home/module-icon";
import { SimBadge } from "@/components/sim-badge";
import { PageSkeleton } from "@/components/states/skeleton";
import { Button } from "@/components/ui/button";
import { api, ApiError, unwrap, type Overview } from "@/lib/api/client";
import { useDevices, useMonitoringPoints, useOverview } from "@/lib/api/queries";
import {
  DEMO_POINT_CODES,
  demoErrorText,
  POINT_NOT_SIMULATED,
  readingText,
  sourceLabel,
  switchTarget,
  type Device,
  type InjectKind,
  type InjectResult,
  type MonitoringPoint,
} from "@/lib/demo";
import { fmtDec, fmtNum, fmtTime } from "@/lib/format";
import { evaluateText, type EvaluateResult, type EvaluateScope } from "@/lib/health";
import { useSession } from "@/lib/session/context";
import { cn } from "@/lib/utils";

/** Results kept in the log under the cards (W06). */
const LOG_SIZE = 10;

type LogEntry = { id: number; at: string; result: InjectResult };

/** ≥56 px on phones (D04 L-D1), the usual 48 px from 1024 px. */
const BIG = "h-14 w-full text-body-lg lg:h-12";

type PointStatus = Overview["points"][number];

/** The point's latest value from the polled overview, in words. */
function latestValue(status: PointStatus | undefined): string {
  if (!status) return "Belum ada data";
  if (status.catch) return `${fmtNum(status.catch.week_to_date)} ekor minggu ini`;
  if (status.rain) return `${fmtDec(status.rain.today_mm)} mm hujan hari ini`;
  if (status.peat) return `Air ${fmtNum(status.peat.depth_cm)} cm di bawah permukaan`;
  return "Belum ada data";
}

/**
 * L-D1 Panel peragaan (admin, never projected): one card per board point (S1, H1, G1) with its
 * source, its latest value from the shared overview poll, the source switch and the simulated
 * input; a log of the last results; and "Reset peragaan" far below, behind a second step.
 */
export function DemoPanel() {
  const { cooperative } = useSession();
  const overview = useOverview(cooperative.id);
  const points = useMonitoringPoints(cooperative.id);
  const devices = useDevices(cooperative.id);
  const [log, setLog] = useState<LogEntry[]>([]);

  if (points.isPending || devices.isPending) return <PageSkeleton label="Memuat panel peragaan…" />;
  if (!points.data || !devices.data) {
    return <p className="text-body">Titik pantau dan perangkat belum bisa diambil. Coba lagi sebentar.</p>;
  }

  const demoMode = overview.data?.demo_mode ?? cooperative.demo_mode;
  const tz = overview.data?.cooperative.timezone ?? cooperative.timezone;
  const cards = DEMO_POINT_CODES.flatMap((code) => points.data.items.filter((p) => p.code === code));
  const addLog = (result: InjectResult) =>
    setLog((l) => [{ id: Date.now() + Math.random(), at: new Date().toISOString(), result }, ...l].slice(0, LOG_SIZE));

  return (
    <div className="space-y-6">
      {!demoMode && (
        <p data-testid="demo-off" className="rounded-lg border border-border bg-card p-4 text-body">
          Mode peragaan sedang mati untuk koperasi ini, jadi semua tombol di panel ini tidak aktif. Nyalakan mode
          peragaan di pengaturan koperasi untuk memakainya.
        </p>
      )}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        {cards.map((p) => (
          <PointCard
            key={p.id}
            point={p}
            devices={devices.data.items}
            status={overview.data?.points.find((s) => s.id === p.id)}
            tz={tz}
            enabled={demoMode}
            onResult={addLog}
          />
        ))}
      </div>
      <InjectLog entries={log} tz={tz} />
      <EvaluateNow enabled={demoMode} tz={tz} />
      <ResetDemo enabled={demoMode} tz={tz} onDone={() => setLog([])} />
    </div>
  );
}

function PointCard({
  point,
  devices,
  status,
  tz,
  enabled,
  onResult,
}: {
  point: MonitoringPoint;
  devices: readonly Device[];
  status: PointStatus | undefined;
  tz: string;
  enabled: boolean;
  onResult: (r: InjectResult) => void;
}) {
  const { cooperative } = useSession();
  const queryClient = useQueryClient();
  const [message, setMessage] = useState<string | null>(null);
  const simulated = Boolean(point.source?.is_simulated);
  const target = switchTarget(point, devices);

  const switchSource = useMutation({
    mutationFn: () =>
      unwrap(
        api.PUT("/cooperatives/{cooperative_id}/monitoring-points/{monitoring_point_id}/source", {
          params: { path: { cooperative_id: cooperative.id, monitoring_point_id: point.id } },
          body: { device_id: target!.device.id, sensor_key: target!.sensorKey },
        }),
      ),
    onMutate: () => setMessage(null),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["monitoring-points"] });
      void queryClient.invalidateQueries({ queryKey: ["devices"] });
      void queryClient.invalidateQueries({ queryKey: ["overview"] });
    },
    onError: (e) => setMessage(demoErrorText(e)),
  });

  const inject = useMutation({
    mutationFn: (input: { kind: InjectKind; count?: number; depth_cm?: number }) =>
      unwrap(
        api.POST("/cooperatives/{cooperative_id}/demo/inject", {
          params: { path: { cooperative_id: cooperative.id } },
          body: { monitoring_point_id: point.id, ...input },
        }),
      ),
    onMutate: () => setMessage(null),
    onSuccess: (r) => {
      onResult(r);
      // One reload so the value shows at once; the 3 s overview poll stays the only poll.
      void queryClient.invalidateQueries({ queryKey: ["overview"] });
    },
    onError: (e) => setMessage(demoErrorText(e)),
  });

  const busy = switchSource.isPending || inject.isPending;
  const canInject = enabled && simulated && !busy;
  const block = point.block_code ? ` · blok ${point.block_code}` : "";
  const pointModule: Module = point.kind === "sentinel" ? "catch" : point.kind === "rain_gauge" ? "rain" : "peat";

  return (
    <section
      data-testid={`demo-point-${point.code}`}
      aria-labelledby={`demo-point-${point.code}-title`}
      className="flex flex-col gap-3.5 rounded-lg border border-border bg-card p-5"
    >
      <header className="space-y-1.5">
        <div className="flex items-center gap-2.5">
          <ModuleIcon module={pointModule} className="size-9" />
          <h2 id={`demo-point-${point.code}-title`} className="text-heading">
            {point.code} <span className="text-body font-normal text-muted-foreground">{point.name}{block}</span>
          </h2>
        </div>
        <p data-testid="demo-source" className="flex flex-wrap items-center gap-2 text-body">
          <span>
            Sumber: <strong className="font-semibold">{sourceLabel(point)}</strong>
          </span>
          {simulated && <SimBadge />}
        </p>
      </header>
      <div className="rounded-md bg-muted px-3.5 py-2.5">
        <p data-testid="demo-value" className="text-body-lg font-semibold tabular text-foreground">
          {latestValue(status)}
        </p>
        {status?.last_reading_at && (
          <p className="mt-0.5 text-label text-muted-foreground tabular">Data terakhir {fmtTime(status.last_reading_at, tz, true)}</p>
        )}
        {status?.is_offline && <p className="mt-0.5 text-label text-muted-foreground">Perangkat sumber sedang tidak mengirim data.</p>}
      </div>

      <Button
        variant="secondary"
        className={BIG}
        disabled={!enabled || busy || !target}
        onClick={() => switchSource.mutate()}
      >
        {simulated ? "Kembali ke papan" : "Pindah ke simulasi"}
      </Button>
      {!target && (
        <p className="text-label text-muted-foreground">
          {simulated ? "Papan tidak ada di daftar perangkat." : "Perangkat simulasi tidak ada di daftar perangkat."}
        </p>
      )}

      <div className="border-t border-border pt-3">
        <p className="mb-2 text-label text-muted-foreground">Input tiruan</p>
        <InjectControls point={point} enabled={canInject} onInject={(input) => inject.mutate(input)} />
        {enabled && !simulated && (
          <p data-testid="inject-hint" className="mt-2 text-label text-muted-foreground">
            {POINT_NOT_SIMULATED}
          </p>
        )}
      </div>

      <p data-testid="demo-message" role="status" className="min-h-0 text-body empty:hidden">
        {message}
      </p>
    </section>
  );
}

function InjectControls({
  point,
  enabled,
  onInject,
}: {
  point: MonitoringPoint;
  enabled: boolean;
  onInject: (input: { kind: InjectKind; count?: number; depth_cm?: number }) => void;
}) {
  const [depth, setDepth] = useState("");
  const [depthError, setDepthError] = useState<string | null>(null);

  if (point.kind === "sentinel") {
    return (
      <div className="grid grid-cols-[minmax(0,3fr)_minmax(0,2fr)] gap-2">
        <Button className={cn(BIG, "px-3")} disabled={!enabled} onClick={() => onInject({ kind: "catch", count: 1 })}>
          +1 tangkapan
        </Button>
        <Button className={cn(BIG, "px-3")} disabled={!enabled} onClick={() => onInject({ kind: "catch", count: 5 })} aria-label="+5 tangkapan">
          +5
        </Button>
      </div>
    );
  }
  if (point.kind === "rain_gauge") {
    return (
      <Button className={BIG} disabled={!enabled} onClick={() => onInject({ kind: "rain_tip", count: 1 })}>
        +1 pulsa hujan
      </Button>
    );
  }
  const submit = (e: FormEvent) => {
    e.preventDefault();
    const value = Number(depth.trim().replace(",", "."));
    if (!depth.trim() || !Number.isFinite(value)) {
      setDepthError("Isi kedalaman air dalam cm, mis. 36.");
      return;
    }
    setDepthError(null);
    onInject({ kind: "water_depth", depth_cm: value });
  };
  return (
    <form onSubmit={submit} className="space-y-1">
      <label htmlFor={`depth-${point.id}`} className="text-body">
        Kedalaman air (cm di bawah permukaan)
      </label>
      <div className="flex gap-2">
        <input
          id={`depth-${point.id}`}
          inputMode="decimal"
          autoComplete="off"
          value={depth}
          onChange={(e) => setDepth(e.target.value)}
          disabled={!enabled}
          aria-invalid={depthError ? true : undefined}
          aria-describedby={depthError ? `depth-${point.id}-error` : undefined}
          className="h-14 min-w-0 flex-1 rounded-md border border-input bg-card px-3.5 text-body-lg tabular transition-colors hover:border-primary disabled:opacity-50 focus-visible:border-primary focus-visible:outline-2 focus-visible:outline-offset-0 focus-visible:outline-ring lg:h-12"
        />
        <Button type="submit" className="h-14 px-6 text-body-lg lg:h-12" disabled={!enabled}>
          Kirim
        </Button>
      </div>
      {depthError && (
        <p id={`depth-${point.id}-error`} className="text-label">
          {depthError}
        </p>
      )}
    </form>
  );
}

function InjectLog({ entries, tz }: { entries: LogEntry[]; tz: string }) {
  return (
    <section aria-labelledby="inject-log-title" className="rounded-lg border border-border bg-card p-4">
      <h2 id="inject-log-title" className="text-heading">
        Hasil input tiruan
      </h2>
      {entries.length === 0 ? (
        <p className="mt-2 text-body text-muted-foreground">Belum ada input tiruan di sesi ini.</p>
      ) : (
        <ol data-testid="inject-log" className="mt-2 divide-y divide-border">
          {entries.map((e) => (
            <li key={e.id} data-testid="inject-log-row" className="flex flex-wrap gap-x-3 py-2 text-body tabular">
              <span className="text-muted-foreground">{fmtTime(e.at, tz, true)}</span>
              <span className="font-semibold">{e.result.readings.map((r) => r.monitoring_point_code).join(", ")}</span>
              <span>{e.result.readings.map(readingText).join(", ")}</span>
              <span className="text-muted-foreground">
                {e.result.device_uid} #{e.result.seq}
              </span>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}

const SCOPES: { value: EvaluateScope; label: string }[] = [
  { value: "daily", label: "Harian" },
  { value: "weekly", label: "Mingguan" },
  { value: "all", label: "Keduanya" },
];

type EvalEntry = { id: number; result: EvaluateResult };

/** W11: run the daily/weekly evaluation now (safe to repeat), with its own short result log. */
function EvaluateNow({ enabled, tz }: { enabled: boolean; tz: string }) {
  const { cooperative } = useSession();
  const queryClient = useQueryClient();
  const [scope, setScope] = useState<EvaluateScope>("all");
  const [entries, setEntries] = useState<EvalEntry[]>([]);
  const [note, setNote] = useState<string | null>(null);
  const run = useMutation({
    mutationFn: (s: EvaluateScope) =>
      unwrap(
        api.POST("/cooperatives/{cooperative_id}/demo/evaluate", {
          params: { path: { cooperative_id: cooperative.id } },
          body: { scope: s },
        }),
      ),
    onMutate: () => setNote(null),
    onSuccess: (result) => {
      setEntries((l) => [{ id: Date.now() + Math.random(), result }, ...l].slice(0, LOG_SIZE));
      void queryClient.invalidateQueries({ queryKey: ["overview"] });
      void queryClient.invalidateQueries({ queryKey: ["alerts"] });
      void queryClient.invalidateQueries({ queryKey: ["system-health"] });
    },
    onError: (e) => setNote(e instanceof ApiError && e.code === "demo_mode_off" ? "Mode peragaan sedang mati." : demoErrorText(e)),
  });

  return (
    <section data-testid="demo-evaluate" aria-labelledby="demo-evaluate-title" className="rounded-lg border border-border bg-card p-4">
      <h2 id="demo-evaluate-title" className="text-heading">
        Evaluasi sekarang
      </h2>
      <p className="mt-1 text-body text-muted-foreground">
        Menjalankan evaluasi peringatan seketika, tanpa menunggu jadwal. Aman diulang.
      </p>
      <div role="radiogroup" aria-label="Cakupan evaluasi" className="mt-3 flex flex-wrap gap-2">
        {SCOPES.map((o) => (
          <button
            key={o.value}
            type="button"
            role="radio"
            aria-checked={scope === o.value}
            disabled={!enabled || run.isPending}
            onClick={() => setScope(o.value)}
            className={cn(
              "h-14 flex-1 rounded-md border-2 px-4 text-body-lg font-semibold sm:flex-none lg:h-12",
              scope === o.value ? "border-foreground bg-muted" : "border-border bg-card",
            )}
          >
            {o.label}
          </button>
        ))}
      </div>
      <Button className={cn(BIG, "mt-3 lg:w-auto")} disabled={!enabled || run.isPending} onClick={() => run.mutate(scope)}>
        Jalankan evaluasi sekarang
      </Button>
      {note && (
        <p role="status" data-testid="evaluate-note" className="mt-3 text-body">
          {note}
        </p>
      )}
      {entries.length > 0 && (
        <ol data-testid="evaluate-log" className="mt-3 divide-y divide-border">
          {entries.map((e) => (
            <li key={e.id} data-testid="evaluate-log-row" className="flex flex-wrap gap-x-3 py-2 text-body tabular">
              <span className="text-muted-foreground">{fmtTime(e.result.evaluated_at, tz, true)}</span>
              <span>{evaluateText(e.result)}</span>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}

function ResetDemo({ enabled, tz, onDone }: { enabled: boolean; tz: string; onDone: () => void }) {
  const { cooperative } = useSession();
  const queryClient = useQueryClient();
  const [confirming, setConfirming] = useState(false);
  const [note, setNote] = useState<ReactNode>(null);
  const reset = useMutation({
    mutationFn: () =>
      unwrap(api.POST("/cooperatives/{cooperative_id}/demo/reset", { params: { path: { cooperative_id: cooperative.id } } })),
    onMutate: () => setNote(null),
    onSuccess: (r) => {
      setConfirming(false);
      onDone();
      setNote(`Peragaan sudah direset pukul ${fmtTime(r.reset_at, tz, true)}.`);
      // Everything on screen came from before the reset.
      void queryClient.invalidateQueries();
    },
    onError: (e) => setNote(demoErrorText(e)),
  });

  return (
    <section
      data-testid="demo-reset"
      aria-labelledby="demo-reset-title"
      className="mt-16 rounded-lg border border-border bg-card p-4 lg:mt-24"
    >
      <h2 id="demo-reset-title" className="text-heading">
        Reset peragaan
      </h2>
      <p className="mt-1 text-body text-muted-foreground">
        Mengembalikan data koperasi contoh ke awal peragaan: riwayat, peringatan, pesan, sensus, dan sumber titik.
      </p>
      {!confirming ? (
        <Button variant="secondary" className={cn(BIG, "mt-3 lg:w-auto")} disabled={!enabled || reset.isPending} onClick={() => setConfirming(true)}>
          Reset peragaan…
        </Button>
      ) : (
        <div data-testid="reset-confirm" className="mt-3 space-y-3 rounded-md border-2 border-foreground p-3">
          <p className="text-body font-semibold">Yakin? Semua yang dicatat selama peragaan ini akan hilang.</p>
          <div className="flex flex-col gap-2 sm:flex-row">
            <Button className={cn(BIG, "sm:w-auto")} disabled={!enabled || reset.isPending} onClick={() => reset.mutate()}>
              Ya, reset sekarang
            </Button>
            <Button variant="secondary" className={cn(BIG, "sm:w-auto")} disabled={reset.isPending} onClick={() => setConfirming(false)}>
              Batal
            </Button>
          </div>
        </div>
      )}
      {note && (
        <p role="status" className="mt-3 text-body">
          {note}
        </p>
      )}
    </section>
  );
}
