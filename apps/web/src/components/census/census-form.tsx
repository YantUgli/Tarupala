"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { CircleAlert } from "lucide-react";
import { useState } from "react";
import { useForm, type FieldError } from "react-hook-form";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api/client";
import { useBlocks } from "@/lib/api/queries";
import { buildCensusPayload, censusFormSchema, type CensusFormValues } from "@/lib/census";
import { fmtDate, localDate } from "@/lib/format";
import { uuidv4 } from "@/lib/uuid";

const inputClass =
  "h-12 w-full rounded-md border border-input bg-card px-3 text-body tabular focus-visible:outline-2 focus-visible:outline-ring";

/** Errors are neutral (foreground + icon): yellow/red are reserved for alert levels. */
function ErrorText({ error, id }: { error?: FieldError; id: string }) {
  if (!error?.message) return null;
  return (
    <p id={id} role="alert" className="mt-1 flex items-start gap-1.5 text-label text-foreground">
      <CircleAlert aria-hidden className="mt-0.5 size-4 shrink-0" />
      {error.message}
    </p>
  );
}

type NumberField = "palms_observed" | "palms_attacked" | "area_observed_ha" | "fronds_observed" | "fronds_damaged";
const NUMBER_FIELDS: { name: NumberField; label: string; decimal?: boolean }[] = [
  { name: "palms_observed", label: "Pokok diamati" },
  { name: "palms_attacked", label: "Pokok terserang" },
  { name: "area_observed_ha", label: "Luas diamati (ha)", decimal: true },
  { name: "fronds_observed", label: "Pelepah diamati" },
  { name: "fronds_damaged", label: "Pelepah rusak" },
];

/** Plain census form (CensusSurveyCreate). Step-by-step mobile screens come later (W03+). */
export function CensusForm({ cooperativeId }: { cooperativeId: string }) {
  const blocks = useBlocks(cooperativeId);
  const [surveyId, setSurveyId] = useState(uuidv4);
  const [result, setResult] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<CensusFormValues>({
    resolver: zodResolver(censusFormSchema),
    defaultValues: { surveyed_at: localDate(new Date().toISOString()), notes: null },
  });

  async function onSubmit(values: CensusFormValues) {
    setResult(null);
    // Same surveyId on retry → server answers 200 with the stored survey (idempotent).
    const { data, response } = await api.POST("/cooperatives/{cooperative_id}/census-surveys", {
      params: { path: { cooperative_id: cooperativeId } },
      body: buildCensusPayload(values, surveyId, new Date()),
    });
    if (data) {
      setResult(`Tersimpan: sensus blok ${data.block_code}, ${fmtDate(data.surveyed_at)}.`);
      setSurveyId(uuidv4());
      reset();
    } else {
      setResult(`Belum terkirim (kode ${response.status}). Tekan Kirim lagi; isian tidak akan tercatat dua kali.`);
    }
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="max-w-md space-y-4 rounded-lg border border-border bg-card p-4">
      <div>
        <label htmlFor="block_id" className="mb-1 block text-label">
          Blok
        </label>
        <select id="block_id" className={inputClass} aria-describedby="block_id-error" {...register("block_id")} defaultValue="">
          <option value="" disabled>
            {blocks.isPending ? "Memuat blok…" : "Pilih blok"}
          </option>
          {blocks.data?.items.map((b) => (
            <option key={b.id} value={b.id}>
              {b.code} · {b.name}
            </option>
          ))}
        </select>
        <ErrorText id="block_id-error" error={errors.block_id} />
      </div>

      <div>
        <label htmlFor="surveyed_at" className="mb-1 block text-label">
          Tanggal sensus
        </label>
        <input id="surveyed_at" type="date" className={inputClass} {...register("surveyed_at")} />
        <ErrorText id="surveyed_at-error" error={errors.surveyed_at} />
      </div>

      {NUMBER_FIELDS.map((f) => (
        <div key={f.name}>
          <label htmlFor={f.name} className="mb-1 block text-label">
            {f.label}
          </label>
          <input
            id={f.name}
            type="number"
            inputMode={f.decimal ? "decimal" : "numeric"}
            step={f.decimal ? "any" : 1}
            min={0}
            className={inputClass}
            aria-invalid={Boolean(errors[f.name])}
            aria-describedby={`${f.name}-error`}
            {...register(f.name, { valueAsNumber: true })}
          />
          <ErrorText id={`${f.name}-error`} error={errors[f.name]} />
        </div>
      ))}

      <div>
        <label htmlFor="notes" className="mb-1 block text-label">
          Catatan (boleh kosong)
        </label>
        <textarea id="notes" rows={3} className={`${inputClass} h-auto py-2`} {...register("notes")} />
        <ErrorText id="notes-error" error={errors.notes} />
      </div>

      <Button type="submit" disabled={isSubmitting} className="w-full">
        {isSubmitting ? "Mengirim…" : "Kirim sensus"}
      </Button>
      {result && (
        <p role="status" className="text-body">
          {result}
        </p>
      )}
    </form>
  );
}
