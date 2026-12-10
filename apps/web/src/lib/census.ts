import { z } from "zod";
import type { CensusSurveyCreate } from "@/lib/api/client";

const count = (label: string) =>
  z
    .number({ error: `${label}: isi dengan angka` })
    .int({ error: `${label}: harus bilangan bulat` })
    .min(0, { error: `${label}: tidak boleh negatif` });

/**
 * Client-side validation of CensusSurveyCreate (raw numbers, K24). Mirrors the server
 * rules in docs/03: palms_attacked ≤ palms_observed, fronds_damaged ≤ fronds_observed.
 * `id` and `client_created_at` are added by buildCensusPayload, not typed by the officer.
 */
const censusFields = z.object({
  block_id: z.uuid({ error: "Pilih blok" }),
  surveyed_at: z.iso.date({ error: "Isi tanggal sensus" }),
  palms_observed: count("Pokok diamati"),
  palms_attacked: count("Pokok terserang"),
  area_observed_ha: z
    .number({ error: "Luas diamati: isi dengan angka" })
    .gt(0, { error: "Luas diamati harus lebih dari 0 ha" }),
  fronds_observed: count("Pelepah diamati"),
  fronds_damaged: count("Pelepah rusak"),
  notes: z.string().max(2000, { error: "Catatan paling panjang 2000 huruf" }).nullable(),
});

const palmsRule = {
  check: (v: { palms_attacked: number; palms_observed: number }) => v.palms_attacked <= v.palms_observed,
  params: { path: ["palms_attacked"], error: "Pokok terserang tidak boleh lebih banyak dari pokok diamati" },
};
const frondsRule = {
  check: (v: { fronds_damaged: number; fronds_observed: number }) => v.fronds_damaged <= v.fronds_observed,
  params: { path: ["fronds_damaged"], error: "Pelepah rusak tidak boleh lebih banyak dari pelepah diamati" },
};

export const censusFormSchema = censusFields.refine(palmsRule.check, palmsRule.params).refine(frondsRule.check, frondsRule.params);

/**
 * The same rules split per step of /sensus/isi (L-C1–L-C3), so a cross-field rule such as
 * "terserang ≤ diamati" shows on the step that asks for both numbers, before the later
 * steps are filled. Step 4 (periksa) runs the whole censusFormSchema.
 */
export const censusStepSchemas = [
  censusFields.pick({ block_id: true, surveyed_at: true }),
  censusFields.pick({ palms_observed: true, palms_attacked: true }).refine(palmsRule.check, palmsRule.params),
  censusFields
    .pick({ area_observed_ha: true, fronds_observed: true, fronds_damaged: true })
    .refine(frondsRule.check, frondsRule.params),
] as const;

export const CENSUS_STEP_COUNT = 4;
export type CensusField = keyof z.infer<typeof censusFields>;

/** Step (0-based) that asks for a field; notes and unknown fields go to the check step. */
export function stepOfField(field: string): number {
  const name = field.split(/[.[\]]/).filter(Boolean).pop() ?? field;
  const i = censusStepSchemas.findIndex((s) => name in s.shape);
  return i === -1 ? CENSUS_STEP_COUNT - 1 : i;
}

/** First message per field of a failed parse ({ palms_attacked: "Pokok terserang …" }). */
export function fieldErrors(error: z.ZodError): Partial<Record<string, string>> {
  const out: Partial<Record<string, string>> = {};
  for (const issue of error.issues) {
    const key = String(issue.path[0] ?? "");
    if (key && !out[key]) out[key] = issue.message;
  }
  return out;
}

/**
 * Typed number text → number: "136" → 136, "1,5" → 1.5 (comma decimal), "" → NaN (so the
 * schema says "isi dengan angka"). Anything that is not a plain number is NaN too.
 */
export function parseNumberText(text: string): number {
  const t = text.trim().replace(",", ".");
  return /^\d+(\.\d+)?$/.test(t) ? Number(t) : Number.NaN;
}

/**
 * Preview of the server formulas (docs/03): attacked_palms_per_ha = palms_attacked /
 * area_observed_ha; damaged_frond_pct = fronds_damaged / fronds_observed × 100, null when no
 * fronds were observed. Display only: the stored values come from the server response.
 */
export function censusPreview(v: Pick<CensusFormValues, "palms_attacked" | "area_observed_ha" | "fronds_damaged" | "fronds_observed">) {
  return {
    attacked_palms_per_ha: v.palms_attacked / v.area_observed_ha,
    damaged_frond_pct: v.fronds_observed > 0 ? (v.fronds_damaged / v.fronds_observed) * 100 : null,
  };
}

export type CensusFormValues = z.infer<typeof censusFormSchema>;

/** `id` is generated on the phone once per form, so a resend is idempotent (409 only if content differs). */
export function buildCensusPayload(values: CensusFormValues, id: string, now: Date): CensusSurveyCreate {
  return { ...values, notes: values.notes?.trim() ? values.notes.trim() : null, id, client_created_at: now.toISOString() };
}

// Compile-time guard: the form fields must stay a subset of the contract type.
type _FormMatchesContract = CensusFormValues extends Omit<CensusSurveyCreate, "id" | "client_created_at"> ? true : never;
export const _formMatchesContract: _FormMatchesContract = true;
