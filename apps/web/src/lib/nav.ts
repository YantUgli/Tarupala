/**
 * Role → navigation map (D04 Bagian 3, K45). The single place that says which screens a role
 * sees, where each role lands after sign-in, and which routes a role may open.
 *
 * Every destination names the contract operation that loads it; `nav.test.ts` checks that a
 * role only gets destinations whose operation lists that role in `x-roles` (K33).
 */
import type { components } from "./api/schema";

export type Role = components["schemas"]["Role"];
export type Me = components["schemas"]["Me"];

export const ROLES: Role[] = ["manager", "ics_officer", "field_officer", "tarupala_admin"];

export const ROLE_LABEL: Record<Role, string> = {
  manager: "Pengurus",
  ics_officer: "Petugas ICS",
  field_officer: "Petugas lapangan",
  tarupala_admin: "Admin Tarupala",
};

export type IconName =
  | "home"
  | "bell"
  | "chart"
  | "report"
  | "message"
  | "settings"
  | "census"
  | "history"
  | "demo"
  | "device"
  | "blocks"
  | "health"
  | "more";

export type DestinationId =
  | "home"
  | "fieldHome"
  | "alerts"
  | "charts"
  | "report"
  | "messages"
  | "settings"
  | "census"
  | "censusHistory"
  | "demo"
  | "devices"
  | "blocks"
  | "health"
  | "more";

export type Destination = {
  id: DestinationId;
  label: string;
  href: string;
  icon: IconName;
  /** Contract operation that loads the screen; null for pure navigation pages. */
  operation: string | null;
  /** Roles that may open the screen (matrix D04 Bagian 3: ●, T or ✓). */
  roles: Role[];
};

const ALL: Role[] = ROLES;
const OFFICE: Role[] = ["manager", "ics_officer", "tarupala_admin"];

export const DESTINATIONS: Record<DestinationId, Destination> = {
  home: { id: "home", label: "Beranda", href: "/dasbor", icon: "home", operation: "getOverview", roles: OFFICE },
  fieldHome: { id: "fieldHome", label: "Beranda", href: "/sensus", icon: "home", operation: "getOverview", roles: ["field_officer"] },
  alerts: { id: "alerts", label: "Peringatan", href: "/dasbor/peringatan", icon: "bell", operation: "listAlerts", roles: ALL },
  charts: { id: "charts", label: "Grafik", href: "/dasbor/grafik", icon: "chart", operation: "getCatchWeeklySeries", roles: ALL },
  report: { id: "report", label: "Rekap", href: "/dasbor/rekap", icon: "report", operation: "getMonthlyReportData", roles: OFFICE },
  messages: { id: "messages", label: "Pesan", href: "/dasbor/pesan", icon: "message", operation: "listNotifications", roles: OFFICE },
  settings: { id: "settings", label: "Pengaturan", href: "/dasbor/pengaturan", icon: "settings", operation: "getSettings", roles: ["manager", "tarupala_admin"] },
  census: { id: "census", label: "Sensus", href: "/sensus/isi", icon: "census", operation: "submitCensusSurvey", roles: ALL },
  censusHistory: { id: "censusHistory", label: "Riwayat sensus", href: "/dasbor/sensus", icon: "history", operation: "listCensusSurveys", roles: ALL },
  demo: { id: "demo", label: "Peragaan", href: "/dasbor/peragaan", icon: "demo", operation: "resetDemo", roles: ["tarupala_admin"] },
  devices: { id: "devices", label: "Perangkat", href: "/dasbor/perangkat", icon: "device", operation: "listDevices", roles: ["tarupala_admin"] },
  blocks: { id: "blocks", label: "Blok & titik", href: "/dasbor/blok", icon: "blocks", operation: "listMonitoringPoints", roles: ["tarupala_admin"] },
  health: { id: "health", label: "Kesehatan", href: "/dasbor/kesehatan", icon: "health", operation: "getSystemHealth", roles: ["tarupala_admin"] },
  more: { id: "more", label: "Lainnya", href: "/dasbor/lainnya", icon: "more", operation: null, roles: ["tarupala_admin"] },
};

/** Bottom tabs on phones and tablets (<1024 px). */
const TABS: Record<Role, DestinationId[]> = {
  manager: ["home", "alerts", "charts", "report"],
  ics_officer: ["report", "alerts", "charts"],
  field_officer: ["fieldHome", "census", "alerts"],
  tarupala_admin: ["demo", "devices", "alerts", "more"],
};

/** Labelled side navigation on desktop (≥1024 px): same order as the tabs, plus extras. */
const SIDE: Record<Role, DestinationId[]> = {
  manager: ["home", "alerts", "charts", "report", "messages", "settings"],
  ics_officer: ["report", "alerts", "charts", "messages", "censusHistory"],
  field_officer: ["fieldHome", "census", "alerts"],
  tarupala_admin: ["demo", "home", "alerts", "charts", "report", "messages", "devices", "blocks", "health", "settings"],
};

/** What the admin "Lainnya" page lists: every admin destination that is not a bottom tab. */
export function moreDestinations(): Destination[] {
  return SIDE.tarupala_admin
    .filter((id) => !TABS.tarupala_admin.includes(id))
    .concat("census")
    .map((id) => DESTINATIONS[id]);
}

export function tabsFor(role: Role): Destination[] {
  return TABS[role].map((id) => DESTINATIONS[id]);
}

export function sideNavFor(role: Role): Destination[] {
  return SIDE[role].map((id) => DESTINATIONS[id]);
}

/** Office roles get an "Isi sensus" button under the side navigation (D06 layar 1). */
export function hasCensusButton(role: Role): boolean {
  return role !== "field_officer";
}

/** Stage mode is offered to roles that see Beranda (D04 5c). */
export function canUseStage(role: Role): boolean {
  return DESTINATIONS.home.roles.includes(role);
}

export function activeCooperative(me: Me) {
  return me.cooperatives.find((c) => c.id === me.user.cooperative_id) ?? me.cooperatives[0];
}

/** Landing screen per role (W02 langkah 1). */
export function homeFor(me: Me): string {
  switch (me.user.role) {
    case "manager":
      return DESTINATIONS.home.href;
    case "ics_officer":
      return DESTINATIONS.report.href;
    case "field_officer":
      return DESTINATIONS.fieldHome.href;
    case "tarupala_admin":
      return activeCooperative(me)?.demo_mode ? DESTINATIONS.demo.href : DESTINATIONS.devices.href;
  }
}

/** Routes outside the nav that a role may still open (detail pages and the like). */
const EXTRA_ROUTES: { pattern: RegExp; roles: Role[] }[] = [
  // Alert detail opens from the list for every role (A2; field officers without messages, K46).
  { pattern: /^\/dasbor\/peringatan\/[^/]+$/, roles: ALL },
  // L-A3 closing is for the roles that may close (K33); L-A4 "Catat hasil cek" is for everyone.
  { pattern: /^\/dasbor\/peringatan\/[^/]+\/tutup$/, roles: OFFICE },
  { pattern: /^\/dasbor\/catat$/, roles: ALL },
];

/**
 * Whether `role` may open `pathname`. Unknown paths under the app are refused so a role
 * never lands on a screen the matrix does not give it. /sensus is special: office roles are
 * sent on to the census form (docs/01: the presenter's phone opens /sensus to fill it in).
 */
export function canOpen(role: Role, pathname: string): boolean {
  const path = pathname.replace(/\/+$/, "") || "/";
  const dest = Object.values(DESTINATIONS).find((d) => d.href === path);
  if (dest) return dest.roles.includes(role);
  const extra = EXTRA_ROUTES.find((r) => r.pattern.test(path));
  return extra ? extra.roles.includes(role) : false;
}

/** The nav item that should look selected for `pathname` (longest matching href). */
export function activeHref(items: Destination[], pathname: string): string | null {
  const hits = items.filter((d) => pathname === d.href || pathname.startsWith(d.href + "/"));
  hits.sort((a, b) => b.href.length - a.href.length);
  return hits[0]?.href ?? null;
}
