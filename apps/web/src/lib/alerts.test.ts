import { describe, expect, it } from "vitest";
import { contract } from "@/mocks/handlers";
import { alertIdFromPath, alertMetric, evidencePoints, metricSentence, type AlertDetail } from "./alerts";

const catchDetail = contract.examples.AlertDetailCatchYellow as AlertDetail;

describe("alertMetric (evidence shapes of docs/04 Bagian 4)", () => {
  it("catch_yellow: 10,3 / batas 10 from AlertDetailCatchYellow", () => {
    expect(alertMetric("catch_yellow", catchDetail.evidence)).toEqual({ value: 10.25, limit: 10, unit: "ekor per perangkap", text: "10,3" });
    expect(metricSentence("catch_yellow", catchDetail.evidence)).toBe("Rata-rata 4 perangkap minggu ini. Paling banyak di S1: 13 ekor.");
    expect(evidencePoints(catchDetail.evidence).map((p) => [p.code, p.catch, p.simulated])).toEqual([
      ["S1", 13, false], ["S2", 9, true], ["S3", 10, true], ["S4", 9, true],
    ]);
  });

  it("census_red: the 04 §4.3 example → 6,0 pokok terserang per ha / batas 5", () => {
    const evidence = {
      surveyed_at: "2026-12-16", damaged_frond_pct: null, attacked_palms_per_ha: 6.0,
      triggered_by: ["attacked_palms_per_ha"], thresholds: { census_red_frond_pct: 5, census_red_palms_per_ha: 5 },
    };
    expect(alertMetric("census_red", evidence)).toMatchObject({ text: "6,0", limit: 5, unit: "pokok terserang per ha" });
  });

  it("peat_water_low: the 04 §4.4 example → last reading 37 cm / batas 40", () => {
    const evidence = {
      readings: [{ measured_at: "2026-12-16T09:20:05+07:00", depth_cm: 36.0 }, { measured_at: "2026-12-16T09:20:10+07:00", depth_cm: 37.0 }],
      zone: "near_limit", thresholds: { peat_max_depth_cm: 40, peat_warning_margin_cm: 5, peat_confirm_readings: 2 },
    };
    expect(alertMetric("peat_water_low", evidence)).toMatchObject({ text: "37", limit: 40 });
  });

  it("missing fields show nothing instead of a guess", () => {
    expect(alertMetric("catch_yellow", {})).toBeNull();
    expect(alertMetric("device_offline", { anything: 1 })).toBeNull();
    expect(evidencePoints({ points: [{ code: "S1" }] })).toEqual([]);
  });

  it("alertIdFromPath", () => {
    expect(alertIdFromPath("/dasbor/peringatan/abc")).toBe("abc");
    expect(alertIdFromPath("/dasbor/peringatan")).toBeNull();
  });
});
