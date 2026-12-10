/**
 * Reads ../../contracts/openapi.yaml and writes the contract's example responses to
 * src/mocks/contract-examples.gen.json, so MSW serves exactly the contract examples
 * (no hand-copied data). Run via `pnpm gen:api`; `pnpm check:api` verifies it is current.
 * Also copies each operation's `x-roles` (role-based navigation is tested against it) and
 * the demo accounts of fixtures/demo/cooperative.json `users[]` (MSW login, one per role).
 *
 * Usage: tsx scripts/gen-mocks.ts [outFile]
 */
import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { parse } from "yaml";
import { validate, type Schema } from "./schema-check";

const CONTRACT = resolve(import.meta.dirname, "../../../contracts/openapi.yaml");
const FIXTURE = resolve(import.meta.dirname, "../../../fixtures/demo/cooperative.json");
const OUT = resolve(process.argv[2] ?? resolve(import.meta.dirname, "../src/mocks/contract-examples.gen.json"));

// Operations whose response has no example of its own in the contract: reuse a named
// example from components.examples with the same schema.
const FALLBACK_EXAMPLE: Record<string, string> = {
  setMonitoringPointSource: "MonitoringPointS1",
};

const METHODS = ["get", "post", "put", "patch", "delete"] as const;

type Json = unknown;
type Example = { $ref?: string; value?: Json };
type MediaType = { example?: Json; examples?: Record<string, Example> };
type Operation = {
  operationId: string;
  "x-priority"?: string;
  "x-roles"?: string[];
  responses?: Record<string, { $ref?: string; content?: Record<string, MediaType> }>;
};

const spec = parse(readFileSync(CONTRACT, "utf8")) as {
  info: { version: string };
  paths: Record<string, Partial<Record<(typeof METHODS)[number], Operation>>>;
  components: { examples: Record<string, { value: Json }>; schemas: Record<string, Schema> };
};
const named = spec.components.examples;

function resolveExample(ex: Example): { name: string | null; value: Json } {
  if (ex.$ref) {
    const name = ex.$ref.replace("#/components/examples/", "");
    if (!named[name]) throw new Error(`Unknown example ref ${ex.$ref}`);
    return { name, value: named[name].value };
  }
  return { name: null, value: ex.value };
}

type MockOperation = {
  operationId: string;
  priority: string;
  method: string;
  path: string;
  status: number;
  roles: string[];
  example: string | null;
  body: Json;
};

const operations: MockOperation[] = [];
const operationRoles: Record<string, string[]> = {};
const missing: { operationId: string; priority: string }[] = [];

for (const [path, item] of Object.entries(spec.paths)) {
  for (const method of METHODS) {
    const op = item[method];
    if (!op) continue;
    operationRoles[op.operationId] = op["x-roles"] ?? [];
    // JS orders numeric keys ascending (200 before 201), so prefer the 2xx response that
    // carries an example, e.g. submitCensusSurvey 201 (new) over 200 (resend).
    const twoXx = Object.entries(op.responses ?? {}).filter(([code]) => code.startsWith("2"));
    const hasExample = ([, r]: (typeof twoXx)[number]) => {
      const j = r.content?.["application/json"];
      return Boolean(j && (j.examples || j.example !== undefined));
    };
    const success = twoXx.find(hasExample) ?? twoXx[0];
    if (!success) {
      missing.push({ operationId: op.operationId, priority: op["x-priority"] ?? "P1" });
      continue;
    }
    const [code, response] = success;
    const base = {
      operationId: op.operationId,
      priority: op["x-priority"] ?? "P1",
      method,
      path,
      status: Number(code),
      roles: op["x-roles"] ?? [],
    };
    if (!response.content) {
      operations.push({ ...base, example: null, body: null });
      continue;
    }
    const json = response.content["application/json"];
    if (!json) {
      missing.push({ operationId: op.operationId, priority: op["x-priority"] ?? "P1" }); // pdf, text/plain: not mocked
      continue;
    }
    if (json.examples) {
      const { name, value } = resolveExample(Object.values(json.examples)[0]);
      operations.push({ ...base, example: name, body: value });
    } else if (json.example !== undefined) {
      operations.push({ ...base, example: null, body: json.example });
    } else if (FALLBACK_EXAMPLE[op.operationId]) {
      const name = FALLBACK_EXAMPLE[op.operationId];
      operations.push({ ...base, example: name, body: named[name].value });
    } else {
      missing.push({ operationId: op.operationId, priority: op["x-priority"] ?? "P1" });
    }
  }
}

// Demo accounts for the MSW login (passwords are the published demo ones, see justfile).
type FixtureUser = { id: string; cooperative_id: string | null; name: string; phone_e164: string; role: string; password: string; is_active: boolean };
const fixture = JSON.parse(readFileSync(FIXTURE, "utf8")) as { users: FixtureUser[] };
const demoAccounts = fixture.users.map(({ id, cooperative_id, name, phone_e164, role, password, is_active }) => ({
  id, cooperative_id, name, phone_e164, role, password, is_active,
}));

// ---------------------------------------------------------------------------------------
// getCatchWeeklySeries has only a 3-week inline example; the Beranda chart needs 9 weeks
// (W03). Build the series from fixtures history.catch_weekly (weeks relative to the
// OverviewDemo week: 0 = 2026-W51, -8 = 2026-W43). Week 0 in the fixture is the state
// *before* the demo step (S1 = 0), so this week's values come from OverviewDemo.points.
// ---------------------------------------------------------------------------------------
type OverviewPoint = { id: string; code: string; is_simulated: boolean; catch: { week_to_date: number } | null };
type OverviewExample = { catch: { week: string; threshold: number }; points: OverviewPoint[] };
type CatchHistory = { points: string[]; weeks: { week: number; values: number[] }[] };

function shiftIsoWeek(week: string, delta: number): string {
  const [, y, w] = /^(\d{4})-W(\d{2})$/.exec(week)!.map(Number);
  const jan4 = Date.UTC(y, 0, 4);
  const monday = jan4 - ((new Date(jan4).getUTCDay() + 6) % 7) * 86_400_000 + (w - 1 + delta) * 7 * 86_400_000;
  // ISO week of that Monday: the year of its Thursday.
  const thursday = new Date(monday + 3 * 86_400_000);
  const year = thursday.getUTCFullYear();
  const firstThursday = Date.UTC(year, 0, 4);
  const firstMonday = firstThursday - ((new Date(firstThursday).getUTCDay() + 6) % 7) * 86_400_000;
  const n = Math.round((monday - firstMonday) / (7 * 86_400_000)) + 1;
  return `${year}-W${String(n).padStart(2, "0")}`;
}

function buildCatchWeeklySeries() {
  const overview = named.OverviewDemo.value as OverviewExample;
  const history = (JSON.parse(readFileSync(FIXTURE, "utf8")) as { history: { catch_weekly: CatchHistory } }).history.catch_weekly;
  const weeks = [...history.weeks].sort((a, b) => a.week - b.week);
  const sentinels = history.points.map((code, i) => {
    const point = overview.points.find((p) => p.code === code);
    if (!point?.catch) throw new Error(`gen-mocks: ${code} is not a sentinel in OverviewDemo`);
    return {
      monitoring_point_id: point.id,
      code,
      is_simulated: point.is_simulated,
      values: weeks.map((w) => (w.week === 0 ? point.catch!.week_to_date : w.values[i])),
    };
  });
  const average = weeks.map((_, wi) => {
    const vals = sentinels.map((s) => s.values[wi]);
    return vals.reduce((a, b) => a + b, 0) / vals.length;
  });
  const series = {
    threshold: overview.catch.threshold,
    weeks: weeks.map((w) => shiftIsoWeek(overview.catch.week, w.week)),
    average,
    sentinels,
  };
  const problems = validate(series, { $ref: "#/components/schemas/CatchWeeklySeries" }, spec.components.schemas);
  if (problems.length) throw new Error(`gen-mocks: CatchWeeklySeries from fixtures is not valid:\n${problems.join("\n")}`);
  return series;
}

// ---------------------------------------------------------------------------------------
// listAlerts (W04 langkah 1). The contract example has 1 alert, OverviewDemo has 3 open ones,
// already shaped as AlertSummary: the "Terbuka" tab serves those. "Selesai" comes from the
// resolved alerts in fixtures alerts[], mapped field by field (nothing invented); times use
// the fixture markers relative to T, whose ISO week is OverviewDemo.catch.week.
// ---------------------------------------------------------------------------------------
type FixtureAlert = {
  id: string;
  type: string;
  level: string;
  status: string;
  title: string;
  block_id: string | null;
  monitoring_point_id: string | null;
  evidence: { simulated_points?: string[] };
  opened_at: unknown;
  last_triggered_at: unknown;
  trigger_count: number;
};
type FixtureAll = {
  alerts: FixtureAlert[];
  blocks: { id: string; code: string }[];
  monitoring_points: { id: string; code: string }[];
};

/** UTC offset in hours of the cooperative zones the fixture uses (no DST in Indonesia). */
const TZ_OFFSET_H: Record<string, number> = { "Asia/Jakarta": 7, "Asia/Pontianak": 7, "Asia/Makassar": 8, "Asia/Jayapura": 9 };

function buildAlertLists() {
  const overview = named.OverviewDemo.value as {
    cooperative: { timezone: string };
    catch: { week: string };
    open_alerts: { items: unknown[] };
  };
  const fx = JSON.parse(readFileSync(FIXTURE, "utf8")) as FixtureAll;
  const offset = TZ_OFFSET_H[overview.cooperative.timezone];
  if (offset === undefined) throw new Error(`gen-mocks: unknown time zone ${overview.cooperative.timezone}`);
  const [, y, w] = /^(\d{4})-W(\d{2})$/.exec(overview.catch.week)!.map(Number);
  const jan4 = Date.UTC(y, 0, 4);
  const mondayT = jan4 - ((new Date(jan4).getUTCDay() + 6) % 7) * 86_400_000 + (w - 1) * 7 * 86_400_000;

  /** `{"$at": {week, weekday, time}}` → UTC ISO; other markers are refused (not guessed). */
  function at(marker: unknown): string {
    const spec = (marker as { $at?: { week?: number; weekday?: number; time?: string } }).$at;
    if (!spec || spec.week === undefined || spec.weekday === undefined || !spec.time) {
      throw new Error(`gen-mocks: unsupported time marker ${JSON.stringify(marker)}`);
    }
    const [hh, mm] = spec.time.split(":").map(Number);
    const local = mondayT + (spec.week * 7 + spec.weekday - 1) * 86_400_000 + (hh * 60 + mm) * 60_000;
    return new Date(local - offset * 3_600_000).toISOString().replace(".000Z", "Z");
  }
  const code = (list: { id: string; code: string }[], id: string | null) => (id ? list.find((x) => x.id === id)!.code : null);

  const resolved = fx.alerts
    .filter((a) => a.status === "resolved")
    .map((a) => ({
      id: a.id,
      type: a.type,
      level: a.level,
      status: a.status,
      title: a.title,
      block_code: code(fx.blocks, a.block_id),
      monitoring_point_code: code(fx.monitoring_points, a.monitoring_point_id),
      opened_at: at(a.opened_at),
      last_triggered_at: at(a.last_triggered_at),
      trigger_count: a.trigger_count,
      involves_simulated: (a.evidence.simulated_points ?? []).length > 0,
    }));
  const lists = { open: overview.open_alerts.items, resolved };
  for (const [tab, items] of Object.entries(lists)) {
    const problems = validate({ items, next_before: null }, { $ref: "#/components/schemas/AlertList" }, spec.components.schemas);
    if (problems.length) throw new Error(`gen-mocks: alert list "${tab}" is not valid:\n${problems.join("\n")}`);
  }
  return lists;
}

const out = {
  $comment: "GENERATED by scripts/gen-mocks.ts from contracts/openapi.yaml and fixtures/demo/cooperative.json. Do not edit.",
  contractVersion: spec.info.version,
  examples: Object.fromEntries(Object.entries(named).map(([k, v]) => [k, v.value])),
  operations,
  notMocked: missing,
  operationRoles,
  demoAccounts,
  catchWeeklySeries: buildCatchWeeklySeries(),
  alertLists: buildAlertLists(),
};
writeFileSync(OUT, JSON.stringify(out, null, 2) + "\n");
console.log(`gen-mocks: ${operations.length} operations, not mocked: ${missing.length} (P0: ${missing.filter((m) => m.priority === "P0").length})`);
