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
  notMocked: Array<{ operationId: string; priority: string }>;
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
    .filter((a) => !statuses.length || statuses.includes(a.status))
    .filter((a) => !levels.length || levels.includes(a.level))
    .filter((a) => !types.length || types.includes(a.type))
    .filter((a) => !before || Date.parse(a.opened_at) < Date.parse(before))
    .sort((a, b) => Date.parse(b.opened_at) - Date.parse(a.opened_at));
  const items = all.slice(0, limit);
  return { items, next_before: all.length > limit ? items[items.length - 1].opened_at : null };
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
const blockCode = (id: string) => (listBlocks.body as { items: { id: string; code: string }[] }).items.find((b) => b.id === id)?.code;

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
    const body = getOverview.body as Overview;
    return HttpResponse.json(mockSession.get() === "field_officer" ? { ...body, latest_notifications: [] } : body);
  }),
  http.get(toMswPath(listAlerts.path), ({ request }) => guard(listAlerts.roles) ?? HttpResponse.json(alertPage(new URL(request.url)))),
  // Only alerts with a contract AlertDetail example; no detail is made up for the others.
  http.get(toMswPath(getAlert.path), ({ params }) => {
    const refused = guard(getAlert.roles);
    if (refused) return refused;
    const body = alertDetails[String(params.alert_id)];
    if (!body) return problem(404, "not_found", "Peringatan tidak ditemukan.");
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

export const handlers = [...authHandlers, ...exampleHandlers];
