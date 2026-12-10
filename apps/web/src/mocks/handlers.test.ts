import { describe, expect, it } from "vitest";
import { contract } from "./handlers";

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
