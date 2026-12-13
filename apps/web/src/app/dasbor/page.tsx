"use client";

import { HomeDesktop } from "@/components/home/home-desktop";
import { HomeMobile } from "@/components/home/home-mobile";
import { HomeStage } from "@/components/home/home-stage";
import { PageSkeleton } from "@/components/states/skeleton";
import { useCatchWeeklySeries, useOverview, useSettings } from "@/lib/api/queries";
import { DEFAULT_PEAT_LIMIT_CM, withCurrentWeek } from "@/lib/garden";
import { canOpen, DESTINATIONS, hasCensusButton } from "@/lib/nav";
import { useSession } from "@/lib/session/context";
import { useStage } from "@/lib/stage";
import { useNewAlertIds } from "@/lib/use-new-alerts";
import { DESKTOP_QUERY, useMediaQuery } from "@/lib/use-media-query";

/** Weeks in the Beranda chart (D06 layar 1). */
const CHART_WEEKS = 9;

/**
 * L-B1 Beranda (pengurus, admin): phone (<1024), desktop (≥1024) or Mode panggung, all from
 * the one shared overview poll (K34). The weekly series and the settings load once.
 */
export default function HomePage() {
  const { me, cooperative } = useSession();
  const role = me.user.role;
  const overview = useOverview(cooperative.id);
  const desktop = useMediaQuery(DESKTOP_QUERY);
  const stage = useStage();
  const newIds = useNewAlertIds(overview.data?.open_alerts.items.map((a) => a.id));

  const wide = desktop && !stage;
  const series = useCatchWeeklySeries(wide ? cooperative.id : undefined, CHART_WEEKS);
  const settings = useSettings(cooperative.id, wide && canOpen(role, DESTINATIONS.settings.href));

  if (overview.isPending) return <PageSkeleton label="Memuat data…" />;
  // A failed poll keeps the last data on screen (offline band in the header, RR17).
  if (!overview.data) return <p className="text-body">Data belum bisa diambil. Coba lagi sebentar.</p>;
  const o = overview.data;

  if (stage) return <HomeStage overview={o} newIds={newIds} />;
  if (desktop) {
    return (
      <HomeDesktop
        overview={o}
        newIds={newIds}
        series={series.data ? withCurrentWeek(series.data, o) : undefined}
        peatLimit={settings.data?.peat_max_depth_cm ?? DEFAULT_PEAT_LIMIT_CM}
        chartHref={canOpen(role, DESTINATIONS.charts.href) ? DESTINATIONS.charts.href : undefined}
      />
    );
  }
  return (
    <HomeMobile
      overview={o}
      newIds={newIds}
      showCensus={hasCensusButton(role)}
      chartHref={canOpen(role, DESTINATIONS.charts.href) ? DESTINATIONS.charts.href : undefined}
    />
  );
}
