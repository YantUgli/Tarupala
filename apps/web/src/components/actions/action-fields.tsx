"use client";

import { ACTION_CHOICES, type ActionType } from "@/lib/actions";
import { cn } from "@/lib/utils";
import { ErrorLine } from "@/components/states/error-line";

/**
 * The jenis tindakan as big labelled buttons (D04 L-A3 b, L-A4): two columns, each ≥56 px high,
 * a real radio group so a screen reader reads "Pemeriksaan, 1 of 8". Shared by the close form
 * and "Catat hasil cek".
 */
export function ActionTypePicker({
  value,
  onChange,
  error,
  name = "action_type",
}: {
  value: ActionType | null;
  onChange: (v: ActionType) => void;
  error?: string | null;
  name?: string;
}) {
  return (
    <fieldset aria-describedby={error ? `${name}-error` : undefined}>
      <legend className="mb-3 text-heading">Jenis tindakan</legend>
      <div className="grid grid-cols-2 gap-3">
        {ACTION_CHOICES.map((c) => {
          const checked = value === c.value;
          return (
            <label
              key={c.value}
              data-testid={`action-type-${c.value}`}
              data-touch
              className={cn(
                "flex min-h-14 cursor-pointer items-center justify-center rounded-lg border px-2 py-2 text-center text-body-lg has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-ring",
                checked ? "border-primary bg-primary text-primary-foreground" : "border-input bg-card hover:bg-muted",
              )}
            >
              <input type="radio" name={name} value={c.value} checked={checked} onChange={() => onChange(c.value)} className="sr-only" />
              {c.label}
            </label>
          );
        })}
      </div>
      <ErrorLine id={`${name}-error`} message={error} />
    </fieldset>
  );
}

/** Jumlah + satuan (both optional) and the time it was done (default: now, in the cooperative's zone). */
export function QuantityAndTime({
  quantity,
  unit,
  time,
  onQuantity,
  onUnit,
  onTime,
  errors,
}: {
  quantity: string;
  unit: string;
  time: string;
  onQuantity: (v: string) => void;
  onUnit: (v: string) => void;
  onTime: (v: string) => void;
  errors: Partial<Record<"quantity" | "performed_at", string>>;
}) {
  const field =
    "mt-2 h-14 w-full rounded-lg border border-input bg-card px-3 text-body-lg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring";
  return (
    <div className="space-y-5">
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label htmlFor="action-quantity" className="block text-body-lg">
            Jumlah (boleh kosong)
          </label>
          <input
            id="action-quantity"
            type="text"
            inputMode="decimal"
            autoComplete="off"
            data-touch
            value={quantity}
            onChange={(e) => onQuantity(e.target.value)}
            aria-invalid={Boolean(errors.quantity)}
            className={cn(field, "tabular")}
          />
        </div>
        <div>
          <label htmlFor="action-unit" className="block text-body-lg">
            Satuan
          </label>
          <input
            id="action-unit"
            type="text"
            autoComplete="off"
            placeholder="mis. pokok, sachet"
            data-touch
            value={unit}
            onChange={(e) => onUnit(e.target.value)}
            className={field}
          />
        </div>
      </div>
      <ErrorLine message={errors.quantity} />
      <div>
        <label htmlFor="action-time" className="block text-body-lg">
          Waktu dikerjakan
        </label>
        <input
          id="action-time"
          type="datetime-local"
          data-touch
          value={time}
          onChange={(e) => onTime(e.target.value)}
          aria-invalid={Boolean(errors.performed_at)}
          className={cn(field, "tabular")}
        />
        <ErrorLine message={errors.performed_at} />
      </div>
    </div>
  );
}
