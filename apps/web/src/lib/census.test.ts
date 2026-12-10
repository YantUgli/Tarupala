import { describe, expect, it } from "vitest";
import { contract } from "@/mocks/handlers";
import { buildCensusPayload, censusFormSchema, censusPreview, censusStepSchemas, parseNumberText, stepOfField } from "./census";

const op = contract.operations.find((o) => o.operationId === "submitCensusSurvey")!;
const demo = contract.examples.CensusSurveyDemo as Record<string, unknown>;

const valid = {
  block_id: demo.block_id as string,
  surveyed_at: demo.surveyed_at as string,
  palms_observed: demo.palms_observed as number,
  palms_attacked: demo.palms_attacked as number,
  area_observed_ha: demo.area_observed_ha as number,
  fronds_observed: demo.fronds_observed as number,
  fronds_damaged: demo.fronds_damaged as number,
  notes: demo.notes as string,
};

describe("censusFormSchema", () => {
  it("accepts the contract demo survey", () => {
    expect(op.status).toBe(201);
    expect(censusFormSchema.safeParse(valid).success).toBe(true);
  });

  it("rejects palms_attacked > palms_observed", () => {
    const r = censusFormSchema.safeParse({ ...valid, palms_observed: 5, palms_attacked: 6 });
    expect(r.success).toBe(false);
    expect(r.error!.issues[0].path).toEqual(["palms_attacked"]);
  });

  it("rejects fronds_damaged > fronds_observed", () => {
    const r = censusFormSchema.safeParse({ ...valid, fronds_observed: 2, fronds_damaged: 3 });
    expect(r.success).toBe(false);
    expect(r.error!.issues[0].path).toEqual(["fronds_damaged"]);
  });

  it("rejects empty numbers, negatives and zero area", () => {
    expect(censusFormSchema.safeParse({ ...valid, palms_observed: Number.NaN }).success).toBe(false);
    expect(censusFormSchema.safeParse({ ...valid, palms_attacked: -1 }).success).toBe(false);
    expect(censusFormSchema.safeParse({ ...valid, area_observed_ha: 0 }).success).toBe(false);
  });
});

describe("buildCensusPayload", () => {
  it("adds the phone-generated id and client time", () => {
    const p = buildCensusPayload({ ...valid, notes: "  " }, "e0000000-0000-4000-8000-000000000009", new Date("2026-12-16T02:14:00Z"));
    expect(p.id).toBe("e0000000-0000-4000-8000-000000000009");
    expect(p.client_created_at).toBe("2026-12-16T02:14:00.000Z");
    expect(p.notes).toBeNull();
  });
});

describe("census steps (W05)", () => {
  it("each step checks only its own fields, cross-field rules on the step that asks both", () => {
    expect(censusStepSchemas[0].safeParse({ block_id: valid.block_id, surveyed_at: valid.surveyed_at }).success).toBe(true);
    const palms = censusStepSchemas[1].safeParse({ palms_observed: 5, palms_attacked: 6 });
    expect(palms.error!.issues[0].path).toEqual(["palms_attacked"]);
    const fronds = censusStepSchemas[2].safeParse({ area_observed_ha: 1, fronds_observed: 2, fronds_damaged: 3 });
    expect(fronds.error!.issues[0].path).toEqual(["fronds_damaged"]);
  });

  it("stepOfField maps API field paths to a step", () => {
    expect(stepOfField("block_id")).toBe(0);
    expect(stepOfField("palms_attacked")).toBe(1);
    expect(stepOfField("body.fronds_damaged")).toBe(2);
    expect(stepOfField("notes")).toBe(3);
    expect(stepOfField("client_created_at")).toBe(3);
  });

  it("parseNumberText: comma decimals, empty and junk are NaN", () => {
    expect(parseNumberText("136")).toBe(136);
    expect(parseNumberText(" 1,5 ")).toBe(1.5);
    expect(parseNumberText("")).toBeNaN();
    expect(parseNumberText("-1")).toBeNaN();
    expect(parseNumberText("1e3")).toBeNaN();
  });

  it("censusPreview: the 03 formulas (CensusSurveyDemo → 6 per ha, no frond pct)", () => {
    expect(censusPreview(valid)).toEqual({ attacked_palms_per_ha: 6, damaged_frond_pct: null });
    expect(censusPreview({ ...valid, fronds_observed: 4, fronds_damaged: 1 }).damaged_frond_pct).toBe(25);
  });
});
