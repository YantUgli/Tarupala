import { describe, expect, it } from "vitest";
import { api } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { contract, demoMe, mockSession } from "./handlers";

type Me = components["schemas"]["Me"];

const coop = (contract.examples.OverviewDemo as { cooperative: { id: string } }).cooperative.id;
const alertId = (contract.examples.AlertDetailCatchYellow as { id: string }).id;

function keysDeep(v: unknown): unknown {
  if (Array.isArray(v)) return v.map(keysDeep);
  if (v && typeof v === "object") return Object.fromEntries(Object.entries(v).sort().map(([k, x]) => [k, keysDeep(x) ?? typeof x]));
  return null;
}

describe("contract mocks", () => {
  it("cover every P0 operation of the contract", () => {
    const p0 = contract.operations.filter((o) => o.priority === "P0").map((o) => o.operationId);
    expect(p0).toEqual(
      expect.arrayContaining([
        "getOverview", "getMe", "login", "logout", "listAlerts", "getAlert", "submitCensusSurvey",
        "listNotifications", "getMonthlyReportData", "getSettings", "listBlocks", "listMonitoringPoints",
        "setMonitoringPointSource", "listDevices", "resetDemo", "injectDemoReading", "getCatchWeeklySeries",
      ]),
    );
    expect(contract.notMocked.filter((m) => m.priority === "P0")).toEqual([]);
  });
});

describe("demo accounts (W02 langkah 7)", () => {
  it("one per role, names from fixtures users[]", () => {
    expect(Object.fromEntries(Object.entries(demoMe).map(([role, me]) => [role, me.user.name]))).toEqual({
      tarupala_admin: "Admin Tarupala",
      manager: "Pengurus Contoh",
      ics_officer: "Petugas ICS Contoh",
      field_officer: "Petugas Lapangan Contoh",
    });
  });

  it("every Me has the shape of the contract example MeManager (schema Me)", () => {
    const manager = contract.examples.MeManager as Me;
    expect(demoMe.manager).toEqual(manager);
    for (const me of Object.values(demoMe)) {
      // Same fields and value types as MeManager; cooperative_id may be null only for the admin.
      const shape = keysDeep(me) as { user: Record<string, unknown> };
      const expected = keysDeep(manager) as { user: Record<string, unknown> };
      if (me.user.role === "tarupala_admin") {
        expect(me.user.cooperative_id).toBeNull();
        expect({ ...shape.user, cooperative_id: "string" }).toEqual(expected.user);
      } else {
        expect(shape).toEqual(expected);
      }
    }
  });
});

describe("mock session follows x-roles", () => {
  it("login: wrong password → 401 invalid_credentials; right one → Me of that role", async () => {
    const bad = await api.POST("/auth/login", { body: { phone_e164: "+6281200000004", password: "salah" } });
    expect(bad.response.status).toBe(401);
    const ok = await api.POST("/auth/login", { body: { phone_e164: "+6281200000004", password: "petugas-peragaan" } });
    expect(ok.data?.user.role).toBe("field_officer");
    expect((await api.GET("/auth/me")).data?.user.name).toBe("Petugas Lapangan Contoh");
  });

  it("no session → 401; role outside x-roles → 403; logout ends the session", async () => {
    expect((await api.GET("/auth/me")).response.status).toBe(401);
    mockSession.set("field_officer");
    const forbidden = await api.GET("/cooperatives/{cooperative_id}/notifications", { params: { path: { cooperative_id: coop } } });
    expect(forbidden.response.status).toBe(403);
    expect((await api.POST("/auth/logout")).response.status).toBe(204);
    expect((await api.GET("/auth/me")).response.status).toBe(401);
  });

  it("K46: field officers get empty message lists from getOverview and getAlert", async () => {
    mockSession.set("manager");
    const asManager = await api.GET("/cooperatives/{cooperative_id}/overview", { params: { path: { cooperative_id: coop } } });
    expect(asManager.data?.latest_notifications.length).toBeGreaterThan(0);

    mockSession.set("field_officer");
    const overview = await api.GET("/cooperatives/{cooperative_id}/overview", { params: { path: { cooperative_id: coop } } });
    expect(overview.data?.latest_notifications).toEqual([]);
    const alert = await api.GET("/cooperatives/{cooperative_id}/alerts/{alert_id}", {
      params: { path: { cooperative_id: coop, alert_id: alertId } },
    });
    expect(alert.data?.notifications).toEqual([]);
  });
});

describe("CSRF rule (01 §7, K47)", () => {
  it("MSW refuses a POST without Content-Type with 422 validation_error, like the API", async () => {
    mockSession.set("manager");
    const raw = await fetch(new URL("/api/v1/auth/logout", window.location.origin), { method: "POST", credentials: "include" });
    expect(raw.status).toBe(422);
    const body = (await raw.json()) as { code: string; errors: { field: string }[] };
    expect(body.code).toBe("validation_error");
    expect(body.errors[0].field).toBe("Content-Type");
    expect(mockSession.get()).toBe("manager");
  });

  it("the API client adds Content-Type: application/json to bodiless non-GET calls", async () => {
    mockSession.set("manager");
    expect((await api.POST("/auth/logout")).response.status).toBe(204);
    expect(mockSession.get()).toBeNull();
  });
});

describe("listAlerts / getAlert mocks (W04 langkah 1–2)", () => {
  it("Terbuka = OverviewDemo.open_alerts.items; Selesai = the resolved fixture alert", async () => {
    mockSession.set("manager");
    const open = await api.GET("/cooperatives/{cooperative_id}/alerts", {
      params: { path: { cooperative_id: coop }, query: { status: ["open", "acknowledged"] } },
    });
    const overview = contract.examples.OverviewDemo as { open_alerts: { items: { id: string }[] } };
    expect(open.data?.items.map((a) => a.id).sort()).toEqual(overview.open_alerts.items.map((a) => a.id).sort());
    const done = await api.GET("/cooperatives/{cooperative_id}/alerts", {
      params: { path: { cooperative_id: coop }, query: { status: ["resolved"] } },
    });
    expect(done.data?.items.map((a) => a.id)).toEqual(["a0000000-0000-4000-8000-0000000000f1"]);
  });

  it("pages with limit + before", async () => {
    mockSession.set("manager");
    const get = (before?: string) =>
      api.GET("/cooperatives/{cooperative_id}/alerts", {
        params: { path: { cooperative_id: coop }, query: { status: ["open"], limit: 2, before } },
      });
    const p1 = (await get()).data!;
    expect(p1.items).toHaveLength(2);
    expect(p1.next_before).toBe(p1.items[1].opened_at);
    // OverviewDemo has 4 open items since 1.0.4 (K49: info a…00f2), so 2 + 2.
    const p2 = (await get(p1.next_before!)).data!;
    expect(p2.items).toHaveLength(2);
    expect(p2.next_before).toBeNull();
  });

  it("getAlert: the contract examples for a…0001–0003 (K48), 404 not_found for alerts without one", async () => {
    mockSession.set("manager");
    const get = (alert_id: string) =>
      api.GET("/cooperatives/{cooperative_id}/alerts/{alert_id}", { params: { path: { cooperative_id: coop, alert_id } } });
    expect((await get(alertId)).data?.id).toBe(alertId);
    expect((await get("a0000000-0000-4000-8000-000000000002")).data?.type).toBe("census_red");
    expect((await get("a0000000-0000-4000-8000-000000000003")).data?.type).toBe("peat_water_low");
    const missing = await get("a0000000-0000-4000-8000-0000000000ff");
    expect(missing.response.status).toBe(404);
    expect((missing.error as { code: string }).code).toBe("not_found");
  });
});

describe("submitCensusSurvey mock (W05 langkah 6)", () => {
  const demo = contract.examples.CensusSurveyDemo as components["schemas"]["CensusSurvey"];
  const body: components["schemas"]["CensusSurveyCreate"] = {
    id: demo.id,
    block_id: demo.block_id,
    surveyed_at: demo.surveyed_at,
    palms_observed: demo.palms_observed,
    palms_attacked: demo.palms_attacked,
    area_observed_ha: demo.area_observed_ha,
    fronds_observed: demo.fronds_observed,
    fronds_damaged: demo.fronds_damaged,
    notes: demo.notes,
    client_created_at: demo.client_created_at,
  };
  const post = (b: typeof body) =>
    api.POST("/cooperatives/{cooperative_id}/census-surveys", { params: { path: { cooperative_id: coop } }, body: b });

  it("201 with CensusSurveyDemo, then 200 with the same survey for the same id", async () => {
    mockSession.set("field_officer");
    const first = await post(body);
    expect(first.response.status).toBe(201);
    expect(first.data).toEqual(demo);
    const again = await post(body);
    expect(again.response.status).toBe(200);
    expect(again.data).toEqual(demo);
  });

  it("409 census_id_conflict for the same id with other numbers", async () => {
    mockSession.set("field_officer");
    await post(body);
    const other = await post({ ...body, palms_attacked: 7 });
    expect(other.response.status).toBe(409);
    expect((other.error as { code: string }).code).toBe("census_id_conflict");
  });

  it("422 errors[] when palms_attacked > palms_observed gets past the client", async () => {
    mockSession.set("field_officer");
    const bad = await post({ ...body, palms_observed: 5, palms_attacked: 6 });
    expect(bad.response.status).toBe(422);
    expect(bad.error).toMatchObject({ code: "validation_error", errors: [{ field: "palms_attacked" }] });
  });

  it("formulas of 03 for other numbers; 401 without a session", async () => {
    mockSession.set("manager");
    const r = await post({ ...body, id: "e0000000-0000-4000-8000-0000000000aa", palms_attacked: 3, area_observed_ha: 0.5, fronds_observed: 4, fronds_damaged: 1 });
    expect(r.data).toMatchObject({ attacked_palms_per_ha: 6, damaged_frond_pct: 25, block_code: "B3" });
    mockSession.set(null);
    expect((await post(body)).response.status).toBe(401);
  });
});
