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
  components: { examples: Record<string, { value: Json }> };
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

const out = {
  $comment: "GENERATED by scripts/gen-mocks.ts from contracts/openapi.yaml and fixtures/demo/cooperative.json. Do not edit.",
  contractVersion: spec.info.version,
  examples: Object.fromEntries(Object.entries(named).map(([k, v]) => [k, v.value])),
  operations,
  notMocked: missing,
  operationRoles,
  demoAccounts,
};
writeFileSync(OUT, JSON.stringify(out, null, 2) + "\n");
console.log(`gen-mocks: ${operations.length} operations, not mocked: ${missing.length} (P0: ${missing.filter((m) => m.priority === "P0").length})`);
