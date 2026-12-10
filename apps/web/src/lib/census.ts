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
export const censusFormSchema = z
  .object({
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
  })
  .refine((v) => v.palms_attacked <= v.palms_observed, {
    path: ["palms_attacked"],
    error: "Pokok terserang tidak boleh lebih banyak dari pokok diamati",
  })
  .refine((v) => v.fronds_damaged <= v.fronds_observed, {
    path: ["fronds_damaged"],
    error: "Pelepah rusak tidak boleh lebih banyak dari pelepah diamati",
  });

export type CensusFormValues = z.infer<typeof censusFormSchema>;

/** `id` is generated on the phone once per form, so a resend is idempotent (409 only if content differs). */
export function buildCensusPayload(values: CensusFormValues, id: string, now: Date): CensusSurveyCreate {
  return { ...values, notes: values.notes?.trim() ? values.notes.trim() : null, id, client_created_at: now.toISOString() };
}

// Compile-time guard: the form fields must stay a subset of the contract type.
type _FormMatchesContract = CensusFormValues extends Omit<CensusSurveyCreate, "id" | "client_created_at"> ? true : never;
export const _formMatchesContract: _FormMatchesContract = true;
