"use client";

import { useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, ArrowRight, CircleAlert, CircleCheck, HardDriveDownload, Minus, Plus, Smartphone } from "lucide-react";
import Link from "next/link";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { PageSkeleton } from "@/components/states/skeleton";
import { Button, buttonVariants } from "@/components/ui/button";
import type { Schemas } from "@/lib/api/client";
import { useBlocks } from "@/lib/api/queries";
import {
  buildCensusPayload,
  CENSUS_STEP_COUNT,
  censusFormSchema,
  censusPreview,
  censusStepSchemas,
  fieldErrors,
  parseNumberText,
  stepOfField,
  type CensusFormValues,
} from "@/lib/census";
import { enqueueSurvey } from "@/lib/census-queue";
import { flushQueue, shouldQueue, submitSurvey, useCensusSync } from "@/lib/census-sync";
import { fmtClock, fmtDate, fmtDec, fmtNum, fmtWeekdayDate, localDate } from "@/lib/format";
import { homeFor } from "@/lib/nav";
import { useSession } from "@/lib/session/context";
import { cn } from "@/lib/utils";
import { uuidv4 } from "@/lib/uuid";

type CensusSurvey = Schemas["CensusSurvey"];
type Errors = Partial<Record<string, string>>;

/** What the officer has typed: numbers stay text until checked, so "1,5" and "" are possible. */
type Draft = {
  block_id: string;
  surveyed_at: string;
  palms_observed: string;
  palms_attacked: string;
  area_observed_ha: string;
  fronds_observed: string;
  fronds_damaged: string;
  notes: string;
};

type NumberField = "palms_observed" | "palms_attacked" | "area_observed_ha" | "fronds_observed" | "fronds_damaged";

function emptyDraft(surveyedAt: string): Draft {
  return {
    block_id: "",
    surveyed_at: surveyedAt,
    palms_observed: "0",
    palms_attacked: "0",
    area_observed_ha: "",
    fronds_observed: "0",
    fronds_damaged: "0",
    notes: "",
  };
}

function toValues(d: Draft): CensusFormValues {
  return {
    block_id: d.block_id,
    surveyed_at: d.surveyed_at,
    palms_observed: parseNumberText(d.palms_observed),
    palms_attacked: parseNumberText(d.palms_attacked),
    area_observed_ha: parseNumberText(d.area_observed_ha),
    fronds_observed: parseNumberText(d.fronds_observed),
    fronds_damaged: parseNumberText(d.fronds_damaged),
    notes: d.notes,
  };
}

/** 1.5 → "1,5", 2 → "2" (what the − / + buttons write into the field). */
const numberText = (x: number) => fmtNum(Math.round(x * 10) / 10);

/** Errors are neutral (foreground + icon): yellow/red are reserved for alert levels. */
function ErrorText({ id, message }: { id: string; message?: string }) {
  if (!message) return null;
  return (
    <p id={id} role="alert" className="mt-2 flex items-start gap-1.5 text-body text-foreground">
      <CircleAlert aria-hidden className="mt-0.5 size-5 shrink-0" />
      {message}
    </p>
  );
}

/**
 * − [number] + (D04 L-C1–L-C4, v3 layar 5). Buttons and field are 56 px high (≥48 px target);
 * the field opens the number keyboard (`inputmode`) for typing a count straight in.
 */
function Counter({
  name,
  question,
  hint,
  noun,
  value,
  error,
  decimal = false,
  onChange,
}: {
  name: NumberField;
  question: string;
  hint?: string;
  noun: string;
  value: string;
  error?: string;
  decimal?: boolean;
  onChange: (text: string) => void;
}) {
  const step = decimal ? 0.5 : 1;
  const current = parseNumberText(value);
  const base = Number.isNaN(current) ? 0 : current;
  const hintId = `${name}-hint`;
  const errorId = `${name}-error`;
  return (
    <div data-testid={`counter-${name}`}>
      <label htmlFor={name} className="block text-heading">
        {question}
      </label>
      {hint && (
        <p id={hintId} className="mt-1 text-body text-muted-foreground">
          {hint}
        </p>
      )}
      <div className="mt-3 flex items-stretch gap-3">
        <button
          type="button"
          data-touch
          aria-label={`Kurangi ${noun}`}
          onClick={() => onChange(numberText(Math.max(0, base - step)))}
          disabled={base <= 0}
          className="inline-flex size-14 shrink-0 items-center justify-center rounded-lg border border-input bg-card text-primary hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring disabled:opacity-50"
        >
          <Minus aria-hidden className="size-7" />
        </button>
        <input
          id={name}
          name={name}
          data-touch
          type="text"
          inputMode={decimal ? "decimal" : "numeric"}
          autoComplete="off"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onFocus={(e) => e.target.select()}
          aria-invalid={Boolean(error)}
          aria-describedby={[hint ? hintId : null, error ? errorId : null].filter(Boolean).join(" ") || undefined}
          className={cn(
            "h-14 min-w-0 flex-1 rounded-lg border bg-card px-3 text-center text-metric-sm tabular focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring",
            error ? "border-2 border-foreground" : "border-input",
          )}
        />
        <button
          type="button"
          data-touch
          aria-label={`Tambah ${noun}`}
          onClick={() => onChange(numberText(base + step))}
          className="inline-flex size-14 shrink-0 items-center justify-center rounded-lg bg-primary text-primary-foreground hover:bg-primary-raised focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
        >
          <Plus aria-hidden className="size-7" />
        </button>
      </div>
      <ErrorText id={errorId} message={error} />
    </div>
  );
}

/** "Sensus blok B3" + "2 dari 4" + four bars (v3 layar 4–6). */
function StepHeader({ title, step }: { title: string; step: number }) {
  return (
    <div className="mb-5">
      <div className="flex items-baseline justify-between gap-3">
        <h1 className="text-title-mobile lg:text-title">{title}</h1>
        <p data-testid="census-step" className="shrink-0 text-label text-muted-foreground">
          {step + 1} dari {CENSUS_STEP_COUNT}
        </p>
      </div>
      <div aria-hidden className="mt-3 grid grid-cols-4 gap-2">
        {Array.from({ length: CENSUS_STEP_COUNT }, (_, i) => (
          <span key={i} className={cn("h-1.5 rounded-full", i <= step ? "bg-primary" : "bg-border")} />
        ))}
      </div>
    </div>
  );
}

/**
 * Kembali / Lanjut (D04 5b). Below 1024 px: wide buttons that stay at the bottom of the
 * screen, just above the bottom tabs (min-h-16 + 1 px border + safe area), so "Kirim sensus"
 * is reachable without scrolling. Desktop: at the end of the card, fit to content.
 */
function StepActions({ children }: { children: ReactNode }) {
  return (
    <div
      data-testid="census-actions"
      className="mt-8 flex gap-3 [&>*]:flex-1 max-lg:sticky max-lg:bottom-[calc(4rem+1px+env(safe-area-inset-bottom))] max-lg:-mx-4 max-lg:border-t max-lg:border-border max-lg:bg-background max-lg:px-4 max-lg:py-3 lg:justify-end lg:[&>*]:flex-none"
    >
      {children}
    </div>
  );
}

/** Centered result (Terkirim / Belum terkirim / bentrok), like v3 layar 7. Neutral colours only. */
function ResultScreen({
  testId,
  icon,
  title,
  children,
  actions,
}: {
  testId: string;
  icon: ReactNode;
  title: string;
  children: ReactNode;
  actions: ReactNode;
}) {
  return (
    <section data-testid={testId} aria-live="polite" className="flex flex-col items-center py-6 text-center">
      <span aria-hidden className="inline-flex size-24 items-center justify-center rounded-full bg-primary-subtle text-primary">
        {icon}
      </span>
      <h1 className="mt-5 text-title-mobile lg:text-title">{title}</h1>
      <div className="mt-2 space-y-3 text-body">{children}</div>
      <div className="mt-8 flex w-full flex-col gap-3 lg:flex-row lg:justify-center">{actions}</div>
    </section>
  );
}

function ResultNumbers({ perHa, frondPct }: { perHa: number; frondPct: number | null }) {
  return (
    <div data-testid="census-result" className="rounded-lg border border-border bg-muted px-4 py-3 text-left">
      <p>
        <span className="text-metric-sm tabular">{fmtDec(perHa)}</span> <span className="text-body">pokok terserang per ha</span>
      </p>
      {frondPct !== null && (
        <p className="mt-1">
          <span className="text-body-lg tabular">{fmtDec(frondPct)}%</span> <span className="text-body">pelepah rusak</span>
        </p>
      )}
    </div>
  );
}

/** "queued" = stored on the phone and waiting (L-C5); "unsent" = could not even be stored there. */
type Phase = "form" | "sent" | "queued" | "unsent" | "conflict";

/**
 * Sensus per langkah (D04 L-C1–L-C5, W05): blok + tanggal → pokok → luas + pelepah → periksa
 * dan kirim. One question per step, the same steps on phone and desktop (a ±560 px card).
 * The survey `id` is made once per isian. An isian that fails on the network, a 5xx or an ended
 * session goes into the IndexedDB queue (W08) and is resent with the same id (idempotent:
 * 200, never a second survey), by itself or with "Coba kirim sekarang".
 * The census limit (5) is never shown: field officers may not read getSettings (D04).
 */
export function CensusSteps() {
  const { me, cooperative } = useSession();
  const blocks = useBlocks(cooperative.id);
  const queryClient = useQueryClient();
  const sync = useCensusSync();
  const today = () => localDate(new Date().toISOString(), cooperative.timezone);

  const [surveyId, setSurveyId] = useState(uuidv4);
  const [draft, setDraft] = useState<Draft>(() => emptyDraft(today()));
  const [step, setStep] = useState(0);
  const [errors, setErrors] = useState<Errors>({});
  const [phase, setPhase] = useState<Phase>("form");
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState<CensusSurvey | null>(null);
  const [notesOpen, setNotesOpen] = useState(false);
  // client_created_at is fixed at the first attempt, so a resend carries the same content.
  const firstAttempt = useRef<Date | null>(null);
  const headingRef = useRef<HTMLDivElement>(null);

  // Move focus to the new step's top (screen readers, keyboard) when the step or screen changes.
  const mounted = useRef(false);
  useEffect(() => {
    if (!mounted.current) {
      mounted.current = true;
      return;
    }
    headingRef.current?.focus();
  }, [step, phase]);

  const block = blocks.data?.items.find((b) => b.id === draft.block_id) ?? null;
  const title = block ? `Sensus blok ${block.code}` : "Sensus";

  function set<K extends keyof Draft>(key: K, value: Draft[K]) {
    setDraft((d) => ({ ...d, [key]: value }));
    setErrors((e) => (e[key] ? { ...e, [key]: undefined } : e));
  }

  function next() {
    const result = censusStepSchemas[step].safeParse(toValues(draft));
    if (!result.success) {
      setErrors(fieldErrors(result.error));
      return;
    }
    setErrors({});
    setStep((s) => s + 1);
  }

  function back() {
    setErrors({});
    setStep((s) => Math.max(0, s - 1));
  }

  function startNew() {
    setSurveyId(uuidv4());
    setDraft((d) => emptyDraft(d.surveyed_at || today()));
    setStep(0);
    setErrors({});
    setSent(null);
    setNotesOpen(false);
    setPhase("form");
    firstAttempt.current = null;
  }

  /** Errors → the first step that asks for one of those fields. */
  function showErrors(errs: Errors) {
    setErrors(errs);
    const steps = Object.keys(errs).map(stepOfField);
    setStep(steps.length ? Math.min(...steps) : CENSUS_STEP_COUNT - 1);
    if (errs.notes) setNotesOpen(true);
    setPhase("form");
  }

  async function send() {
    const parsed = censusFormSchema.safeParse(toValues(draft));
    if (!parsed.success) {
      showErrors(fieldErrors(parsed.error));
      return;
    }
    firstAttempt.current ??= new Date();
    const payload = buildCensusPayload(parsed.data, surveyId, firstAttempt.current);
    setSending(true);
    const outcome = await submitSurvey(cooperative.id, payload);
    if (shouldQueue(outcome)) {
      // No answer, a 5xx, or the session ended (401): the isian must not be lost (D04 baris 126).
      // For 401 the API client already sends the app to /masuk; the queue sends it after sign-in.
      const saved = await enqueueSurvey({
        id: surveyId,
        cooperative_id: cooperative.id,
        payload,
        block_code: block?.code ?? "",
        saved_at: new Date().toISOString(),
      });
      setSending(false);
      // Not even storable here (no IndexedDB): the isian stays on this screen, as in W05.
      if (saved) setPhase("queued");
      else if (outcome.kind !== "unauthorized") setPhase("unsent");
      return;
    }
    setSending(false);
    if (outcome.kind === "ok") {
      // 201 new, 200 resend of the same id. Refresh the Beranda now (Merah from the backend),
      // without adding a poll: this only refetches the one shared overview query.
      setSent(outcome.survey);
      setPhase("sent");
      void queryClient.invalidateQueries({ queryKey: ["overview", cooperative.id] });
      void queryClient.invalidateQueries({ queryKey: ["census-surveys", cooperative.id] });
      return;
    }
    if (outcome.kind === "conflict") {
      setPhase("conflict");
      return;
    }
    if (outcome.kind === "invalid" && outcome.problems.length) {
      const errs: Errors = {};
      for (const p of outcome.problems) {
        const name = p.field.split(/[.[\]]/).filter(Boolean).pop() ?? p.field;
        errs[name] ??= p.message;
      }
      showErrors(errs);
      return;
    }
    setPhase("unsent");
  }

  /** "Coba kirim sekarang" on the stored-on-phone screen: send the whole queue once. */
  async function retryQueued() {
    setSending(true);
    await flushQueue(cooperative.id, queryClient);
    setSending(false);
  }

  const homeHref = homeFor(me);
  const homeLink = (
    <Link href={homeHref} className={buttonVariants({ variant: "secondary" })}>
      Kembali ke beranda
    </Link>
  );

  // The queue may send (or drop) this isian while its "Tersimpan di HP" screen is open.
  const sentLater = phase === "queued" ? sync.sent[surveyId] : undefined;
  const droppedLater = phase === "queued" ? sync.dropped[surveyId] : undefined;
  const result = sentLater ?? (phase === "sent" ? sent : null);

  let body: ReactNode;
  if (result) {
    const done = result;
    body = (
      <ResultScreen
        testId="census-sent"
        icon={<CircleCheck className="size-12" />}
        title={`Terkirim ${fmtClock(done.received_at, cooperative.timezone)}`}
        actions={
          <>
            <Button onClick={startNew}>Isi blok lain</Button>
            {homeLink}
          </>
        }
      >
        <p>
          Sensus blok {done.block_code}, {fmtDate(done.surveyed_at)}.
        </p>
        <ResultNumbers perHa={done.attacked_palms_per_ha} frondPct={done.damaged_frond_pct} />
      </ResultScreen>
    );
  } else if (phase === "queued" && !droppedLater) {
    body = (
      <ResultScreen
        testId="census-queued"
        icon={<HardDriveDownload className="size-12" />}
        title="Tersimpan di HP, belum terkirim"
        actions={
          <>
            <Button onClick={retryQueued} disabled={sending}>
              {sending ? "Mengirim…" : "Coba kirim sekarang"}
            </Button>
            <Button variant="secondary" onClick={startNew}>
              Isi blok lain
            </Button>
            {homeLink}
          </>
        }
      >
        <p>Isian aman di HP ini. Akan terkirim sendiri begitu ada sambungan.</p>
        {sync.lastFailed && <p className="text-muted-foreground">Server belum bisa dihubungi. Isian tetap tersimpan.</p>}
      </ResultScreen>
    );
  } else if (phase === "unsent") {
    body = (
      <ResultScreen
        testId="census-unsent"
        icon={<Smartphone className="size-12" />}
        title="Belum terkirim"
        actions={
          <>
            <Button onClick={send} disabled={sending}>
              {sending ? "Mengirim…" : "Coba kirim sekarang"}
            </Button>
            <Button variant="secondary" onClick={() => setPhase("form")} disabled={sending}>
              Periksa isian lagi
            </Button>
          </>
        }
      >
        <p>Isian masih ada di layar ini.</p>
        <p className="text-muted-foreground">Server belum bisa dihubungi. Jangan tutup halaman ini, lalu coba kirim lagi saat ada sinyal.</p>
      </ResultScreen>
    );
  } else if (phase === "conflict" || droppedLater) {
    body = (
      <ResultScreen
        testId="census-conflict"
        icon={<CircleAlert className="size-12" />}
        title="Isian ini tidak dikirim"
        actions={
          <>
            <Button onClick={startNew}>Mulai isian baru</Button>
            {homeLink}
          </>
        }
      >
        {droppedLater?.reason === "invalid" ? (
          <p>Server menolak isian ini{droppedLater.message ? `: ${droppedLater.message}` : "."} Mulai isian baru untuk blok ini.</p>
        ) : (
          <p>Nomor isian ini sudah tersimpan di server dengan angka yang berbeda. Mulai isian baru untuk blok ini.</p>
        )}
      </ResultScreen>
    );
  } else {
    body = (
      <>
        <StepHeader title={title} step={step} />
        {step === 0 && <StepBlock draft={draft} errors={errors} blocks={blocks} set={set} today={today()} />}
        {step === 1 && (
          <div className="space-y-8">
            <Counter
              name="palms_observed"
              question="Berapa pokok yang diamati?"
              hint="Ketuk angka untuk mengetik langsung."
              noun="pokok diamati"
              value={draft.palms_observed}
              error={errors.palms_observed}
              onChange={(v) => set("palms_observed", v)}
            />
            <Counter
              name="palms_attacked"
              question="Berapa yang terserang kumbang?"
              hint="Hitung pokok yang ada bekas serangan di pucuk."
              noun="pokok terserang"
              value={draft.palms_attacked}
              error={errors.palms_attacked}
              onChange={(v) => set("palms_attacked", v)}
            />
          </div>
        )}
        {step === 2 && (
          <div className="space-y-8">
            <Counter
              name="area_observed_ha"
              question="Berapa hektar yang diamati?"
              hint="Boleh pakai koma, mis. 1 atau 0,5."
              noun="luas diamati"
              decimal
              value={draft.area_observed_ha}
              error={errors.area_observed_ha}
              onChange={(v) => set("area_observed_ha", v)}
            />
            <Counter
              name="fronds_observed"
              question="Berapa pelepah yang diamati?"
              hint="Isi 0 bila pelepah tidak diperiksa."
              noun="pelepah diamati"
              value={draft.fronds_observed}
              error={errors.fronds_observed}
              onChange={(v) => set("fronds_observed", v)}
            />
            <Counter
              name="fronds_damaged"
              question="Berapa pelepah yang rusak?"
              noun="pelepah rusak"
              value={draft.fronds_damaged}
              error={errors.fronds_damaged}
              onChange={(v) => set("fronds_damaged", v)}
            />
          </div>
        )}
        {step === 3 && (
          <StepCheck
            draft={draft}
            blockLabel={block ? `${block.code} · ${block.name}` : "—"}
            errors={errors}
            notesOpen={notesOpen}
            openNotes={() => setNotesOpen(true)}
            set={set}
          />
        )}
        <StepActions>
          {step > 0 && (
            <Button variant="secondary" onClick={back} disabled={sending}>
              <ArrowLeft aria-hidden />
              Kembali
            </Button>
          )}
          {step < CENSUS_STEP_COUNT - 1 ? (
            <Button onClick={next}>
              Lanjut
              <ArrowRight aria-hidden />
            </Button>
          ) : (
            <Button onClick={send} disabled={sending}>
              {sending ? "Mengirim…" : "Kirim sensus"}
            </Button>
          )}
        </StepActions>
      </>
    );
  }

  return (
    <div
      data-testid="census-steps"
      className="mx-auto w-full max-w-[560px] lg:rounded-lg lg:border lg:border-border lg:bg-card lg:p-6"
    >
      <div ref={headingRef} tabIndex={-1} className="outline-none">
        {body}
      </div>
    </div>
  );
}

function StepBlock({
  draft,
  errors,
  blocks,
  set,
  today,
}: {
  draft: Draft;
  errors: Errors;
  blocks: ReturnType<typeof useBlocks>;
  set: <K extends keyof Draft>(key: K, value: Draft[K]) => void;
  today: string;
}) {
  return (
    <div className="space-y-6">
      <fieldset aria-describedby={errors.block_id ? "block_id-error" : undefined}>
        <legend className="mb-3 text-heading">Di blok mana?</legend>
        {blocks.isPending ? (
          <PageSkeleton label="Memuat blok…" />
        ) : blocks.isError ? (
          <div className="space-y-3">
            <p className="text-body">Daftar blok belum bisa diambil.</p>
            <Button variant="secondary" onClick={() => blocks.refetch()}>
              Coba lagi
            </Button>
          </div>
        ) : (
          <div className="grid grid-cols-2 gap-3">
            {blocks.data.items.map((b) => {
              const checked = draft.block_id === b.id;
              return (
                <label
                  key={b.id}
                  data-testid={`block-${b.code}`}
                  data-touch
                  className={cn(
                    "flex min-h-[96px] cursor-pointer flex-col items-center justify-center rounded-lg border px-2 py-3 text-center has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-ring",
                    checked ? "border-primary bg-primary text-primary-foreground" : "border-input bg-card hover:bg-muted",
                  )}
                >
                  <input
                    type="radio"
                    name="block_id"
                    value={b.id}
                    checked={checked}
                    onChange={() => set("block_id", b.id)}
                    className="sr-only"
                  />
                  <span className="text-metric-sm">{b.code}</span>
                  <span className={cn("mt-1 text-label", checked ? "text-primary-muted-foreground" : "text-muted-foreground")}>
                    {b.name}
                  </span>
                  <span className={cn("text-label", checked ? "text-primary-muted-foreground" : "text-muted-foreground")}>
                    {fmtNum(b.area_ha)} ha
                  </span>
                </label>
              );
            })}
          </div>
        )}
        <ErrorText id="block_id-error" message={errors.block_id} />
      </fieldset>

      <div>
        <label htmlFor="surveyed_at" className="block text-heading">
          Tanggal sensus
        </label>
        <input
          id="surveyed_at"
          type="date"
          data-touch
          max={today}
          value={draft.surveyed_at}
          onChange={(e) => set("surveyed_at", e.target.value)}
          aria-invalid={Boolean(errors.surveyed_at)}
          aria-describedby="surveyed_at-hint"
          className="mt-3 h-14 w-full rounded-lg border border-input bg-card px-3 text-body-lg tabular focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
        />
        <p id="surveyed_at-hint" className="mt-1 text-body text-muted-foreground">
          {draft.surveyed_at === today ? `Hari ini, ${fmtWeekdayDate(today)}` : draft.surveyed_at ? fmtWeekdayDate(draft.surveyed_at) : ""}
        </p>
        <ErrorText id="surveyed_at-error" message={errors.surveyed_at} />
      </div>
    </div>
  );
}

function StepCheck({
  draft,
  blockLabel,
  errors,
  notesOpen,
  openNotes,
  set,
}: {
  draft: Draft;
  blockLabel: string;
  errors: Errors;
  notesOpen: boolean;
  openNotes: () => void;
  set: <K extends keyof Draft>(key: K, value: Draft[K]) => void;
}) {
  const v = toValues(draft);
  const preview = censusPreview(v);
  const fronds =
    v.fronds_observed === 0 && v.fronds_damaged === 0 ? "dilewati" : `${v.fronds_damaged} rusak dari ${v.fronds_observed}`;
  const rows: [string, string][] = [
    ["Blok", blockLabel],
    ["Tanggal", fmtWeekdayDate(v.surveyed_at)],
    ["Pokok diamati", String(v.palms_observed)],
    ["Pokok terserang", String(v.palms_attacked)],
    ["Luas diamati", `${fmtNum(v.area_observed_ha)} ha`],
    ["Pelepah", fronds],
  ];
  return (
    <div className="space-y-5">
      <h2 className="text-heading">Sudah benar?</h2>
      <dl data-testid="census-summary" className="divide-y divide-border rounded-lg border border-border bg-card">
        {rows.map(([label, value]) => (
          <div key={label} className="flex min-h-12 items-center justify-between gap-4 px-4 py-2.5">
            <dt className="text-body text-muted-foreground">{label}</dt>
            <dd className="text-right text-body-lg tabular">{value}</dd>
          </div>
        ))}
      </dl>

      <div data-testid="census-preview" className="rounded-lg border border-border bg-muted px-4 py-3">
        <p>
          <span className="text-metric-sm tabular">{fmtDec(preview.attacked_palms_per_ha)}</span>{" "}
          <span className="text-body">pokok terserang per ha</span>
        </p>
        {preview.damaged_frond_pct !== null && (
          <p className="mt-1">
            <span className="text-body-lg tabular">{fmtDec(preview.damaged_frond_pct)}%</span>{" "}
            <span className="text-body">pelepah rusak</span>
          </p>
        )}
        <p className="mt-1 text-label text-muted-foreground">Dihitung otomatis dari isian di atas.</p>
      </div>

      {notesOpen ? (
        <div>
          <label htmlFor="notes" className="block text-body-lg">
            Catatan (boleh kosong)
          </label>
          <textarea
            id="notes"
            rows={3}
            value={draft.notes}
            onChange={(e) => set("notes", e.target.value)}
            aria-invalid={Boolean(errors.notes)}
            className="mt-2 w-full rounded-lg border border-input bg-card px-3 py-2 text-body focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
          />
          <ErrorText id="notes-error" message={errors.notes} />
        </div>
      ) : (
        <Button variant="ghost" onClick={openNotes} className="-ml-2 px-2">
          <Plus aria-hidden />
          Tambah catatan (boleh kosong)
        </Button>
      )}
      {Object.entries(errors)
        .filter(([field]) => stepOfField(field) === CENSUS_STEP_COUNT - 1 && field !== "notes")
        .map(([field, message]) => (
          <ErrorText key={field} id={`${field}-error`} message={message} />
        ))}
    </div>
  );
}
