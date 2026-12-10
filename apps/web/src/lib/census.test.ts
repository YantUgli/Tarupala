import { describe, expect, it } from "vitest";
import { contract } from "@/mocks/handlers";
import { buildCensusPayload, censusFormSchema } from "./census";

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
