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
