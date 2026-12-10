"use client";

import { AppShell } from "@/components/app-shell";
import { WithCooperative } from "@/components/with-cooperative";
import { useMonthlyReport } from "@/lib/api/queries";
import { fmtMonth, localDate } from "@/lib/format";

function MonthlySummary({ cooperativeId }: { cooperativeId: string }) {
  // Current month in the cooperative's zone; month picker comes with the real screen (W03+).
  const period = localDate(new Date().toISOString()).slice(0, 7);
  const { data, isPending, error } = useMonthlyReport(cooperativeId, period);
  if (isPending) return <p className="text-body text-muted-foreground">Memuat rekap…</p>;
  if (error) return <p className="text-body">Rekap belum bisa diambil.</p>;
  const s = data.summary;
  return (
    <section className="rounded-lg border border-border bg-card p-4">
      <h2 className="text-heading">Rekap bulanan PHT {fmtMonth(data.period)}</h2>
      <dl className="mt-3 grid grid-cols-[auto_1fr] gap-x-6 gap-y-1 text-body">
        <dt className="text-muted-foreground">Peringatan</dt>
        <dd className="tabular">
          {s.alerts_total} ({s.alerts_resolved} sudah ditindaklanjuti, {s.alerts_unresolved} belum)
        </dd>
        <dt className="text-muted-foreground">Tindakan tercatat</dt>
        <dd className="tabular">{s.actions_total}</dd>
        <dt className="text-muted-foreground">Sensus</dt>
        <dd className="tabular">{s.census_total}</dd>
        <dt className="text-muted-foreground">Kumbang tertangkap</dt>
        <dd className="tabular">{s.catch_total} ekor</dd>
      </dl>
    </section>
  );
}

export default function MonthlyReportPage() {
  return (
    <AppShell title="Rekap">
      <WithCooperative>{(id) => <MonthlySummary cooperativeId={id} />}</WithCooperative>
    </AppShell>
  );
}
