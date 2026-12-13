"use client";

import { Plus } from "lucide-react";
import { useState } from "react";
import { ActionTypePicker, QuantityAndTime } from "@/components/actions/action-fields";
import { ErrorLine } from "@/components/states/error-line";
import { Button } from "@/components/ui/button";
import { applyQuickNote, quickNotes, type ActionType } from "@/lib/actions";
import { parseNumberText } from "@/lib/census";
import { ApiError, type Schemas } from "@/lib/api/client";
import { useResolveAlert } from "@/lib/api/queries";
import { fromLocalInput, toLocalInput } from "@/lib/format";
import { useSession } from "@/lib/session/context";
import { cn } from "@/lib/utils";

type AlertDetail = Schemas["AlertDetail"];

export const ALREADY_CLOSED_TEXT = "Peringatan ini sudah ditutup oleh orang lain.";
export const AUTO_RESOLVE_TEXT = "Pemberitahuan ini ditutup otomatis oleh sistem.";

/** A failed resolveAlert/acknowledgeAlert in a plain sentence (D04 4.0: no codes, no status numbers). */
export function followUpError(e: unknown, what: "tutup" | "tandai"): string {
  if (e instanceof ApiError) {
    if (e.status === 409) return ALREADY_CLOSED_TEXT;
    if (e.status === 403) return e.code === "auto_resolve_only" ? AUTO_RESOLVE_TEXT : "Peran Anda tidak boleh melakukan ini.";
    if (e.status === 404) return "Peringatan ini tidak ditemukan.";
    if (e.status === 422 && e.detail) return e.detail;
    if (e.status === 0) return "Belum tersambung ke server. Isian tetap di layar, coba lagi sebentar.";
  }
  return what === "tutup" ? "Peringatan belum bisa ditutup. Coba lagi sebentar." : "Belum bisa menandai. Coba lagi sebentar.";
}

/**
 * L-A3 the close form: quick notes that fill the note, the note (required), a fold "Catat juga
 * sebagai tindakan" (jenis, jumlah + satuan, waktu) sent as `action` of the same resolveAlert.
 * Phone: the whole screen under /tutup; desktop: inside the detail panel. Neutral colours.
 */
export function CloseAlertForm({ alert, onDone, onCancel }: { alert: AlertDetail; onDone: () => void; onCancel: () => void }) {
  const { cooperative } = useSession();
  const tz = cooperative.timezone;
  const resolve = useResolveAlert(cooperative.id, alert.id);
  const choices = quickNotes(alert.type, alert.level);

  const [note, setNote] = useState("");
  const [withAction, setWithAction] = useState(false);
  const [type, setType] = useState<ActionType | null>(null);
  const [quantity, setQuantity] = useState("");
  const [unit, setUnit] = useState("");
  const [time, setTime] = useState(() => toLocalInput(new Date().toISOString(), tz));
  const [errors, setErrors] = useState<Partial<Record<"note" | "type" | "quantity" | "performed_at" | "form", string>>>({});
  const [done, setDone] = useState(false);

  // Someone else closed it while this form was open (or it was opened from a stale link).
  if (alert.status === "resolved" && !done) {
    return (
      <div data-testid="close-closed" className="space-y-4">
        <ErrorLine message={ALREADY_CLOSED_TEXT} />
        <Button variant="secondary" onClick={onCancel}>
          Kembali ke rincian
        </Button>
      </div>
    );
  }

  function submit() {
    const errs: typeof errors = {};
    if (!note.trim()) errs.note = "Isi catatan penutupan.";
    let q: number | null = null;
    let at: string | null = null;
    if (withAction) {
      if (!type) errs.type = "Pilih jenis tindakan.";
      if (quantity.trim()) {
        q = parseNumberText(quantity);
        if (Number.isNaN(q)) errs.quantity = "Jumlah: isi dengan angka, mis. 37 atau 1,5.";
      }
      at = fromLocalInput(time, tz);
      if (!at) errs.performed_at = "Isi waktu dikerjakan.";
    }
    setErrors(errs);
    if (Object.keys(errs).length) return;
    const text = note.trim();
    resolve
      .mutateAsync({
        resolution_note: text,
        action: withAction
          ? {
              action_type: type!,
              performed_at: at!,
              block_id: alert.block_id,
              monitoring_point_id: alert.monitoring_point_id,
              description: text,
              quantity: q,
              unit: unit.trim() || null,
            }
          : undefined,
      })
      // Not mutate()'s callbacks: closing reloads the detail, which can unmount this form
      // (desktop panel) before they run, and the address would stay on /tutup.
      .then(() => {
        setDone(true);
        onDone();
      })
      .catch((e) => setErrors({ form: followUpError(e, "tutup") }));
  }

  return (
    <form
      data-testid="close-form"
      noValidate
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
      className="space-y-6"
    >
      <fieldset>
        <legend className="mb-3 text-heading">Apa yang sudah dikerjakan?</legend>
        <div className="flex flex-col gap-2">
          {choices.map((c) => (
            <button
              key={c}
              type="button"
              data-touch
              onClick={() => {
                setNote((n) => applyQuickNote(n, c, choices));
                setErrors((e) => ({ ...e, note: undefined }));
              }}
              className="min-h-14 rounded-lg border border-input bg-card px-4 py-2 text-left text-body-lg hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
            >
              {c}
            </button>
          ))}
        </div>
      </fieldset>

      <div>
        <label htmlFor="resolution-note" className="block text-heading">
          Catatan penutupan
        </label>
        <p className="mt-1 text-body text-muted-foreground">Wajib. Catatan ini masuk ke rekap bulanan.</p>
        <textarea
          id="resolution-note"
          rows={4}
          value={note}
          onChange={(e) => {
            setNote(e.target.value);
            setErrors((x) => ({ ...x, note: undefined }));
          }}
          aria-invalid={Boolean(errors.note)}
          aria-describedby={errors.note ? "resolution-note-error" : undefined}
          className={cn(
            "mt-3 w-full rounded-lg border bg-card px-3 py-2 text-body-lg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring",
            errors.note ? "border-2 border-foreground" : "border-input",
          )}
        />
        <ErrorLine id="resolution-note-error" message={errors.note} />
      </div>

      <div>
        <Button
          type="button"
          variant="secondary"
          aria-expanded={withAction}
          aria-controls="close-action"
          onClick={() => setWithAction((v) => !v)}
          className="h-14 w-full justify-start"
        >
          <Plus aria-hidden className={cn("transition-transform", withAction && "rotate-45")} />
          Catat juga sebagai tindakan
        </Button>
        {withAction && (
          <div id="close-action" data-testid="close-action" className="mt-4 space-y-6 rounded-lg border border-border bg-muted p-4">
            <ActionTypePicker value={type} onChange={(v) => { setType(v); setErrors((e) => ({ ...e, type: undefined })); }} error={errors.type} />
            <QuantityAndTime quantity={quantity} unit={unit} time={time} onQuantity={setQuantity} onUnit={setUnit} onTime={setTime} errors={errors} />
          </div>
        )}
      </div>

      <ErrorLine testId="close-error" message={errors.form} />
      <div className="flex gap-3 [&>*]:flex-1 lg:justify-end lg:[&>*]:flex-none">
        <Button type="button" variant="secondary" onClick={onCancel} disabled={resolve.isPending}>
          Batal
        </Button>
        <Button type="submit" disabled={resolve.isPending}>
          {resolve.isPending ? "Menutup…" : "Tutup peringatan"}
        </Button>
      </div>
    </form>
  );
}
