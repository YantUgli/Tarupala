import { http, HttpResponse } from "msw/http";
import type { components } from "@/lib/api/schema";
import generated from "./contract-examples.gen.json";

type Me = components["schemas"]["Me"];
type Role = components["schemas"]["Role"];
type Overview = components["schemas"]["Overview"];
type AlertDetail = components["schemas"]["AlertDetail"];
type CatchWeeklySeries = components["schemas"]["CatchWeeklySeries"];
type AlertSummary = components["schemas"]["AlertSummary"];
type AlertStatus = components["schemas"]["AlertStatus"];
type AlertList = components["schemas"]["AlertList"];
type CensusSurvey = components["schemas"]["CensusSurvey"];
type CensusSurveyCreate = components["schemas"]["CensusSurveyCreate"];
type MonitoringPoint = components["schemas"]["MonitoringPoint"];
type Device = components["schemas"]["Device"];
type DemoInjectRequest = components["schemas"]["DemoInjectRequest"];
type DemoInjectResult = components["schemas"]["DemoInjectResult"];
type MonthlyReportData = components["schemas"]["MonthlyReportData"];
type Block = components["schemas"]["Block"];
type Notification = components["schemas"]["Notification"];
type Action = components["schemas"]["Action"];
type ActionCreate = components["schemas"]["ActionCreate"];
type MonthlyReportFile = components["schemas"]["MonthlyReportFile"];
type NotificationStatus = components["schemas"]["NotificationStatus"];

/**
 * One handler per contract operation that has an example, serving that example verbatim.
 * Data comes from contract-examples.gen.json (generated from contracts/openapi.yaml and
 * fixtures/demo by `pnpm gen:api`), never copied by hand.
 */
export const contract = generated as {
  contractVersion: string;
  examples: Record<string, unknown>;
  operations: Array<{
    operationId: string;
    priority: string;
    method: "get" | "post" | "put" | "patch" | "delete";
    path: string;
    status: number;
    roles: string[];
    example: string | null;
    body: unknown;
  }>;
  notMocked: Array<{ operationId: string; priority: string; method: "get" | "post" | "put" | "patch" | "delete"; path: string; status: number; roles: string[] }>;
  operationRoles: Record<string, string[]>;
  demoAccounts: Array<{
    id: string;
    cooperative_id: string | null;
    name: string;
    phone_e164: string;
    role: Role;
    password: string;
    is_active: boolean;
  }>;
  /** 9 weeks built from fixtures history.catch_weekly + OverviewDemo (gen-mocks.ts). */
  catchWeeklySeries: CatchWeeklySeries;
  /** listAlerts data (gen-mocks.ts): open = OverviewDemo.open_alerts.items, resolved = fixture alerts. */
  alertLists: { open: AlertSummary[]; resolved: AlertSummary[] };
  /** All fixture points and devices in the MonitoringPointS1 / DeviceD01 shape (gen-mocks.ts). */
  demoMaster: { monitoringPoints: MonitoringPoint[]; devices: Device[] };
};

/** "/cooperatives/{cooperative_id}" → "*\/api/v1/cooperatives/:cooperative_id" (any origin). */
export function toMswPath(path: string) {
  return "*/api/v1" + path.replace(/\{(\w+)\}/g, ":$1");
}

// ---------------------------------------------------------------------------------------
// Demo accounts: MeManager from the contract, with id/name/phone/role of fixtures users[].
// ---------------------------------------------------------------------------------------

const meManager = contract.examples.MeManager as Me;

export function meFor(account: (typeof contract.demoAccounts)[number]): Me {
  const { id, cooperative_id, name, phone_e164, role, is_active } = account;
  // tarupala_admin: no own cooperative, sees all of them (here the one demo cooperative).
  return { user: { id, name, phone_e164, role, cooperative_id, is_active }, cooperatives: meManager.cooperatives };
}

export const demoMe: Record<Role, Me> = Object.fromEntries(
  contract.demoAccounts.map((a) => [a.role, meFor(a)]),
) as Record<Role, Me>;

// ---------------------------------------------------------------------------------------
// Mock session: localStorage in the browser (survives reloads like the real cookie),
// memory in node tests.
// ---------------------------------------------------------------------------------------

const SESSION_KEY = "tarupala:mock-session";
let memorySession: string | null = null;

export const mockSession = {
  get(): Role | null {
    const v = typeof localStorage !== "undefined" ? localStorage.getItem(SESSION_KEY) : memorySession;
    return v && v in demoMe ? (v as Role) : null;
  },
  set(role: Role | null) {
    memorySession = role;
    if (typeof localStorage === "undefined") return;
    if (role) localStorage.setItem(SESSION_KEY, role);
    else localStorage.removeItem(SESSION_KEY);
  },
};

const PROBLEM_TITLE = { 401: "Unauthorized", 403: "Forbidden", 404: "Not Found", 409: "Conflict", 422: "Unprocessable Content" } as const;

function problem(status: keyof typeof PROBLEM_TITLE, code: string, detail: string, extra?: Record<string, unknown>) {
  return HttpResponse.json(
    { type: "about:blank", title: PROBLEM_TITLE[status], status, code, detail, ...extra },
    { status, headers: { "Content-Type": "application/problem+json" } },
  );
}

/**
 * Same CSRF rule as the API (01 §7, K47): POST/PUT/PATCH/DELETE without
 * `Content-Type: application/json` (even without a body) → 422 validation_error.
 */
export function csrf(request: Request) {
  if (request.method === "GET" || request.method === "HEAD") return null;
  const type = request.headers.get("Content-Type") ?? "";
  if (type.split(";")[0].trim().toLowerCase() === "application/json") return null;
  return problem(422, "validation_error", "Ada isian yang tidak sah.", {
    errors: [{ field: "Content-Type", message: "Permintaan wajib memakai Content-Type: application/json." }],
  });
}

/** Same rule as the API: x-roles of the operation (K33). Returns a response when refused. */
function guard(roles: string[]) {
  if (roles.includes("public") || roles.includes("device")) return null;
  const role = mockSession.get();
  if (!role) return problem(401, "unauthenticated", "Sesi tidak ada atau sudah berakhir.");
  if (!roles.includes("any") && !roles.includes(role)) return problem(403, "forbidden", "Peran ini tidak boleh membuka data ini.");
  return null;
}

function op(operationId: string) {
  const found = contract.operations.find((o) => o.operationId === operationId);
  if (!found) throw new Error(`operation ${operationId} not in contract mocks`);
  return found;
}

/** An operation without a contract example (P1 follow-up, PDF): path, method, status and roles still come from the contract. */
function bareOp(operationId: string) {
  const found = contract.notMocked.find((o) => o.operationId === operationId) ?? contract.operations.find((o) => o.operationId === operationId);
  if (!found) throw new Error(`operation ${operationId} not in the contract`);
  return found;
}

// ---------------------------------------------------------------------------------------
// Handlers with behaviour (first match wins in MSW, so they precede the generic ones).
// ---------------------------------------------------------------------------------------

const login = op("login");
const logout = op("logout");
const getMe = op("getMe");
const getOverview = op("getOverview");
const getAlert = op("getAlert");
const getCatchWeeklySeries = op("getCatchWeeklySeries");
const listAlerts = op("listAlerts");
const getRainDailySeries = op("getRainDailySeries");
const getPeatDepthSeries = op("getPeatDepthSeries");
const listCensusSurveys = bareOp("listCensusSurveys");
const submitCensusSurvey = op("submitCensusSurvey");

/**
 * listAlerts like the API: filter by status/level/type, newest opened_at first, pages of
 * `limit` (default 50) older than `before`; next_before = opened_at of the page's last item.
 */
export function alertPage(url: URL): AlertList {
  const q = url.searchParams;
  const statuses = q.getAll("status") as AlertStatus[];
  const levels = q.getAll("level");
  const types = q.getAll("type");
  const limit = Math.min(Math.max(Number(q.get("limit") ?? 50) || 50, 1), 100);
  const before = q.get("before");
  const all = [...contract.alertLists.open, ...contract.alertLists.resolved]
    .map(withFollowUp)
    .filter((a) => !statuses.length || statuses.includes(a.status))
    .filter((a) => !levels.length || levels.includes(a.level))
    .filter((a) => !types.length || types.includes(a.type))
    .filter((a) => !before || Date.parse(a.opened_at) < Date.parse(before))
    .sort((a, b) => Date.parse(b.opened_at) - Date.parse(a.opened_at));
  const items = all.slice(0, limit);
  return { items, next_before: all.length > limit ? items[items.length - 1].opened_at : null };
}

// ---------------------------------------------------------------------------------------
// W10: rain and peat series and the census history. The series end at the overview's values
// (so the demo panel's inputs show up when the screen reloads); the history is fixture data
// relative to the real clock plus whatever submitCensusSurvey stored.
// ---------------------------------------------------------------------------------------

type RainDailySeries = components["schemas"]["RainDailySeries"];
type PeatDepthSeries = components["schemas"]["PeatDepthSeries"];
type CensusSurveyList = components["schemas"]["CensusSurveyList"];

const DAY_MS = 86_400_000;
const addDays = (date: string, n: number) => new Date(Date.parse(`${date}T00:00:00Z`) + n * DAY_MS).toISOString().slice(0, 10);

/** Fixture mm per day, oldest first; day -3 has no reading (a gap, not 0). */
const RAIN_PATTERN = [0, 0, 1.2, 4.8, 0, 0, 0, 7.6, 12.4, 0.8, 0, 0, 0, 0, 2.4, 3.6, 0, 0, 0, 0, 0, 5.2, 9.8, 1.6, 0, 0, null, 0.4, 1, 0];

export function rainDailySeries(days: number): RainDailySeries {
  const overview = mockOverview();
  const today = overview.server_time.slice(0, 10);
  const n = Math.min(Math.max(1, days), 60);
  const gauges = overview.points
    .filter((p) => p.kind === "rain_gauge")
    .map((p) => {
      const values = Array.from({ length: n }, (_, i) => {
        const back = n - 1 - i;
        return back === 0 ? (p.rain?.today_mm ?? null) : (RAIN_PATTERN[RAIN_PATTERN.length - 1 - (back % RAIN_PATTERN.length)] ?? null);
      });
      return { monitoring_point_id: p.id, code: p.code, is_simulated: p.is_simulated, values_mm: values };
    });
  return { days: Array.from({ length: n }, (_, i) => addDays(today, i - (n - 1))), gauges };
}

/** Readings every 4 h (up to `hours`), drifting down to the overview's current depth at its measured_at. */
export function peatDepthSeries(pointId: string, hours: number): PeatDepthSeries | null {
  const point = mockOverview().points.find((p) => p.id === pointId && p.kind === "peat_well");
  if (!point) return null;
  const example = getPeatDepthSeries.body as PeatDepthSeries;
  const end = Date.parse(point.peat?.measured_at ?? example.readings[example.readings.length - 1].measured_at);
  const now = point.peat?.depth_cm ?? example.readings[example.readings.length - 1].depth_cm;
  const steps = Math.floor(Math.min(Math.max(1, hours), 168) / 4);
  const readings = Array.from({ length: steps + 1 }, (_, i) => {
    const back = steps - i;
    return { measured_at: new Date(end - back * 4 * 3600_000).toISOString().replace(".000Z", "Z"), depth_cm: back === 0 ? now : Math.round((now - Math.min(back, 6) * 0.5) * 10) / 10 };
  });
  return { ...example, monitoring_point_id: point.id, code: point.code, is_simulated: point.is_simulated, readings };
}

const HISTORY_SURVEYOR = { id: "f0000000-0000-4000-8000-000000000004", name: "Petugas Lapangan Contoh" };

/** B3 every ~4 days back from today (24 rows, so there is a second page), B4 and B6 only long ago, B5 never. */
function censusHistory(): CensusSurvey[] {
  const today = new Date().toISOString().slice(0, 10);
  const rows: [string, number, number, number, number][] = [
    ...Array.from({ length: 24 }, (_, i) => ["B3", i * 4, 140 + i, 4 + (i % 7), 1] as [string, number, number, number, number]),
    ["B4", 40, 150, 3, 1],
    ["B6", 70, 120, 2, 0],
  ];
  return rows.map(([code, ago, observed, attacked, fronds], i) => {
    const surveyed_at = addDays(today, -ago);
    const block = mockBlocks().find((b) => b.code === code)!;
    return {
      id: `e1000000-0000-4000-8000-${String(i + 1).padStart(12, "0")}`,
      block_id: block.id,
      block_code: code,
      surveyed_at,
      palms_observed: observed,
      palms_attacked: attacked,
      area_observed_ha: 1,
      fronds_observed: fronds ? 600 : 0,
      fronds_damaged: fronds ? 30 + i : 0,
      damaged_frond_pct: fronds ? ((30 + i) / 600) * 100 : null,
      attacked_palms_per_ha: attacked,
      notes: null,
      client_created_at: `${surveyed_at}T01:00:00Z`,
      surveyor: HISTORY_SURVEYOR,
      received_at: `${surveyed_at}T03:00:00Z`,
    };
  });
}

/** listCensusSurveys: block filter, newest received_at first, pages of `limit` older than `before`. */
export function censusPage(url: URL): CensusSurveyList {
  const q = url.searchParams;
  const limit = Math.min(Math.max(Number(q.get("limit") ?? 50) || 50, 1), 100);
  const before = q.get("before");
  const blockId = q.get("block_id");
  const all = [...censusById.values().map((c) => c.survey), ...censusHistory()]
    .filter((s) => !blockId || s.block_id === blockId)
    .filter((s) => !before || Date.parse(s.received_at) < Date.parse(before))
    .sort((a, b) => Date.parse(b.received_at) - Date.parse(a.received_at));
  const items = all.slice(0, limit);
  return { items, next_before: all.length > limit ? items[items.length - 1].received_at : null };
}

/** The alerts the contract has an AlertDetail example for (others answer 404, W04 langkah 2). */
const alertDetails: Record<string, AlertDetail> = Object.fromEntries(
  Object.values(contract.examples)
    .filter((v): v is AlertDetail => typeof v === "object" && v !== null && "notifications" in v && "evidence" in v)
    .map((d) => [d.id, d]),
);

/** The last `weeks` weeks (contract default 12) of the fixture series, like the API. */
export function catchWeeklySeries(weeks: number): CatchWeeklySeries {
  const s = contract.catchWeeklySeries;
  const n = Math.min(Math.max(1, weeks), s.weeks.length);
  const cut = <T>(a: T[]) => a.slice(a.length - n);
  return { ...s, weeks: cut(s.weeks), average: cut(s.average), sentinels: s.sentinels.map((x) => ({ ...x, values: cut(x.values) })) };
}

/**
 * submitCensusSurvey like the API (03, 01 §3b): CensusSurveyDemo with the sent numbers and the
 * server formulas, 201 for a new id, 200 with the stored survey when the same id comes again,
 * 409 census_id_conflict when that id comes with other numbers, 422 for the server rules.
 * Fields the client does not send (block_code, surveyor, received_at) stay those of the example.
 */
const censusById = new Map<string, { sent: string; survey: CensusSurvey }>();
export function resetCensusMock() {
  censusById.clear();
}
const CENSUS_CONTENT: (keyof CensusSurveyCreate)[] = [
  "block_id",
  "surveyed_at",
  "palms_observed",
  "palms_attacked",
  "area_observed_ha",
  "fronds_observed",
  "fronds_damaged",
  "notes",
];

function censusErrors(b: CensusSurveyCreate) {
  const errors: { field: string; message: string }[] = [];
  if (!(b.area_observed_ha > 0)) errors.push({ field: "area_observed_ha", message: "Luas diamati harus lebih dari 0 ha." });
  if (b.palms_attacked > b.palms_observed)
    errors.push({ field: "palms_attacked", message: "Pokok terserang tidak boleh lebih banyak dari pokok diamati." });
  if (b.fronds_damaged > b.fronds_observed)
    errors.push({ field: "fronds_damaged", message: "Pelepah rusak tidak boleh lebih banyak dari pelepah diamati." });
  return errors;
}

const listBlocks = op("listBlocks");

/**
 * The contract has one block example (BlockB3), but the demo has B3–B6 (S2–S4 sit in B4–B6).
 * B4–B6 exist here, in the handler only, so the list is not misleading under
 * NEXT_PUBLIC_API_MOCKING=enabled (W07 langkah 4). Same shape as the real fixtures (25 ha mineral,
 * dates relative to B3's) and ids matching the monitoring points; no high-risk window, like the API.
 */
const EXTRA_BLOCKS: Block[] = [
  ["4", "B4", "Blok 4", 25, "mineral", "2026-01-16", "2026-04-16"],
  ["5", "B5", "Blok 5", 25, "mineral", "2025-04-16", "2025-07-16"],
  ["6", "B6", "Blok 6", 25, "mineral", "2026-04-16", "2026-07-16"],
].map(([n, code, name, area_ha, land_type, felling_date, planting_date]) => ({
  id: `b0000000-0000-4000-8000-00000000000${n}`,
  code: code as string,
  name: name as string,
  area_ha: area_ha as number,
  land_type: land_type as Block["land_type"],
  felling_date: felling_date as string,
  planting_date: planting_date as string,
  centroid_lat: null,
  centroid_lng: null,
  high_risk_window: null,
}));

export function mockBlocks(): Block[] {
  const example = (listBlocks.body as { items: Block[] }).items;
  return [...example, ...EXTRA_BLOCKS.filter((b) => !example.some((e) => e.code === b.code))];
}

const blockCode = (id: string) => mockBlocks().find((b) => b.id === id)?.code;

const listNotifications = op("listNotifications");

/**
 * listNotifications like the API: filter by status, newest created_at first, pages of `limit`
 * older than `before`; next_before = created_at of the page's last item. Serves the contract's
 * notification examples only; no message is made up. A field officer gets 403 (K46).
 */
export function notificationPage(url: URL): { items: Notification[]; next_before: string | null } {
  const q = url.searchParams;
  const statuses = q.getAll("status") as NotificationStatus[];
  const limit = Math.min(Math.max(Number(q.get("limit") ?? 50) || 50, 1), 100);
  const before = q.get("before");
  const all = ((listNotifications.body as { items: Notification[] }).items ?? [])
    .filter((n) => !statuses.length || statuses.includes(n.status))
    .filter((n) => !before || Date.parse(n.created_at) < Date.parse(before))
    .sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at));
  const items = all.slice(0, limit);
  return { items, next_before: all.length > limit ? items[items.length - 1].created_at : null };
}


// ---------------------------------------------------------------------------------------
// Demo panel (W06): source switch, simulated input and reset, with the API's rules
// (01 §3f, A06 proposal): 409 sensor_in_use, 409 point_not_simulated, 403 demo_mode_off,
// 422 for a kind that does not fit the point. The overview follows the switches and inputs
// so `pnpm dev` behaves like the demo; nothing else (alerts, messages) is simulated here.
// ---------------------------------------------------------------------------------------

type DemoState = {
  sources: Map<string, MonitoringPoint["source"]>;
  /** Added catch (S1…) and rain mm (H1) per point id; peat depth set per point id. */
  catchAdded: Map<string, number>;
  rainAdded: Map<string, number>;
  peatDepth: Map<string, number>;
  seq: Map<string, number>;
  demoMode: boolean;
  /** evaluateNow already ran once (a repeat creates nothing). */
  evaluated: boolean;
};

function freshDemoState(): DemoState {
  return {
    sources: new Map(contract.demoMaster.monitoringPoints.map((p) => [p.id, p.source])),
    catchAdded: new Map(),
    rainAdded: new Map(),
    peatDepth: new Map(),
    seq: new Map(),
    demoMode: (getOverviewExample().demo_mode),
    evaluated: false,
  };
}

function getOverviewExample(): Overview {
  return contract.examples.OverviewDemo as Overview;
}

let demo: DemoState | null = null;
function demoState(): DemoState {
  demo ??= freshDemoState();
  return demo;
}

/** Back to the contract examples (tests call it after each test, like resetDemo). */
export function resetDemoMock() {
  demo = null;
  follow = null;
}

/** Test helper: the cooperative's demo_mode as the mock API reports it. */
export function setMockDemoMode(on: boolean) {
  demoState().demoMode = on;
}

function mockPoints(): MonitoringPoint[] {
  const st = demoState();
  return contract.demoMaster.monitoringPoints.map((p) => ({ ...p, source: st.sources.get(p.id) ?? null }));
}

function mockDevices(): Device[] {
  const points = mockPoints();
  return contract.demoMaster.devices.map((d) => ({
    ...d,
    last_seq: demoState().seq.get(d.id) ?? d.last_seq,
    sensors: points.flatMap((p) => {
      if (p.source?.device_id !== d.id) return [];
      const kept = d.sensors.find((x) => x.monitoring_point_id === p.id);
      const kind = kept?.reading_kind ?? READING_KIND[p.kind];
      return [{ sensor_key: p.source.sensor_key, reading_kind: kind, monitoring_point_id: p.id, monitoring_point_code: p.code }];
    }),
  }));
}

const READING_KIND = { sentinel: "catch_total", rain_gauge: "rain_tips_total", peat_well: "water_distance_cm" } as const;
const INJECT_POINT_KIND = { catch: "sentinel", rain_tip: "rain_gauge", water_depth: "peat_well" } as const;

/** OverviewDemo with the panel's switches and inputs applied (source label, S1 catch, H1 rain, G1 depth). */
export function mockOverview(): Overview {
  const base = getOverviewExample();
  const st = demoState();
  const points = base.points.map((p) => {
    const source = st.sources.get(p.id);
    const q = { ...p, is_simulated: source ? source.is_simulated : p.is_simulated };
    const added = st.catchAdded.get(p.id);
    if (q.catch && added) q.catch = { ...q.catch, week_to_date: q.catch.week_to_date + added };
    const mm = st.rainAdded.get(p.id);
    if (q.rain && mm) q.rain = { today_mm: q.rain.today_mm + mm, week_to_date_mm: q.rain.week_to_date_mm + mm };
    const depth = st.peatDepth.get(p.id);
    if (q.peat && depth !== undefined) q.peat = { ...q.peat, depth_cm: depth };
    return q;
  });
  const traps = points.filter((p) => p.catch);
  const avg = traps.length ? traps.reduce((a, p) => a + p.catch!.week_to_date, 0) / traps.length : null;
  const openItems = base.open_alerts.items.map(withFollowUp).filter((a) => a.status !== "resolved");
  const countBy = (level: AlertSummary["level"]) => openItems.filter((a) => a.level === level).length;
  return {
    ...base,
    demo_mode: st.demoMode,
    open_alerts: { ...base.open_alerts, count_by_level: { red: countBy("red"), yellow: countBy("yellow"), info: countBy("info") }, items: openItems },
    points,
    catch: { ...base.catch, avg_per_trap: avg, above_threshold: avg !== null && avg >= base.catch.threshold },
  };
}

const listMonitoringPoints = op("listMonitoringPoints");
const listDevices = op("listDevices");
const setMonitoringPointSource = op("setMonitoringPointSource");
const injectDemoReading = op("injectDemoReading");
const resetDemo = op("resetDemo");
const evaluateNow = op("evaluateNow");
const getMonthlyReportData = op("getMonthlyReportData");

const invalid = (field: string, message: string) => problem(422, "validation_error", "Ada isian yang tidak sah.", { errors: [{ field, message }] });

/** getMonthlyReportData: MonthlyReportDemo for its month; an empty month otherwise (no invented data). */
export function monthlyReport(period: string): MonthlyReportData {
  const example = getMonthlyReportData.body as MonthlyReportData;
  if (period === example.period) return example;
  return {
    ...example,
    period,
    summary: { alerts_total: 0, alerts_resolved: 0, alerts_unresolved: 0, actions_total: 0, census_total: 0, catch_total: 0, rain_total_mm: null },
    alerts: [],
    actions: [],
    census_surveys: [],
    catch_weekly: { ...example.catch_weekly, weeks: [], average: [], sentinels: example.catch_weekly.sentinels.map((x) => ({ ...x, values: [] })) },
  };
}


// ---------------------------------------------------------------------------------------
// Follow-up (W09): acknowledge, resolve, actions, report PDF. State lives in memory like the
// demo state and goes back to the examples with resetDemoMock.
// ---------------------------------------------------------------------------------------

type AlertOverride = Partial<Pick<AlertDetail, "status" | "acknowledged_at" | "acknowledged_by" | "resolved_at" | "resolved_by" | "resolution_note">>;
type FollowState = { alerts: Map<string, AlertOverride>; actions: Action[]; files: MonthlyReportFile[] };
let follow: FollowState | null = null;

function followState(): FollowState {
  follow ??= {
    alerts: new Map(),
    // The actions the contract's alert examples already carry, newest first.
    actions: [...new Map(Object.values(alertDetails).flatMap((d) => d.actions).map((a) => [a.id, a])).values()],
    files: [],
  };
  return follow;
}

function withFollowUp<T extends AlertSummary>(a: T): T {
  const o = followState().alerts.get(a.id);
  return o?.status ? { ...a, status: o.status } : a;
}

function detailWithFollowUp(d: AlertDetail): AlertDetail {
  const st = followState();
  // An alert known only as a list item (no AlertDetail example) has no actions[] of its own.
  const own = d.actions ?? [];
  const known = new Set(own.map((a) => a.id));
  const added = st.actions.filter((a) => a.alert_id === d.id && !known.has(a.id));
  return { ...d, ...st.alerts.get(d.id), actions: [...own, ...added] };
}

function currentPerson() {
  const user = demoMe[mockSession.get()!].user;
  return { id: user.id, name: user.name };
}

/** Every alert the mock knows (the contract's open and resolved lists), by id. */
function knownAlert(id: string): AlertSummary | null {
  return [...contract.alertLists.open, ...contract.alertLists.resolved].find((a) => a.id === id) ?? null;
}

function makeAction(body: ActionCreate): Action {
  const block = body.block_id ? (mockBlocks().find((b) => b.id === body.block_id) ?? null) : null;
  return {
    id: crypto.randomUUID(),
    alert_id: body.alert_id ?? null,
    block_id: body.block_id ?? null,
    block_code: block?.code ?? null,
    monitoring_point_id: body.monitoring_point_id ?? null,
    action_type: body.action_type,
    performed_at: body.performed_at,
    performed_by: currentPerson(),
    quantity: body.quantity ?? null,
    unit: body.unit ?? null,
    description: body.description,
    created_at: new Date().toISOString(),
  };
}

function actionErrors(b: Partial<ActionCreate> | undefined, prefix = "") {
  const errors: { field: string; message: string }[] = [];
  if (!b?.description?.trim()) errors.push({ field: `${prefix}description`, message: "Isi catatan singkat." });
  if (!b?.performed_at || Number.isNaN(Date.parse(b.performed_at))) errors.push({ field: `${prefix}performed_at`, message: "Isi waktu dikerjakan." });
  if (b?.quantity !== undefined && b.quantity !== null && b.quantity < 0) errors.push({ field: `${prefix}quantity`, message: "Jumlah tidak boleh negatif." });
  return errors;
}

const invalidAll = (errors: { field: string; message: string }[]) => problem(422, "validation_error", "Ada isian yang tidak sah.", { errors });

/** A tiny PDF so the download in the mock is a real file (the API makes the real report, A09). */
const MOCK_PDF = "%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 100]>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n";

/** Test helper: a PDF the cooperative already has for `period`. */
export function seedReportFile(period: string, by: { id: string; name: string } | null = null, generatedAt = "2026-12-01T00:00:00Z"): MonthlyReportFile {
  const file: MonthlyReportFile = {
    id: crypto.randomUUID(),
    period,
    generated_at: generatedAt,
    generated_by: by,
    download_url: `/api/v1/cooperatives/${COOP_ID}/reports/monthly/${period}/pdf`,
  };
  const st = followState();
  st.files = [...st.files.filter((f) => f.period !== period), file];
  return file;
}

const COOP_ID = (getOverview.body as Overview).cooperative.id;
const acknowledgeAlert = bareOp("acknowledgeAlert");
const resolveAlert = bareOp("resolveAlert");
const listActions = bareOp("listActions");
const createAction = bareOp("createAction");
const listMonthlyReportFiles = bareOp("listMonthlyReportFiles");
const generateMonthlyReportPdf = bareOp("generateMonthlyReportPdf");
const downloadMonthlyReportPdf = bareOp("downloadMonthlyReportPdf");

const followUpHandlers = [
  http.post(toMswPath(acknowledgeAlert.path), ({ request, params }) => {
    const refused = csrf(request) ?? guard(acknowledgeAlert.roles);
    if (refused) return refused;
    const id = String(params.alert_id);
    const alert = knownAlert(id);
    if (!alert) return problem(404, "not_found", "Peringatan tidak ditemukan.");
    const current = withFollowUp(alert);
    if (current.status === "resolved") return problem(409, "alert_already_resolved", "Peringatan ini sudah ditutup.");
    const st = followState();
    if (current.status === "open") {
      st.alerts.set(id, { ...st.alerts.get(id), status: "acknowledged", acknowledged_at: new Date().toISOString(), acknowledged_by: currentPerson() });
    }
    return HttpResponse.json({ ...detailWithFollowUp(alertDetails[id] ?? (alert as unknown as AlertDetail)) });
  }),
  http.post(toMswPath(resolveAlert.path), async ({ request, params }) => {
    const refused = csrf(request) ?? guard(resolveAlert.roles);
    if (refused) return refused;
    const id = String(params.alert_id);
    const alert = knownAlert(id);
    if (!alert) return problem(404, "not_found", "Peringatan tidak ditemukan.");
    const body = (await request.json().catch(() => null)) as { resolution_note?: string; action?: ActionCreate } | null;
    if (alert.level === "info" && mockSession.get() !== "tarupala_admin") {
      return problem(403, "auto_resolve_only", "Pemberitahuan ini ditutup otomatis oleh sistem.");
    }
    if (withFollowUp(alert).status === "resolved") return problem(409, "alert_already_resolved", "Peringatan ini sudah ditutup.");
    const errors = [
      ...(body?.resolution_note?.trim() ? [] : [{ field: "resolution_note", message: "Isi catatan penutupan." }]),
      ...(body?.action ? actionErrors(body.action, "action.") : []),
    ];
    if (errors.length) return invalidAll(errors);
    const st = followState();
    if (body!.action) st.actions.unshift(makeAction({ ...body!.action, alert_id: id }));
    st.alerts.set(id, { ...st.alerts.get(id), status: "resolved", resolved_at: new Date().toISOString(), resolved_by: currentPerson(), resolution_note: body!.resolution_note!.trim() });
    return HttpResponse.json(detailWithFollowUp(alertDetails[id] ?? (alert as unknown as AlertDetail)));
  }),
  http.get(toMswPath(listActions.path), ({ request }) => {
    const refused = guard(listActions.roles);
    if (refused) return refused;
    const q = new URL(request.url).searchParams;
    const limit = Math.min(Math.max(Number(q.get("limit") ?? 50) || 50, 1), 100);
    const before = q.get("before");
    const all = followState()
      .actions.filter((a) => !q.get("block_id") || a.block_id === q.get("block_id"))
      .filter((a) => !q.get("action_type") || a.action_type === q.get("action_type"))
      .filter((a) => !before || Date.parse(a.performed_at) < Date.parse(before))
      .sort((a, b) => Date.parse(b.performed_at) - Date.parse(a.performed_at));
    const items = all.slice(0, limit);
    return HttpResponse.json({ items, next_before: all.length > limit ? items[items.length - 1].performed_at : null });
  }),
  http.post(toMswPath(createAction.path), async ({ request }) => {
    const refused = csrf(request) ?? guard(createAction.roles);
    if (refused) return refused;
    const body = (await request.json().catch(() => null)) as ActionCreate | null;
    const errors = actionErrors(body ?? undefined);
    if (errors.length) return invalidAll(errors);
    const action = makeAction(body!);
    followState().actions.unshift(action);
    return HttpResponse.json(action, { status: createAction.status });
  }),
  http.get(toMswPath(listMonthlyReportFiles.path), () => guard(listMonthlyReportFiles.roles) ?? HttpResponse.json({ items: followState().files })),
  http.post(toMswPath(generateMonthlyReportPdf.path), ({ request, params }) => {
    const refused = csrf(request) ?? guard(generateMonthlyReportPdf.roles);
    if (refused) return refused;
    const file = seedReportFile(String(params.period), currentPerson(), new Date().toISOString());
    return HttpResponse.json(file, { status: generateMonthlyReportPdf.status });
  }),
  http.get(toMswPath(downloadMonthlyReportPdf.path), ({ params }) => {
    const refused = guard(downloadMonthlyReportPdf.roles);
    if (refused) return refused;
    if (!followState().files.some((f) => f.period === params.period)) return problem(404, "not_found", "PDF bulan ini belum dibuat.");
    return new HttpResponse(MOCK_PDF, { headers: { "Content-Type": "application/pdf" } });
  }),
];

const demoHandlers = [
  http.get(toMswPath(listBlocks.path), () => guard(listBlocks.roles) ?? HttpResponse.json({ items: mockBlocks() })),
  http.get(toMswPath(listNotifications.path), ({ request }) => guard(listNotifications.roles) ?? HttpResponse.json(notificationPage(new URL(request.url)))),
  http.get(toMswPath(listMonitoringPoints.path), () => guard(listMonitoringPoints.roles) ?? HttpResponse.json({ items: mockPoints() })),
  http.get(toMswPath(listDevices.path), () => guard(listDevices.roles) ?? HttpResponse.json({ items: mockDevices() })),
  http.put(toMswPath(setMonitoringPointSource.path), async ({ request, params }) => {
    const refused = csrf(request) ?? guard(setMonitoringPointSource.roles);
    if (refused) return refused;
    const body = (await request.json().catch(() => null)) as { device_id?: string; sensor_key?: string } | null;
    const point = mockPoints().find((p) => p.id === params.monitoring_point_id);
    if (!point) return problem(404, "not_found", "Titik pantau tidak ditemukan.");
    const device = contract.demoMaster.devices.find((d) => d.id === body?.device_id);
    if (!device || !body?.sensor_key) return invalid("device_id", "Perangkat tidak ditemukan di koperasi ini.");
    const same = point.source?.device_id === device.id && point.source.sensor_key === body.sensor_key;
    if (!same) {
      const taken = mockPoints().some((p) => p.id !== point.id && p.source?.device_id === device.id && p.source.sensor_key === body.sensor_key);
      if (taken) return problem(409, "sensor_in_use", `Sensor ${body.sensor_key} di ${device.device_uid} sedang dipakai titik lain.`);
      demoState().sources.set(point.id, {
        device_id: device.id,
        device_uid: device.device_uid,
        sensor_key: body.sensor_key,
        is_simulated: device.is_simulated,
        active_from: new Date().toISOString(),
      });
    }
    return HttpResponse.json(mockPoints().find((p) => p.id === point.id)!);
  }),
  http.post(toMswPath(injectDemoReading.path), async ({ request }) => {
    const refused = csrf(request) ?? guard(injectDemoReading.roles);
    if (refused) return refused;
    const body = (await request.json().catch(() => null)) as DemoInjectRequest | null;
    if (!body) return invalid("kind", "Wajib diisi.");
    if (body.kind === "water_depth" && typeof body.depth_cm !== "number") return invalid("depth_cm", "Wajib diisi untuk water_depth.");
    if (body.kind !== "water_depth" && !(typeof body.count === "number" && body.count >= 1 && body.count <= 50))
      return invalid("count", "Isi 1 sampai 50.");
    const st = demoState();
    if (!st.demoMode) return problem(403, "demo_mode_off", "Fitur peragaan hanya aktif saat demo_mode menyala.");
    const point = mockPoints().find((p) => p.id === body.monitoring_point_id);
    if (!point) return problem(404, "not_found", "Titik pantau tidak ditemukan.");
    if (point.kind !== INJECT_POINT_KIND[body.kind]) return invalid("kind", "Jenis input tidak cocok dengan jenis titik pantau.");
    if (!point.source?.is_simulated) return problem(409, "point_not_simulated", "Sumber titik ini perangkat fisik. Alihkan dulu ke perangkat simulasi.");
    const seq = (st.seq.get(point.source.device_id) ?? 41) + 1;
    st.seq.set(point.source.device_id, seq);
    let reading: DemoInjectResult["readings"][number];
    if (body.kind === "catch") {
      st.catchAdded.set(point.id, (st.catchAdded.get(point.id) ?? 0) + body.count!);
      reading = { monitoring_point_code: point.code, kind: "catch", value: body.count! };
    } else if (body.kind === "rain_tip") {
      const mm = Math.round(body.count! * (point.mm_per_tip ?? 0) * 100) / 100;
      st.rainAdded.set(point.id, (st.rainAdded.get(point.id) ?? 0) + mm);
      reading = { monitoring_point_code: point.code, kind: "rain_mm", value: mm };
    } else {
      st.peatDepth.set(point.id, body.depth_cm!);
      reading = { monitoring_point_code: point.code, kind: "water_depth_cm", value: body.depth_cm! };
    }
    const result: DemoInjectResult = { device_uid: point.source.device_uid, seq, readings: [reading] };
    return HttpResponse.json(result);
  }),
  // W11: the first evaluation creates the example's alert; repeating it changes nothing (idempotent, like the API).
  http.post(toMswPath(evaluateNow.path), async ({ request }) => {
    const refused = csrf(request) ?? guard(evaluateNow.roles);
    if (refused) return refused;
    const body = (await request.json().catch(() => null)) as { scope?: string } | null;
    if (!body || !["daily", "weekly", "all"].includes(body.scope ?? "")) return invalid("scope", "Pilih daily, weekly, atau all.");
    if (!demoState().demoMode) return problem(403, "demo_mode_off", "Fitur peragaan hanya aktif saat demo_mode menyala.");
    const st = demoState();
    const created = st.evaluated ? 0 : (evaluateNow.body as { alerts_created: number }).alerts_created;
    st.evaluated = true;
    return HttpResponse.json({ ...(evaluateNow.body as object), scope: body.scope, evaluated_at: new Date().toISOString(), alerts_created: created });
  }),
  http.post(toMswPath(resetDemo.path), ({ request }) => {
    const refused = csrf(request) ?? guard(resetDemo.roles);
    if (refused) return refused;
    if (!demoState().demoMode) return problem(403, "demo_mode_off", "Fitur peragaan hanya aktif saat demo_mode menyala.");
    resetDemoMock();
    return HttpResponse.json({ ...(resetDemo.body as object), reset_at: new Date().toISOString() });
  }),
  http.get(toMswPath(getMonthlyReportData.path), ({ params }) => {
    const refused = guard(getMonthlyReportData.roles);
    if (refused) return refused;
    const period = String(params.period);
    if (!/^\d{4}-(0[1-9]|1[0-2])$/.test(period)) return invalid("period", "Format bulan YYYY-MM.");
    return HttpResponse.json(monthlyReport(period));
  }),
];

const authHandlers = [
  http.post(toMswPath(login.path), async ({ request }) => {
    const unsafe = csrf(request);
    if (unsafe) return unsafe;
    const body = (await request.json().catch(() => null)) as { phone_e164?: string; password?: string } | null;
    const account = contract.demoAccounts.find((a) => a.phone_e164 === body?.phone_e164 && a.password === body?.password);
    if (!account) return problem(401, "invalid_credentials", "Nomor HP atau kata sandi salah.");
    mockSession.set(account.role);
    return HttpResponse.json(demoMe[account.role]);
  }),
  http.post(toMswPath(logout.path), ({ request }) => {
    const refused = csrf(request) ?? guard(logout.roles);
    if (refused) return refused;
    mockSession.set(null);
    return new HttpResponse(null, { status: 204 });
  }),
  http.get(toMswPath(getMe.path), () => guard(getMe.roles) ?? HttpResponse.json(demoMe[mockSession.get()!])),
  // K46: field officers get no message text.
  http.get(toMswPath(getOverview.path), () => {
    const refused = guard(getOverview.roles);
    if (refused) return refused;
    const body = mockOverview();
    return HttpResponse.json(mockSession.get() === "field_officer" ? { ...body, latest_notifications: [] } : body);
  }),
  http.get(toMswPath(listAlerts.path), ({ request }) => guard(listAlerts.roles) ?? HttpResponse.json(alertPage(new URL(request.url)))),
  // Only alerts with a contract AlertDetail example; no detail is made up for the others.
  http.get(toMswPath(getAlert.path), ({ params }) => {
    const refused = guard(getAlert.roles);
    if (refused) return refused;
    const found = alertDetails[String(params.alert_id)];
    if (!found) return problem(404, "not_found", "Peringatan tidak ditemukan.");
    const body = detailWithFollowUp(found);
    return HttpResponse.json(mockSession.get() === "field_officer" ? { ...body, notifications: [] } : body);
  }),
  http.post(toMswPath(submitCensusSurvey.path), async ({ request }) => {
    const refused = csrf(request) ?? guard(submitCensusSurvey.roles);
    if (refused) return refused;
    const body = (await request.json().catch(() => null)) as CensusSurveyCreate | null;
    if (!body?.id) return problem(422, "validation_error", "Ada isian yang tidak sah.", { errors: [{ field: "id", message: "Wajib diisi." }] });
    const errors = censusErrors(body);
    if (errors.length) return problem(422, "validation_error", "Ada isian yang tidak sah.", { errors });
    const sent = JSON.stringify(CENSUS_CONTENT.map((k) => body[k] ?? null));
    const stored = censusById.get(body.id);
    if (stored) {
      if (stored.sent !== sent) return problem(409, "census_id_conflict", "Id isian sudah dipakai untuk isian lain.");
      return HttpResponse.json(stored.survey, { status: 200 });
    }
    const example = submitCensusSurvey.body as CensusSurvey;
    const survey: CensusSurvey = {
      ...example,
      ...Object.fromEntries(CENSUS_CONTENT.map((k) => [k, body[k] ?? null])),
      id: body.id,
      block_code: blockCode(body.block_id) ?? example.block_code,
      client_created_at: body.client_created_at,
      attacked_palms_per_ha: body.palms_attacked / body.area_observed_ha,
      damaged_frond_pct: body.fronds_observed > 0 ? (body.fronds_damaged / body.fronds_observed) * 100 : null,
    } as CensusSurvey;
    censusById.set(body.id, { sent, survey });
    return HttpResponse.json(survey, { status: submitCensusSurvey.status });
  }),
  http.get(toMswPath(getRainDailySeries.path), ({ request }) => {
    const refused = guard(getRainDailySeries.roles);
    if (refused) return refused;
    return HttpResponse.json(rainDailySeries(Number(new URL(request.url).searchParams.get("days") ?? 30) || 30));
  }),
  http.get(toMswPath(getPeatDepthSeries.path), ({ request }) => {
    const refused = guard(getPeatDepthSeries.roles);
    if (refused) return refused;
    const q = new URL(request.url).searchParams;
    const id = q.get("monitoring_point_id");
    if (!id) return invalid("monitoring_point_id", "Wajib diisi.");
    const body = peatDepthSeries(id, Number(q.get("hours") ?? 48) || 48);
    return body ? HttpResponse.json(body) : problem(404, "not_found", "Sumur pantau tidak ditemukan.");
  }),
  http.get(toMswPath(listCensusSurveys.path), ({ request }) => guard(listCensusSurveys.roles) ?? HttpResponse.json(censusPage(new URL(request.url)))),
  http.get(toMswPath(getCatchWeeklySeries.path), ({ request }) => {
    const refused = guard(getCatchWeeklySeries.roles);
    if (refused) return refused;
    const weeks = Number(new URL(request.url).searchParams.get("weeks") ?? 12);
    return HttpResponse.json(catchWeeklySeries(Number.isFinite(weeks) ? weeks : 12));
  }),
];

const exampleHandlers = contract.operations.map((o) =>
  http[o.method](toMswPath(o.path), ({ request }) => {
    const exempt = o.path.startsWith("/ingest") || o.path.startsWith("/webhooks");
    const refused = (exempt ? null : csrf(request)) ?? guard(o.roles);
    if (refused) return refused;
    return o.body === null
      ? new HttpResponse(null, { status: o.status })
      : HttpResponse.json(o.body as Record<string, unknown>, { status: o.status });
  }),
);

export const handlers = [...authHandlers, ...followUpHandlers, ...demoHandlers, ...exampleHandlers];
