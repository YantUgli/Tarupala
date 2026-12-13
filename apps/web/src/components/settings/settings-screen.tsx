"use client";

import { PageSkeleton } from "@/components/states/skeleton";
import { useSettings } from "@/lib/api/queries";
import { fmtInterval } from "@/lib/demo";
import { fmtNum } from "@/lib/format";
import { useSession } from "@/lib/session/context";
import type { Schemas } from "@/lib/api/client";

type Settings = Schemas["Settings"];

/** The three main limits as plain sentences (D04 L-S1 a). "batas", never "ambang" (D03). */
export function limitSentences(s: Settings) {
  return [
    {
      id: "catch",
      title: "Tangkapan kumbang",
      text: `Kuning bila rata-rata tangkapan lebih dari ${fmtNum(s.catch_yellow_per_trap_week)} ekor per perangkap per minggu.`,
    },
    {
      id: "census",
      title: "Sensus",
      text: `Merah bila pokok terserang ${fmtNum(s.census_red_palms_per_ha)} per hektare atau lebih, atau pelepah rusak ${fmtNum(s.census_red_frond_pct)}% atau lebih.`,
    },
    {
      id: "peat",
      title: "Air gambut",
      text: `Batasnya ${fmtNum(s.peat_max_depth_cm)} cm. Kuning bila ${s.peat_confirm_readings} bacaan berturut-turut sudah mencapai ${fmtNum(
        s.peat_max_depth_cm - s.peat_warning_margin_cm,
      )} cm (margin ${fmtNum(s.peat_warning_margin_cm)} cm) atau lebih dalam; Merah bila semuanya lebih dalam dari ${fmtNum(s.peat_max_depth_cm)} cm.`,
    },
  ];
}

/** The other parameters as label–value rows (D04 L-S1 b). */
export function otherRows(s: Settings): { label: string; value: string }[] {
  return [
    {
      label: "Tren naik",
      value: `${s.catch_rising_weeks} minggu berturut-turut, naik minimal ${fmtNum(s.catch_rising_min_growth_pct)}%, rata-rata minimal ${fmtNum(s.catch_rising_min_avg)} ekor`,
    },
    { label: "Jeda sensus", value: `${s.census_interval_days} hari` },
    { label: "Feromon", value: `ganti tiap ${s.pheromone_interval_weeks} minggu (pengingat ${s.pheromone_lead_days} hari sebelumnya)` },
    {
      label: "Perangkat dianggap offline",
      value: `bila diam lebih dari ${fmtNum(s.device_offline_factor)}× interval kirim, minimal ${s.device_offline_min_s} detik`,
    },
    { label: "Mode peragaan", value: s.demo_mode ? "Nyala" : "Mati" },
    { label: "Interval kirim perangkat", value: `tiap ${fmtInterval(s.effective_report_interval_s)}` },
  ];
}

/**
 * L-S1 Pengaturan, baca saja (pengurus, admin): the limits the rules use, in plain words.
 * No "Ubah" button and no demo_mode switch: changing settings is P1.
 */
export function SettingsScreen() {
  const { cooperative } = useSession();
  const settings = useSettings(cooperative.id, true);

  if (settings.isPending) return <PageSkeleton label="Memuat pengaturan…" />;
  if (!settings.data) return <p className="text-body">Pengaturan belum bisa diambil. Coba lagi sebentar.</p>;
  const s = settings.data;

  return (
    <div className="mx-auto max-w-[960px] space-y-6">
      <section aria-labelledby="limits-heading" className="space-y-3">
        <h2 id="limits-heading" className="text-heading">
          Batas peringatan
        </h2>
        <ul className="divide-y divide-border rounded-lg border border-border bg-card">
          {limitSentences(s).map((l) => (
            <li key={l.id} data-testid={`limit-${l.id}`} className="px-4 py-4 lg:px-5">
              <h3 className="text-body-lg font-bold">{l.title}</h3>
              <p className="mt-1 text-body leading-relaxed">{l.text}</p>
            </li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="other-heading" className="space-y-3">
        <h2 id="other-heading" className="text-heading">
          Parameter lain
        </h2>
        <dl className="divide-y divide-border rounded-lg border border-border bg-card">
          {otherRows(s).map((r) => (
            <div key={r.label} className="grid gap-x-4 gap-y-0.5 px-4 py-3 sm:grid-cols-[minmax(0,1fr)_minmax(0,2fr)] lg:px-5">
              <dt className="text-body text-muted-foreground">{r.label}</dt>
              <dd className="text-body font-semibold">{r.value}</dd>
            </div>
          ))}
        </dl>
      </section>

      <p className="text-body text-muted-foreground">Mengubah batas belum tersedia di versi ini.</p>
    </div>
  );
}
