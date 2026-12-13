"use client";

import { ChevronLeft, ChevronRight, FileDown, Printer } from "lucide-react";
import { useState, type ReactNode } from "react";
import { LevelBadge } from "@/components/home/badges";
import { TarupalaEmblem } from "@/components/shell/logo";
import { SimBadge } from "@/components/sim-badge";
import { PageSkeleton } from "@/components/states/skeleton";
import { Button, buttonVariants } from "@/components/ui/button";
import { ACTION_TYPE_WORD, alertText, sortAlerts } from "@/lib/alerts";
import { useGenerateReportPdf, useMonthlyReport, useOverview, useReportFiles } from "@/lib/api/queries";
import { fmtDate, fmtDateTime, fmtDec, fmtIsoWeek, fmtMonth, fmtNum, localDate } from "@/lib/format";
import {
  catchInvolvesSimulated,
  currentPeriod,
  followUpWord,
  shiftPeriod,
  usePrinting,
  type MonthlyReport,
  type ReportAlert,
} from "@/lib/report";
import { useSession } from "@/lib/session/context";
import { DESKTOP_QUERY, useMediaQuery } from "@/lib/use-media-query";
import { cn } from "@/lib/utils";

type Action = MonthlyReport["actions"][number];
type Survey = MonthlyReport["census_surveys"][number];

const shortTitle = (a: ReportAlert) => alertText(a, []).title;

/**
 * L-R1 Rekap bulanan + L-R2 versi cetak (same page, @media print). Phone: month, 3 numbers,
 * "N dari M sudah ditutup", "Belum ditutup", the rest in folds. Desktop and print: everything
 * as tables (RR7). Printing hides the app shell (print:hidden) and shows the letterhead.
 */
export function ReportScreen() {
  const { me, cooperative } = useSession();
  const overview = useOverview(cooperative.id);
  const tz = overview.data?.cooperative.timezone ?? cooperative.timezone;
  // "This month" in the cooperative's zone, by the server clock once the overview is in.
  const thisMonth = currentPeriod(overview.data?.server_time ?? new Date().toISOString(), tz);
  const [chosen, setChosen] = useState<string | null>(null);
  const period = chosen ?? thisMonth;
  const report = useMonthlyReport(cooperative.id, period);
  const desktop = useMediaQuery(DESKTOP_QUERY);
  const printing = usePrinting();
  const full = desktop || printing;

  return (
    <article data-testid="report" className="mx-auto max-w-5xl print:max-w-none">
      <div className="flex flex-wrap items-center justify-between gap-3 print:hidden">
        <h1 className="text-title-mobile lg:text-title">Rekap bulanan</h1>
        <Button variant="secondary" onClick={() => window.print()} disabled={!report.data} data-testid="print-button">
          <Printer aria-hidden />
          Cetak
        </Button>
      </div>

      <PdfControls cooperativeId={cooperative.id} period={period} timeZone={tz} role={me.user.role} />

      <nav aria-label="Pilih bulan" className="mt-4 inline-flex items-center gap-1 rounded-lg border border-border bg-card p-1 print:hidden">
        <Button variant="ghost" size="icon" aria-label="Bulan sebelumnya" onClick={() => setChosen(shiftPeriod(period, -1))}>
          <ChevronLeft aria-hidden className="size-6" />
        </Button>
        <p data-testid="report-month" aria-live="polite" className="min-w-[160px] px-2 text-center text-body-lg font-bold lg:text-heading">
          {fmtMonth(period)}
        </p>
        <Button
          variant="ghost"
          size="icon"
          aria-label="Bulan berikutnya"
          disabled={period >= thisMonth}
          onClick={() => setChosen(shiftPeriod(period, 1))}
        >
          <ChevronRight aria-hidden className="size-6" />
        </Button>
      </nav>

      {report.isPending ? (
        <PageSkeleton label="Memuat rekap…" />
      ) : !report.data ? (
        <p className="mt-4 text-body">Rekap {fmtMonth(period)} belum bisa diambil. Coba lagi sebentar.</p>
      ) : (
        <ReportBody report={report.data} tz={tz} full={full} />
      )}
    </article>
  );
}

/**
 * L-R1 "Unduh PDF" (W09): when the server already has the month's PDF, a plain link to its
 * download_url (the session cookie goes along) with who made it and when; otherwise "Buat PDF",
 * then the link. Not for field officers (x-roles), who never open this screen anyway.
 */
function PdfControls({ cooperativeId, period, timeZone, role }: { cooperativeId: string; period: string; timeZone: string; role: string }) {
  const allowed = role !== "field_officer";
  const files = useReportFiles(cooperativeId, allowed);
  const generate = useGenerateReportPdf(cooperativeId, period);
  if (!allowed) return null;
  const file = files.data?.items.find((f) => f.period === period);
  const button = (label: string, testId: string) => (
    <Button variant="secondary" onClick={() => generate.mutate()} disabled={generate.isPending} data-testid={testId}>
      <FileDown aria-hidden />
      {generate.isPending ? "Membuat PDF…" : label}
    </Button>
  );
  const failed = generate.isError && (
    <p role="alert" className="text-body">
      PDF belum bisa dibuat. Coba lagi sebentar.
    </p>
  );
  return (
    <div data-testid="pdf-controls" className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 print:hidden">
      {file ? (
        <>
          <a href={file.download_url} download={`rekap-${period}.pdf`} className={buttonVariants({ variant: "secondary" })} data-testid="pdf-download">
            <FileDown aria-hidden />
            Unduh PDF
          </a>
          {button("Buat ulang PDF", "pdf-regenerate")}
          <p data-testid="pdf-made" className="text-label text-muted-foreground">
            Dibuat {fmtDateTime(file.generated_at, timeZone)} ({file.generated_by ? `oleh ${file.generated_by.name}` : "otomatis"})
          </p>
          {failed}
        </>
      ) : files.isPending ? null : files.isError ? (
        <p className="text-body text-muted-foreground">Daftar PDF belum bisa diambil.</p>
      ) : (
        <>
          {button("Buat PDF", "pdf-generate")}
          {failed}
        </>
      )}
    </div>
  );
}

function ReportBody({ report, tz, full }: { report: MonthlyReport; tz: string; full: boolean }) {
  const s = report.summary;
  const open = sortAlerts(report.alerts.filter((a) => a.follow_up === "unresolved")) as ReportAlert[];
  return (
    <>
      <Letterhead report={report} tz={tz} />
      <section aria-label="Ringkasan" className="mt-4 space-y-3 print:mt-6">
        <div className="grid grid-cols-3 gap-2 lg:gap-4">
          <Count n={s.alerts_total} word="peringatan" testId="count-alerts" />
          <Count n={s.actions_total} word="tindakan" testId="count-actions" />
          <Count n={s.census_total} word="sensus" testId="count-census" />
        </div>
        <ClosedBar resolved={s.alerts_resolved} total={s.alerts_total} />
      </section>

      <section aria-labelledby="open-title" className="mt-6">
        <h2 id="open-title" className="text-heading">
          Belum ditutup
        </h2>
        {open.length === 0 ? (
          <p className="mt-2 text-body text-muted-foreground">Semua peringatan bulan ini sudah ditutup.</p>
        ) : (
          <ul data-testid="open-alerts" className="mt-2 divide-y divide-border rounded-lg border border-border bg-card">
            {open.map((a) => (
              <li key={a.id} data-testid="open-alert" className="flex items-start gap-3 px-4 py-3">
                <div className="flex shrink-0 flex-col items-start gap-1">
                  <LevelBadge level={a.level} />
                  {a.involves_simulated && <SimBadge />}
                </div>
                <div className="min-w-0">
                  <p className="text-body-lg font-semibold">{shortTitle(a)}</p>
                  <p className="text-label text-muted-foreground">
                    Dibuka {fmtDate(localDate(a.opened_at, tz))} · belum ditindaklanjuti
                  </p>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      {full ? <FullTables report={report} tz={tz} /> : <Folds report={report} tz={tz} />}
    </>
  );
}

/** Print-only letterhead (L-R2): official monochrome SVG Tarupala emblem + wordmark (crisp in B&W print). */
function Letterhead({ report, tz }: { report: MonthlyReport; tz: string }) {
  const c = report.cooperative;
  return (
    <header data-testid="print-letterhead" className="hidden border-b-2 border-foreground pb-3.5 print:block">
      <div className="flex items-center gap-2.5">
        <TarupalaEmblem variant="mono" className="size-9 text-foreground" />
        <p className="text-heading font-bold tracking-tight">Tarupala</p>
      </div>
      <p className="mt-2.5 text-title">Rekap bulanan PHT {fmtMonth(report.period)}</p>
      <p className="text-body">
        {c.name} · {c.district}, {c.province} · {fmtNum(c.total_area_ha)} ha
      </p>
      <p className="mt-0.5 text-label text-muted-foreground tabular">Dibuat {fmtDateTime(report.generated_at, tz)}</p>
    </header>
  );
}

function Count({ n, word, testId }: { n: number; word: string; testId: string }) {
  return (
    <div data-testid={testId} className="rounded-lg border border-border bg-card px-3 py-3 lg:px-5 lg:py-4">
      <p className="text-metric leading-none font-bold tabular">{n}</p>
      <p className="mt-1 text-body text-muted-foreground">{word}</p>
    </div>
  );
}

/** "1 dari 4 peringatan sudah ditutup" + one segment per alert (filled = closed), neutral. */
function ClosedBar({ resolved, total }: { resolved: number; total: number }) {
  return (
    <div className="rounded-lg border border-border bg-card px-4 py-3">
      <p data-testid="closed-line" className="text-body-lg font-semibold">
        {total === 0 ? "Tidak ada peringatan Kuning atau Merah bulan ini" : `${resolved} dari ${total} peringatan sudah ditutup`}
      </p>
      {total > 0 && (
        <div aria-hidden className="mt-2 flex gap-1.5">
          {Array.from({ length: total }, (_, i) => (
            <span
              key={i}
              className={cn("h-2.5 flex-1 rounded-full border border-primary", i < resolved ? "bg-primary" : "bg-muted")}
            />
          ))}
        </div>
      )}
    </div>
  );
}

function catchLine(r: MonthlyReport) {
  return (
    <>
      <span className="tabular">{fmtNum(r.summary.catch_total)} ekor</span> kumbang tertangkap
      {catchInvolvesSimulated(r) && <SimBadge className="ml-2 align-middle" />}
    </>
  );
}

function rainLine(r: MonthlyReport) {
  return r.summary.rain_total_mm === null ? (
    "Tidak ada data hujan"
  ) : (
    <>
      <span className="tabular">{fmtDec(r.summary.rain_total_mm)} mm</span> hujan
    </>
  );
}

function Fold({ title, children, testId }: { title: string; children: ReactNode; testId: string }) {
  return (
    <details data-testid={testId} className="group rounded-lg border border-border bg-card">
      <summary className="flex min-h-12 cursor-pointer items-center justify-between gap-2 px-4 py-3 text-body-lg font-semibold">
        {title}
        <ChevronRight aria-hidden className="size-5 shrink-0 transition-transform group-open:rotate-90" />
      </summary>
      <div className="border-t border-border px-4 py-3">{children}</div>
    </details>
  );
}

/** Phone: section (b) behind folds (RR2), same data as the desktop tables (RR1). */
function Folds({ report, tz }: { report: MonthlyReport; tz: string }) {
  return (
    <div className="mt-6 space-y-2">
      <Fold title="Angka lain bulan ini" testId="fold-numbers">
        <ul className="space-y-1 text-body">
          <li data-testid="catch-total">{catchLine(report)}</li>
          <li data-testid="rain-total">{rainLine(report)}</li>
        </ul>
      </Fold>
      <Fold title={`Peringatan bulan ini (${report.alerts.length})`} testId="fold-alerts">
        {report.alerts.length === 0 ? (
          <p className="text-body text-muted-foreground">Tidak ada.</p>
        ) : (
          <ul className="divide-y divide-border">
            {report.alerts.map((a) => (
              <li key={a.id} className="space-y-1 py-2">
                <div className="flex flex-wrap items-center gap-2">
                  <LevelBadge level={a.level} />
                  {a.involves_simulated && <SimBadge />}
                </div>
                <p className="text-body font-semibold">{a.title}</p>
                <p className="text-label text-muted-foreground">
                  Dibuka {fmtDateTime(a.opened_at, tz)} · {followUpWord(a)}
                </p>
                {a.resolution_note && <p className="text-body">Catatan: {a.resolution_note}</p>}
              </li>
            ))}
          </ul>
        )}
      </Fold>
      <Fold title={`Tindakan (${report.actions.length})`} testId="fold-actions">
        {report.actions.length === 0 ? (
          <p className="text-body text-muted-foreground">Tidak ada.</p>
        ) : (
          <ul className="divide-y divide-border">
            {report.actions.map((a) => (
              <li key={a.id} className="space-y-0.5 py-2 text-body">
                <p className="font-semibold">{ACTION_TYPE_WORD[a.action_type]}</p>
                <p>{actionAmount(a)}</p>
                <p className="text-label text-muted-foreground">
                  {[fmtDateTime(a.performed_at, tz), a.block_code && `blok ${a.block_code}`, a.performed_by.name].filter(Boolean).join(" · ")}
                </p>
              </li>
            ))}
          </ul>
        )}
      </Fold>
      <Fold title={`Sensus (${report.census_surveys.length})`} testId="fold-census">
        {report.census_surveys.length === 0 ? (
          <p className="text-body text-muted-foreground">Tidak ada.</p>
        ) : (
          <ul className="divide-y divide-border">
            {report.census_surveys.map((c) => (
              <li key={c.id} className="space-y-0.5 py-2 text-body">
                <p className="font-semibold">
                  Blok {c.block_code}, {fmtDate(c.surveyed_at)}
                </p>
                <p>{surveyLine(c)}</p>
                <p className="text-label text-muted-foreground">{c.surveyor.name}</p>
              </li>
            ))}
          </ul>
        )}
      </Fold>
    </div>
  );
}

function actionAmount(a: Action): string {
  const amount = a.quantity !== null && a.quantity !== undefined ? `${fmtNum(a.quantity)}${a.unit ? ` ${a.unit}` : ""}` : null;
  return [amount, a.description].filter(Boolean).join(" · ") || "—";
}

function surveyLine(c: Survey): string {
  return `${fmtDec(c.attacked_palms_per_ha)} pokok terserang per ha (${c.palms_attacked} dari ${c.palms_observed} pokok, ${fmtNum(c.area_observed_ha)} ha)`;
}

const TH = "px-3 py-2 text-left align-bottom font-semibold";
const TD = "px-3 py-2 align-top";

function Table({ title, testId, children, empty }: { title: string; testId: string; children: ReactNode; empty: boolean }) {
  return (
    <section aria-label={title} className="mt-8 print:mt-6">
      <h2 className="mb-2 text-heading">{title}</h2>
      {empty ? (
        <p className="text-body text-muted-foreground">Tidak ada.</p>
      ) : (
        <div className="overflow-x-auto rounded-lg border border-border bg-card print:overflow-visible">
          <table data-testid={testId} className="w-full text-body">
            {children}
          </table>
        </div>
      )}
    </section>
  );
}

/** Desktop and print: everything at once, as tables (RR7, L-R2). */
function FullTables({ report, tz }: { report: MonthlyReport; tz: string }) {
  const w = report.catch_weekly;
  return (
    <>
      <section aria-label="Angka lain bulan ini" className="mt-8 grid gap-4 sm:grid-cols-2 print:mt-6">
        <p data-testid="catch-total" className="rounded-lg border border-border bg-card px-4 py-3 text-body-lg">
          {catchLine(report)}
        </p>
        <p data-testid="rain-total" className="rounded-lg border border-border bg-card px-4 py-3 text-body-lg">
          {rainLine(report)}
        </p>
      </section>

      <Table title="Peringatan" testId="table-alerts" empty={report.alerts.length === 0}>
        <thead className="border-b border-border text-label text-muted-foreground">
          <tr>
            <th className={TH}>Tingkat</th>
            <th className={TH}>Peringatan</th>
            <th className={TH}>Dibuka</th>
            <th className={TH}>Tindak lanjut</th>
            <th className={TH}>Catatan penutupan</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {report.alerts.map((a) => (
            <tr key={a.id} data-testid="report-alert-row">
              <td className={TD}>
                <div className="flex flex-col items-start gap-1">
                  <LevelBadge level={a.level} />
                  {a.involves_simulated && <SimBadge />}
                </div>
              </td>
              <td className={TD}>{a.title}</td>
              <td className={cn(TD, "whitespace-nowrap tabular")}>{fmtDateTime(a.opened_at, tz)}</td>
              <td className={cn(TD, a.follow_up === "unresolved" && "font-semibold")}>{followUpWord(a)}</td>
              <td className={TD}>{a.resolution_note ?? "—"}</td>
            </tr>
          ))}
        </tbody>
      </Table>

      <Table title="Tindakan" testId="table-actions" empty={report.actions.length === 0}>
        <thead className="border-b border-border text-label text-muted-foreground">
          <tr>
            <th className={TH}>Tanggal</th>
            <th className={TH}>Jenis</th>
            <th className={TH}>Blok</th>
            <th className={TH}>Jumlah dan keterangan</th>
            <th className={TH}>Oleh</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {report.actions.map((a) => (
            <tr key={a.id}>
              <td className={cn(TD, "whitespace-nowrap tabular")}>{fmtDateTime(a.performed_at, tz)}</td>
              <td className={TD}>{ACTION_TYPE_WORD[a.action_type]}</td>
              <td className={TD}>{a.block_code ?? "—"}</td>
              <td className={TD}>{actionAmount(a)}</td>
              <td className={TD}>{a.performed_by.name}</td>
            </tr>
          ))}
        </tbody>
      </Table>

      <Table title="Sensus" testId="table-census" empty={report.census_surveys.length === 0}>
        <thead className="border-b border-border text-label text-muted-foreground">
          <tr>
            <th className={TH}>Tanggal</th>
            <th className={TH}>Blok</th>
            <th className={TH}>Pokok diamati</th>
            <th className={TH}>Pokok terserang</th>
            <th className={TH}>Luas</th>
            <th className={TH}>Terserang per ha</th>
            <th className={TH}>Petugas</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {report.census_surveys.map((c) => (
            <tr key={c.id} className="tabular">
              <td className={cn(TD, "whitespace-nowrap")}>{fmtDate(c.surveyed_at)}</td>
              <td className={TD}>{c.block_code}</td>
              <td className={TD}>{c.palms_observed}</td>
              <td className={TD}>{c.palms_attacked}</td>
              <td className={TD}>{fmtNum(c.area_observed_ha)} ha</td>
              <td className={TD}>{fmtDec(c.attacked_palms_per_ha)}</td>
              <td className={TD}>{c.surveyor.name}</td>
            </tr>
          ))}
        </tbody>
      </Table>

      <Table title="Tangkapan per minggu (ekor per perangkap)" testId="table-weekly" empty={w.weeks.length === 0}>
        <thead className="border-b border-border text-label text-muted-foreground">
          <tr>
            <th className={TH}>Minggu</th>
            <th className={TH}>Rata-rata (batas {fmtNum(w.threshold)})</th>
            {w.sentinels.map((s) => (
              <th key={s.monitoring_point_id} className={TH}>
                {s.code} <span className="font-normal">{s.is_simulated ? "simulasi" : "fisik"}</span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-border tabular">
          {w.weeks.map((week, i) => (
            <tr key={week}>
              <td className={cn(TD, "whitespace-nowrap")}>{fmtIsoWeek(week)}</td>
              <td className={cn(TD, "font-semibold")}>{w.average[i] === null ? "—" : fmtDec(w.average[i]!)}</td>
              {w.sentinels.map((s) => (
                <td key={s.monitoring_point_id} className={TD}>
                  {s.values[i] ?? "—"}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </Table>
    </>
  );
}
