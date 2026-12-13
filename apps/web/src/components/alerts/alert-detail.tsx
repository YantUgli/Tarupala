import { ChevronDown } from "lucide-react";
import type { ReactNode } from "react";
import { AboveThresholdBadge, LevelBadge } from "@/components/home/badges";
import { LatestMessage } from "@/components/home/latest-message";
import { SimBadge } from "@/components/sim-badge";
import {
  ACTION_TYPE_WORD,
  alertMetric,
  alertText,
  alertTodo,
  evidencePoints,
  metricSentence,
  peatReadings,
  STATUS_WORD,
  type AlertDetail,
  type AlertMetric,
} from "@/lib/alerts";
import type { Overview, Schemas } from "@/lib/api/client";
import { fmtDate, fmtNum, fmtRaw, fmtTime, fmtWeekdayDateTime, localDate } from "@/lib/format";
import { useAlertActions } from "@/lib/api/queries";
import { useSession } from "@/lib/session/context";
import { cn } from "@/lib/utils";
import { CloseAlertForm } from "./close-form";
import { FollowUpBar } from "./follow-up-bar";

type Point = Overview["points"][number];
type Role = Schemas["Role"];

/**
 * A fold of L-A2. Phone: a native <details> (closed, one tap, no extra JS). Desktop: always
 * open with a plain heading (D04 L-A2 (c), D06 layar 2 "semua lipatan terbuka").
 */
function Fold({ title, open, testId, children }: { title: string; open: boolean; testId: string; children: ReactNode }) {
  if (open) {
    return (
      <section data-testid={testId} aria-label={title}>
        <h3 className="mb-2 text-heading">{title}</h3>
        {children}
      </section>
    );
  }
  return (
    <details data-testid={testId} className="group rounded-lg border border-border bg-card">
      <summary className="flex min-h-14 cursor-pointer list-none items-center justify-between gap-3 px-4 text-body-lg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring [&::-webkit-details-marker]:hidden">
        {title}
        <ChevronDown aria-hidden className="size-6 shrink-0 text-muted-foreground group-open:rotate-180" />
      </summary>
      <div className="px-4 pb-4">{children}</div>
    </details>
  );
}

/** Neutral bar: fill up to the value, a tick at the limit (D06 "Kenapa muncul?"). */
function LimitBar({ value, limit }: { value: number; limit: number }) {
  const max = Math.max(value, limit) * 1.25 || 1;
  const ratio = Math.min(1, Math.max(0, limit / max));
  const pct = (x: number) => `${Math.min(100, Math.max(0, (x / max) * 100))}%`;
  const nearRight = ratio >= 0.78;
  const nearLeft = ratio <= 0.18;
  return (
    <div className="mt-3.5" aria-hidden>
      <div className="relative h-3 rounded-full bg-border">
        <div className="h-3 rounded-full bg-foreground" style={{ width: pct(value) }} />
        <div className="absolute -top-1.5 h-6 w-[3px] -translate-x-1/2 rounded-full bg-foreground" style={{ left: pct(limit) }} />
      </div>
      <div className="relative h-6">
        <span
          className={
            nearRight
              ? "absolute top-1.5 right-0 text-label font-bold whitespace-nowrap tabular"
              : nearLeft
                ? "absolute top-1.5 left-0 text-label font-bold whitespace-nowrap tabular"
                : "absolute top-1.5 -translate-x-1/2 text-label font-bold whitespace-nowrap tabular"
          }
          style={nearRight || nearLeft ? undefined : { left: pct(limit) }}
        >
          batas {fmtNum(limit)}
        </span>
      </div>
    </div>
  );
}

function WhyBox({
  alert,
  metric,
  boxed,
  timeZone,
}: {
  alert: AlertDetail;
  metric: AlertMetric | null;
  boxed: boolean;
  timeZone: string;
}) {
  const sentence = metricSentence(alert.type, alert.evidence);
  const readings = alert.type === "peat_water_low" ? peatReadings(alert.evidence) : [];
  return (
    <section
      data-testid="alert-why"
      aria-label="Kenapa muncul?"
      className={cn("rounded-lg px-4 py-4", boxed ? "bg-muted" : "border border-border bg-card")}
    >
      <h3 className="text-body-lg text-muted-foreground">Kenapa muncul?</h3>
      {metric ? (
        <>
          <p className="mt-1 leading-none">
            <span data-testid="alert-metric" className="text-metric tabular">
              {metric.text}
            </span>{" "}
            <span className="text-body text-muted-foreground">{metric.unit}</span>
            {metric.limit !== null && <span className="sr-only">, batas {fmtNum(metric.limit)}</span>}
          </p>
          {metric.limit !== null && <LimitBar value={metric.value} limit={metric.limit} />}
        </>
      ) : (
        <p className="mt-1 text-body">{alert.title}</p>
      )}
      {sentence && <p className="mt-2 text-body">{sentence}</p>}
      {readings.length > 0 && (
        <ul data-testid="peat-readings" aria-label="Bacaan" className="mt-2 space-y-0.5 text-body">
          {readings.map((r) => (
            <li key={r.measured_at} className="tabular">
              {fmtTime(r.measured_at, timeZone, true)} · {fmtNum(r.depth_cm)} cm
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

/** "Saat dibuat 10,3 · terakhir 10,3 · angka asli sistem 10,25" + "dipicu N kali". */
function Compare({ alert, timeZone }: { alert: AlertDetail; timeZone: string }) {
  const first = alertMetric(alert.type, alert.evidence);
  const latest = alertMetric(alert.type, alert.latest_evidence);
  return (
    <div data-testid="alert-compare" className="space-y-1 text-body">
      {first && (
        <p>
          Saat dibuat {first.text}
          {latest && <> · terakhir {latest.text}</>} · angka asli sistem {fmtRaw((latest ?? first).value)}
        </p>
      )}
      <p>Dipicu {alert.trigger_count} kali · terakhir dipicu {fmtTime(alert.last_triggered_at, timeZone)}</p>
      {alert.escalated_at && <p>Naik tingkat {fmtTime(alert.escalated_at, timeZone)}</p>}
    </div>
  );
}

/** evidence.points[]: S1 13 fisik (di atas batas), S2–S4 simulasi. */
function TrapTable({ alert }: { alert: AlertDetail }) {
  const points = evidencePoints(alert.evidence);
  const limit = alertMetric(alert.type, alert.evidence)?.limit ?? null;
  return (
    <table data-testid="trap-table" className="w-full text-left text-body">
      <thead>
        <tr className="border-b border-border text-label text-muted-foreground">
          <th scope="col" className="h-8 pr-3 font-medium">Titik</th>
          <th scope="col" className="h-8 pr-3 font-medium">Angka</th>
          <th scope="col" className="h-8 font-medium">Keterangan</th>
        </tr>
      </thead>
      <tbody>
        {points.map((p) => (
          <tr key={p.code} data-testid={`trap-${p.code}`} className="h-11 border-b border-border last:border-b-0">
            <td className="pr-3 whitespace-nowrap">
              {p.code}
              {p.block && ` · ${p.block}`}
            </td>
            <td className="pr-3 whitespace-nowrap tabular">{p.catch} ekor</td>
            <td>
              <span className="flex flex-wrap items-center gap-1.5 py-1">
                {limit !== null && p.catch > limit && <AboveThresholdBadge />}
                {p.simulated ? <SimBadge /> : <span className="text-label text-muted-foreground">fisik</span>}
              </span>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function Messages({ alert, timeZone }: { alert: AlertDetail; timeZone: string }) {
  if (!alert.notifications.length) return <p className="text-body text-muted-foreground">Belum ada pesan untuk peringatan ini.</p>;
  return (
    <div className="space-y-4">
      {alert.notifications.map((n) => (
        <LatestMessage key={n.id} message={n} timeZone={timeZone} />
      ))}
    </div>
  );
}

function Actions({ alert, timeZone }: { alert: AlertDetail; timeZone: string }) {
  const { cooperative } = useSession();
  // getAlert carries actions[]; the per-block list (listActions, filtered here) covers an API
  // that does not fill it, and shows a new action at once. Same id twice counts once.
  const listed = useAlertActions(cooperative.id, alert.id, alert.block_id);
  const byId = new Map([...alert.actions, ...(listed.data ?? [])].map((a) => [a.id, a]));
  const actions = [...byId.values()].sort((a, b) => b.performed_at.localeCompare(a.performed_at));
  if (!actions.length) return <p className="text-body text-muted-foreground">Belum ada tindakan yang dicatat.</p>;
  return (
    <ul className="space-y-3">
      {actions.map((a) => (
        <li key={a.id} data-testid="alert-action" className="rounded-md bg-muted px-3.5 py-2.5">
          <p className="text-body-lg">
            {ACTION_TYPE_WORD[a.action_type]}
            {a.quantity !== null && (
              <span className="font-medium">
                {" "}
                · {fmtNum(a.quantity)}
                {a.unit ? ` ${a.unit}` : ""}
              </span>
            )}
          </p>
          <p className="text-body">{a.description}</p>
          <p className="text-label text-muted-foreground">
            {fmtDate(localDate(a.performed_at, timeZone))} · {a.performed_by.name}
            {a.block_code ? ` · blok ${a.block_code}` : ""}
          </p>
        </li>
      ))}
    </ul>
  );
}

/** Who is handling or closed it (acknowledged_*, resolved_*, resolution_note). */
function StatusNote({ alert, timeZone }: { alert: AlertDetail; timeZone: string }) {
  if (alert.status === "resolved" && alert.resolved_at) {
    return (
      <div data-testid="alert-resolution" className="rounded-lg border border-border bg-card px-4 py-3">
        <p className="text-body-lg">
          Selesai {fmtWeekdayDateTime(alert.resolved_at, timeZone)}, {alert.resolved_by ? `oleh ${alert.resolved_by.name}` : "ditutup otomatis oleh sistem"}
        </p>
        {alert.resolution_note && <p className="mt-1 text-body">{alert.resolution_note}</p>}
      </div>
    );
  }
  if (alert.status === "acknowledged" && alert.acknowledged_at) {
    return (
      <p className="text-body">
        Sedang ditangani sejak {fmtTime(alert.acknowledged_at, timeZone)}
        {alert.acknowledged_by ? ` oleh ${alert.acknowledged_by.name}` : ""}.
      </p>
    );
  }
  return null;
}

/**
 * L-A2 Rincian peringatan. Phone: one column with folds. Desktop (`wide`): two columns, every
 * fold open (D06 layar 2). Field officers never get the "Pesan yang dikirim" part (K46).
 * Yellow/red appear only in the level badge.
 */
export function AlertDetailView({
  alert,
  points,
  timeZone,
  role,
  wide,
  headingLevel = 1,
  qs = "",
  closing = false,
  onCloseDone,
  onCloseCancel,
}: {
  alert: AlertDetail;
  points: readonly Point[];
  timeZone: string;
  role: Role;
  wide: boolean;
  headingLevel?: 1 | 2;
  /** The list's ?tab=…&tingkat=… query, kept on the links to the close screen. */
  qs?: string;
  /** Desktop: the close form is open inside the panel (L-A3). */
  closing?: boolean;
  onCloseDone?: () => void;
  onCloseCancel?: () => void;
}) {
  const { title } = alertText(alert, points);
  const todo = alertTodo(alert, points);
  const metric = alertMetric(alert.type, alert.evidence);
  const hasTraps = evidencePoints(alert.evidence).length > 0;
  const showMessages = role !== "field_officer";
  const Heading = headingLevel === 1 ? "h1" : "h2";
  const followUp = closing ? (
    <section data-testid="close-panel" aria-label="Tutup peringatan" className="border-t border-border pt-4">
      <h3 className="mb-4 text-title-mobile">Tutup peringatan</h3>
      <CloseAlertForm alert={alert} onDone={onCloseDone ?? (() => {})} onCancel={onCloseCancel ?? (() => {})} />
    </section>
  ) : (
    <FollowUpBar alert={alert} role={role} qs={qs} />
  );
  const meta = `Dibuka ${fmtWeekdayDateTime(alert.opened_at, timeZone)} · ${STATUS_WORD[alert.status]} · dipicu ${alert.trigger_count} kali`;

  const todoBox = todo && (
    <section data-testid="alert-todo" aria-label="Yang harus dilakukan" className="rounded-lg bg-primary-subtle px-4 py-4 text-primary">
      <h3 className="text-label">Yang harus dilakukan</h3>
      <p className="mt-1 text-heading">{todo}</p>
    </section>
  );
  const traps = hasTraps && (
    <Fold title="Angka per perangkap" open={wide} testId="fold-traps">
      <TrapTable alert={alert} />
    </Fold>
  );
  const compare = (
    <Fold title="Angka saat dibuat dan terakhir" open={wide} testId="fold-compare">
      <Compare alert={alert} timeZone={timeZone} />
    </Fold>
  );
  const messages = showMessages && (
    <Fold title="Pesan yang dikirim" open={wide} testId="fold-messages">
      <Messages alert={alert} timeZone={timeZone} />
    </Fold>
  );
  const actions = (
    <Fold title="Tindakan yang dicatat" open={wide} testId="fold-actions">
      <Actions alert={alert} timeZone={timeZone} />
    </Fold>
  );

  return (
    <article data-testid="alert-detail" data-level={alert.level} className="space-y-4">
      <header className={cn(wide && "flex flex-wrap items-start justify-between gap-x-6 gap-y-2")}>
        <div className="flex flex-wrap items-center gap-2">
          <LevelBadge level={alert.level} />
          {alert.involves_simulated && <SimBadge />}
        </div>
        {wide && (
          <p data-testid="alert-meta" className="text-label text-muted-foreground">
            {meta}
          </p>
        )}
        <Heading className={cn("mt-3 text-title-mobile leading-tight lg:text-title", wide && "basis-full")}>{title}</Heading>
        {!wide && (
          <p data-testid="alert-meta" className="mt-1 text-label text-muted-foreground">
            {meta}
          </p>
        )}
      </header>

      {wide ? (
        <div className="grid grid-cols-2 gap-5">
          <div className="min-w-0 space-y-4">
            {todoBox}
            <WhyBox alert={alert} metric={metric} boxed timeZone={timeZone} />
            <StatusNote alert={alert} timeZone={timeZone} />
            {compare}
            {actions}
          </div>
          <div className="min-w-0 space-y-5">
            {traps}
            {messages}
          </div>
          <div className="col-span-2">{followUp}</div>
        </div>
      ) : (
        <>
          {todoBox}
          <WhyBox alert={alert} metric={metric} boxed={false} timeZone={timeZone} />
          <StatusNote alert={alert} timeZone={timeZone} />
          <div className="space-y-2">
            {traps}
            {compare}
            {messages}
            {actions}
          </div>
          {followUp}
        </>
      )}
    </article>
  );
}
