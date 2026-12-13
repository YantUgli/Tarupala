/**
 * Renders the real app (Providers + layouts + pages) for a URL, following redirects through
 * the navigation mock. Only the route table below is hand-written; every page is the real one.
 */
import { render } from "@testing-library/react";
import type { ComponentType, ReactNode } from "react";
import { Providers } from "@/components/providers";
import { AppFrame } from "@/components/shell/app-frame";
import { location, useLocationKey } from "./navigation-mock";
import SignInPage from "@/app/masuk/page";
import HomePage from "@/app/dasbor/page";
import AlertsPage from "@/app/dasbor/peringatan/page";
import AlertDetailPage from "@/app/dasbor/peringatan/[id]/page";
import ChartsPage from "@/app/dasbor/grafik/page";
import ReportPage from "@/app/dasbor/rekap/page";
import MessagesPage from "@/app/dasbor/pesan/page";
import SettingsPage from "@/app/dasbor/pengaturan/page";
import CensusHistoryPage from "@/app/dasbor/sensus/page";
import DemoPanelPage from "@/app/dasbor/peragaan/page";
import DevicesPage from "@/app/dasbor/perangkat/page";
import BlocksPage from "@/app/dasbor/blok/page";
import HealthPage from "@/app/dasbor/kesehatan/page";
import MorePage from "@/app/dasbor/lainnya/page";
import CloseAlertPage from "@/app/dasbor/peringatan/[id]/tutup/page";
import RecordActionPage from "@/app/dasbor/catat/page";
import FieldHomePage from "@/app/sensus/page";
import CensusFormPage from "@/app/sensus/isi/page";

const ROUTES: [RegExp, ComponentType][] = [
  [/^\/dasbor$/, HomePage],
  [/^\/dasbor\/peringatan$/, AlertsPage],
  [/^\/dasbor\/peringatan\/[^/]+$/, AlertDetailPage],
  [/^\/dasbor\/peringatan\/[^/]+\/tutup$/, CloseAlertPage],
  [/^\/dasbor\/catat$/, RecordActionPage],
  [/^\/dasbor\/grafik$/, ChartsPage],
  [/^\/dasbor\/rekap$/, ReportPage],
  [/^\/dasbor\/pesan$/, MessagesPage],
  [/^\/dasbor\/pengaturan$/, SettingsPage],
  [/^\/dasbor\/sensus$/, CensusHistoryPage],
  [/^\/dasbor\/peragaan$/, DemoPanelPage],
  [/^\/dasbor\/perangkat$/, DevicesPage],
  [/^\/dasbor\/blok$/, BlocksPage],
  [/^\/dasbor\/kesehatan$/, HealthPage],
  [/^\/dasbor\/lainnya$/, MorePage],
  [/^\/sensus$/, FieldHomePage],
  [/^\/sensus\/isi$/, CensusFormPage],
];

function Router() {
  useLocationKey();
  const path = location.pathname;
  if (path === "/masuk") return <SignInPage />;
  const Page = ROUTES.find(([re]) => re.test(path))?.[1];
  if (!Page) return <p>404 {path}</p>;
  return (
    <AppFrame>
      <Page />
    </AppFrame>
  );
}

export function renderApp(url: string, wrap: (node: ReactNode) => ReactNode = (n) => n) {
  location.go(url);
  return render(<Providers>{wrap(<Router />)}</Providers>);
}
