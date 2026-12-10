"use client";

import { useQueryClient } from "@tanstack/react-query";
import { CircleAlert } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState, type FormEvent } from "react";
import { useApiReady } from "@/components/providers";
import { LogoMark } from "@/components/shell/logo";
import { SentinelMotif } from "@/components/states/sentinel-motif";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api/client";
import { fetchMe, meQueryKey } from "@/lib/api/queries";
import { homeFor, ROLE_LABEL } from "@/lib/nav";
import { toE164 } from "@/lib/phone";
// Mock mode only: aliased to an empty stub when mocking is off at build time (next.config.ts).
import { loadDemoAccounts, type DemoAccount } from "@/mocks/load";

const MOCKING = process.env.NEXT_PUBLIC_API_MOCKING === "enabled";

const inputClass =
  "h-[52px] w-full rounded-md border border-input bg-card px-3.5 text-body focus-visible:outline-2 focus-visible:outline-ring";

/** Neutral line after a 401 sent the user back here (D04 4.0). Reads the URL, so in Suspense. */
function SessionEndedNotice() {
  const params = useSearchParams();
  if (params.get("sesi") !== "berakhir") return null;
  return (
    <p role="status" className="rounded-md bg-muted px-3 py-2 text-body">
      Sesi berakhir. Silakan masuk lagi.
    </p>
  );
}


/** Mock mode only: the four demo accounts from fixtures, so the reviewer can sign in. */
function DemoAccountsHint() {
  const [accounts, setAccounts] = useState<DemoAccount[]>([]);
  useEffect(() => {
    let active = true;
    loadDemoAccounts().then((a) => active && setAccounts(a));
    return () => {
      active = false;
    };
  }, []);
  if (!accounts.length) return null;
  return (
    <details className="rounded-md border border-border p-3 text-label">
      <summary className="cursor-pointer">Akun contoh (mode tiruan)</summary>
      <ul className="mt-2 space-y-1 tabular">
        {accounts.map((a) => (
          <li key={a.role}>
            {ROLE_LABEL[a.role]}: {a.phone_e164} / {a.password}
          </li>
        ))}
      </ul>
    </details>
  );
}

/** L-U1 Masuk (K45): phone number + password → login → getMe → the role's landing screen. */
export default function SignInPage() {
  const ready = useApiReady();
  const router = useRouter();
  const queryClient = useQueryClient();
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setError(null);
    setPending(true);
    try {
      const { response } = await api.POST("/auth/login", {
        body: { phone_e164: toE164(String(form.get("phone"))), password: String(form.get("password")) },
      });
      if (!response.ok) {
        setError(response.status === 401 ? "Nomor HP atau kata sandi salah." : "Periksa lagi nomor HP dan kata sandi.");
        return;
      }
      // The session cookie is set; getMe is the source of the role (K45).
      queryClient.clear();
      const me = await queryClient.fetchQuery({ queryKey: meQueryKey, queryFn: fetchMe });
      router.replace(homeFor(me));
    } catch {
      setError("Tidak tersambung. Coba lagi sebentar.");
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="flex min-h-full flex-1 flex-col lg:flex-row">
      <section className="flex flex-col gap-6 bg-primary px-6 pt-8 pb-10 text-primary-foreground lg:w-[44%] lg:justify-between lg:p-12">
        <div className="flex items-center gap-3">
          <LogoMark />
          <span className="text-title-mobile">Tarupala</span>
        </div>
        <p className="max-w-sm text-body text-primary-muted-foreground">Pemantauan kumbang tanduk untuk koperasi sawit.</p>
        <SentinelMotif count={6} className="text-accent-sprout lg:scale-150 lg:origin-bottom-left" />
      </section>

      <main className="flex flex-1 items-start justify-center px-4 py-8 lg:items-center">
        <form onSubmit={onSubmit} noValidate className="w-full max-w-[400px] space-y-4 rounded-lg border border-border bg-card p-5" aria-label="Masuk">
          <h1 className="text-title-mobile">Masuk</h1>
          <Suspense fallback={null}>
            <SessionEndedNotice />
          </Suspense>
          <div>
            <label htmlFor="phone" className="mb-1 block text-label">
              Nomor HP
            </label>
            <input id="phone" name="phone" type="tel" inputMode="tel" autoComplete="tel" placeholder="0812…" className={inputClass} required />
          </div>
          <div>
            <label htmlFor="password" className="mb-1 block text-label">
              Kata sandi
            </label>
            <input id="password" name="password" type="password" autoComplete="current-password" className={inputClass} required />
          </div>
          {error && (
            <p role="alert" className="flex items-start gap-1.5 text-body text-foreground">
              <CircleAlert aria-hidden className="mt-0.5 size-5 shrink-0" />
              {error}
            </p>
          )}
          <Button type="submit" disabled={!ready || pending} className="h-14 w-full">
            {pending ? "Memeriksa…" : "Masuk"}
          </Button>
          {MOCKING && <DemoAccountsHint />}
        </form>
      </main>
    </div>
  );
}
