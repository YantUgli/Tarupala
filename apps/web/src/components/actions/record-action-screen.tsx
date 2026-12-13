"use client";

import { CircleCheck, Plus } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useState } from "react";
import { ErrorLine } from "@/components/states/error-line";
import { PageSkeleton } from "@/components/states/skeleton";
import { Button, buttonVariants } from "@/components/ui/button";
import { alertHref, alertText } from "@/lib/alerts";
import { ApiError } from "@/lib/api/client";
import { useAlert, useBlocks, useCreateAction, useOverview } from "@/lib/api/queries";
import { parseNumberText } from "@/lib/census";
import { ACTION_BUTTON_WORD, type ActionType } from "@/lib/actions";
import { fmtNum, fromLocalInput, toLocalInput } from "@/lib/format";
import { homeFor } from "@/lib/nav";
import { useSession } from "@/lib/session/context";
import { cn } from "@/lib/utils";
import { ActionTypePicker, QuantityAndTime } from "./action-fields";

type Errors = Partial<Record<"type" | "note" | "quantity" | "performed_at" | "form", string>>;

function recordError(e: unknown): string {
  if (e instanceof ApiError) {
    if (e.status === 422 && e.detail) return e.detail;
    if (e.status === 403) return "Peran Anda tidak boleh mencatat tindakan.";
    if (e.status === 0) return "Belum tersambung ke server. Isian tetap di layar, coba simpan lagi sebentar.";
  }
  return "Belum bisa disimpan. Coba lagi sebentar.";
}

/**
 * L-A4 Catat hasil cek (v3 13): big labelled buttons for the jenis tindakan, the block, a note,
 * and a fold for jumlah + satuan + waktu. One column, one hand. From an alert the alert_id and
 * its block are filled in; without one the block may be "Semua blok" (block_id null).
 * Saved straight to the server; the offline queue is for census only (W08).
 */
export function RecordActionScreen() {
  const { me, cooperative } = useSession();
  const alertId = useSearchParams().get("alert");
  const alert = useAlert(cooperative.id, alertId ?? undefined);
  const blocks = useBlocks(cooperative.id);
  const overview = useOverview(cooperative.id);
  const create = useCreateAction(cooperative.id);
  const tz = cooperative.timezone;

  const [type, setType] = useState<ActionType | null>(null);
  // undefined = not touched: follows the alert's block once it has loaded.
  const [blockPick, setBlockPick] = useState<string | null | undefined>(undefined);
  const [note, setNote] = useState("");
  const [more, setMore] = useState(false);
  const [quantity, setQuantity] = useState("");
  const [unit, setUnit] = useState("");
  const [time, setTime] = useState(() => toLocalInput(new Date().toISOString(), tz));
  const [errors, setErrors] = useState<Errors>({});
  const [saved, setSaved] = useState<{ type: ActionType } | null>(null);

  const waitingForAlert = Boolean(alertId) && alert.isPending;
  const blockId = blockPick !== undefined ? blockPick : (alert.data?.block_id ?? null);
  const back = alertId ? alertHref(alertId) : homeFor(me);

  function reset() {
    setType(null);
    setBlockPick(undefined);
    setNote("");
    setMore(false);
    setQuantity("");
    setUnit("");
    setTime(toLocalInput(new Date().toISOString(), tz));
    setErrors({});
    setSaved(null);
  }

  function submit() {
    const errs: Errors = {};
    if (!type) errs.type = "Pilih jenis tindakan.";
    if (!note.trim()) errs.note = "Isi catatan singkat.";
    let q: number | null = null;
    if (quantity.trim()) {
      q = parseNumberText(quantity);
      if (Number.isNaN(q)) errs.quantity = "Jumlah: isi dengan angka, mis. 37 atau 1,5.";
    }
    const at = fromLocalInput(time, tz);
    if (!at) errs.performed_at = "Isi waktu dikerjakan.";
    setErrors(errs);
    if (Object.keys(errs).length) {
      if (errs.quantity || errs.performed_at) setMore(true);
      return;
    }
    create.mutate(
      {
        action_type: type!,
        performed_at: at!,
        alert_id: alertId,
        block_id: blockId,
        monitoring_point_id: alert.data?.monitoring_point_id ?? null,
        description: note.trim(),
        quantity: q,
        unit: unit.trim() || null,
      },
      { onSuccess: () => setSaved({ type: type! }), onError: (e) => setErrors({ form: recordError(e) }) },
    );
  }

  if (waitingForAlert) return <PageSkeleton label="Memuat…" />;

  if (saved) {
    return (
      <section data-testid="record-saved" aria-live="polite" className="mx-auto flex max-w-[560px] flex-col items-center py-6 text-center">
        <span aria-hidden className="inline-flex size-24 items-center justify-center rounded-full bg-primary-subtle text-primary">
          <CircleCheck className="size-12" />
        </span>
        <h1 className="mt-5 text-title-mobile lg:text-title">Tersimpan</h1>
        <p className="mt-2 text-body">{ACTION_BUTTON_WORD[saved.type]} sudah dicatat.</p>
        <div className="mt-8 flex w-full flex-col gap-3 lg:flex-row lg:justify-center">
          <Button onClick={reset}>Catat lagi</Button>
          <Link href={back} className={buttonVariants({ variant: "secondary" })}>
            Kembali
          </Link>
        </div>
      </section>
    );
  }

  const blockChoice = (value: string | null, label: string, sub?: string) => {
    const checked = blockId === value;
    return (
      <label
        key={value ?? "all"}
        data-testid={`record-block-${value ?? "all"}`}
        data-touch
        className={cn(
          "flex min-h-14 cursor-pointer flex-col items-center justify-center rounded-lg border px-2 py-2 text-center text-body-lg has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-ring",
          checked ? "border-primary bg-primary text-primary-foreground" : "border-input bg-card hover:bg-muted",
        )}
      >
        <input type="radio" name="record-block" checked={checked} onChange={() => setBlockPick(value)} className="sr-only" />
        {label}
        {sub && <span className={cn("text-label", checked ? "text-primary-muted-foreground" : "text-muted-foreground")}>{sub}</span>}
      </label>
    );
  };

  return (
    <form
      data-testid="record-form"
      noValidate
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
      className="mx-auto max-w-[560px] space-y-7"
    >
      <div>
        <h1 className="text-title-mobile lg:text-title">Catat hasil cek</h1>
        {alert.data && (
          <p data-testid="record-context" className="mt-1 text-body text-muted-foreground">
            Untuk peringatan: {alertText(alert.data, overview.data?.points ?? []).title}
          </p>
        )}
      </div>

      <ActionTypePicker value={type} onChange={(v) => { setType(v); setErrors((e) => ({ ...e, type: undefined })); }} error={errors.type} />

      <fieldset>
        <legend className="mb-3 text-heading">Di blok mana?</legend>
        <div className="grid grid-cols-2 gap-3">
          {blockChoice(null, "Semua blok")}
          {blocks.data?.items.map((b) => blockChoice(b.id, b.code, `${fmtNum(b.area_ha)} ha`))}
        </div>
        {blocks.isError && <p className="mt-2 text-body text-muted-foreground">Daftar blok belum bisa diambil; tindakan dicatat untuk semua blok.</p>}
      </fieldset>

      <div>
        <label htmlFor="record-note" className="block text-heading">
          Catatan
        </label>
        <p className="mt-1 text-body text-muted-foreground">Apa yang dikerjakan, singkat saja.</p>
        <textarea
          id="record-note"
          rows={3}
          value={note}
          onChange={(e) => {
            setNote(e.target.value);
            setErrors((x) => ({ ...x, note: undefined }));
          }}
          aria-invalid={Boolean(errors.note)}
          aria-describedby={errors.note ? "record-note-error" : undefined}
          className={cn(
            "mt-3 w-full rounded-lg border bg-card px-3 py-2 text-body-lg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring",
            errors.note ? "border-2 border-foreground" : "border-input",
          )}
        />
        <ErrorLine id="record-note-error" message={errors.note} />
      </div>

      <div>
        <Button
          type="button"
          variant="secondary"
          aria-expanded={more}
          aria-controls="record-more"
          onClick={() => setMore((v) => !v)}
          className="h-14 w-full justify-start"
        >
          <Plus aria-hidden className={cn("transition-transform", more && "rotate-45")} />
          Jumlah, satuan, dan waktu
        </Button>
        {more && (
          <div id="record-more" className="mt-4 rounded-lg border border-border bg-muted p-4">
            <QuantityAndTime quantity={quantity} unit={unit} time={time} onQuantity={setQuantity} onUnit={setUnit} onTime={setTime} errors={errors} />
          </div>
        )}
      </div>

      <ErrorLine testId="record-error" message={errors.form} />
      <div className="flex gap-3 [&>*]:flex-1 max-lg:sticky max-lg:bottom-[calc(4rem+1px+env(safe-area-inset-bottom))] max-lg:-mx-4 max-lg:border-t max-lg:border-border max-lg:bg-background max-lg:px-4 max-lg:py-3">
        <Link href={back} className={buttonVariants({ variant: "secondary", className: "h-14" })}>
          Batal
        </Link>
        <Button type="submit" className="h-14" disabled={create.isPending}>
          {create.isPending ? "Menyimpan…" : "Simpan"}
        </Button>
      </div>
    </form>
  );
}
