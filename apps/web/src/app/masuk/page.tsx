"use client";

import { useQueryClient } from "@tanstack/react-query";
import { Bug, CircleAlert, CloudRain, Droplet, Eye, EyeOff } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState, type FormEvent } from "react";
import { useApiReady } from "@/components/providers";
import { TarupalaEmblem } from "@/components/shell/logo";
import { ProtectiveArcMotif, SentinelFieldPattern } from "@/components/states/sentinel-motif";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api/client";
import { fetchMe, meQueryKey } from "@/lib/api/queries";
import { homeFor, ROLE_LABEL } from "@/lib/nav";
import { toE164 } from "@/lib/phone";
// Mock mode only: aliased to an empty stub when mocking is off at build time (next.config.ts).
import { loadDemoAccounts, type DemoAccount } from "@/mocks/load";

const MOCKING = process.env.NEXT_PUBLIC_API_MOCKING === "enabled";

const inputClass =
  "h-[52px] w-full rounded-md border border-input bg-card px-3.5 text-body text-foreground transition-colors duration-150 hover:border-primary focus-visible:border-primary focus-visible:outline-2 focus-visible:outline-offset-0 focus-visible:outline-ring";

const MODULES = [
  { icon: Bug, name: "Tarupala Kumbang", desc: "Perangkap sentinel & sensus kerusakan pokok" },
  { icon: CloudRain, name: "Tarupala Hujan", desc: "Catatan curah hujan harian & mingguan" },
  { icon: Droplet, name: "Tarupala Gambut", desc: "Pemantauan kedalaman muka air gambut" },
] as const;

/** Neutral line after a 401 sent the user back here (D04 4.0). Reads the URL, so in Suspense. */
function SessionEndedNotice() {
  const params = useSearchParams();
  if (params.get("sesi") !== "berakhir") return null;
  return (
    <p role="status" className="rounded-md border border-border bg-muted px-3.5 py-2.5 text-body text-foreground">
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
    <details className="rounded-md border border-border bg-muted px-3.5 py-2.5 text-label">
      <summary className="cursor-pointer font-semibold text-foreground">Akun contoh (mode tiruan)</summary>
      <ul className="mt-2 space-y-1 text-muted-foreground tabular">
        {accounts.map((a) => (
          <li key={a.role}>
            <span className="font-semibold text-foreground">{ROLE_LABEL[a.role]}:</span> {a.phone_e164} / {a.password}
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
  const [showPassword, setShowPassword] = useState(false);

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
      <section className="relative flex flex-col justify-between gap-8 overflow-hidden bg-primary px-6 pt-8 pb-10 text-primary-foreground lg:w-[46%] lg:p-12 xl:p-16">
        {/* Brandsheet Slide 10 geometric motifs — strictly on bg-primary (K44) */}
        <SentinelFieldPattern className="absolute -top-6 -right-10 h-[340px] w-[340px] lg:top-4 lg:-right-8 lg:h-[460px] lg:w-[420px]" />
        <ProtectiveArcMotif className="absolute right-0 -bottom-2 hidden w-[380px] lg:block" />

        <div className="relative z-10 flex items-center gap-3.5">
          <TarupalaEmblem variant="negative" className="size-12" />
          <span className="text-title-mobile font-bold tracking-tight lg:text-title">Tarupala</span>
        </div>

        <div className="relative z-10 max-w-md space-y-3">
          <p className="text-title-mobile font-bold leading-snug text-accent-sprout lg:text-title">
            Kawal kebun muda sampai panen pertama.
          </p>
          <p className="text-body text-primary-muted-foreground">
            Pemantauan kumbang tanduk untuk koperasi sawit — pemantauan berjalan, peringatan ditindaklanjuti, dan catatan rapi.
          </p>
        </div>

        <ul className="relative z-10 hidden max-w-md divide-y divide-primary-raised border-t border-primary-raised pt-2 lg:block">
          {MODULES.map(({ icon: Icon, name, desc }) => (
            <li key={name} className="flex items-start gap-3 py-3">
              <span aria-hidden className="mt-0.5 grid size-8 shrink-0 place-items-center rounded-md bg-primary-raised text-accent-sprout">
                <Icon className="size-4" />
              </span>
              <div className="min-w-0">
                <p className="text-body font-bold text-primary-foreground">{name}</p>
                <p className="text-label font-normal text-primary-muted-foreground">{desc}</p>
              </div>
            </li>
          ))}
        </ul>
      </section>

      <main className="relative flex flex-1 items-start justify-center overflow-hidden bg-background px-4 py-8 lg:items-center lg:px-10">
        {/* Oil palm plantation backdrop with calm forest-tinted scrim so the white card leads cleanly */}
        <div
          aria-hidden
          className="pointer-events-none absolute inset-0 scale-105 bg-cover bg-center blur-[1px]"
          style={{ backgroundImage: "url('/images/latar-masuk-sawit.jpg')" }}
        />
        <div
          aria-hidden
          className="pointer-events-none absolute inset-0 bg-gradient-to-br from-primary/55 via-scrim/35 to-scrim/55"
        />
        <div className="relative z-10 w-full max-w-[440px]">
          <form
            onSubmit={onSubmit}
            noValidate
            className="space-y-5 rounded-xl border border-border bg-card p-6 shadow-2xl sm:p-8"
            aria-label="Masuk"
          >
            <div className="space-y-1">
              <h1 className="text-title-mobile lg:text-title">Masuk</h1>
              <p className="text-body text-muted-foreground">Gunakan nomor HP dan kata sandi akun koperasi Anda.</p>
            </div>

            <Suspense fallback={null}>
              <SessionEndedNotice />
            </Suspense>

            <div className="space-y-4">
              <div>
                <label htmlFor="phone" className="mb-1.5 block text-label text-foreground">
                  Nomor HP
                </label>
                <input
                  id="phone"
                  name="phone"
                  type="tel"
                  inputMode="tel"
                  autoComplete="tel"
                  placeholder="0812…"
                  className={`${inputClass} tabular`}
                  required
                />
              </div>

              <div>
                <label htmlFor="password" className="mb-1.5 block text-label text-foreground">
                  Kata sandi
                </label>
                <div className="relative">
                  <input
                    id="password"
                    name="password"
                    type={showPassword ? "text" : "password"}
                    autoComplete="current-password"
                    placeholder="Masukan Kata Sandi"
                    className={`${inputClass} pr-12`}
                    required
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((v) => !v)}
                    aria-label={showPassword ? "Sembunyikan kata sandi" : "Tampilkan kata sandi"}
                    className="absolute top-1/2 right-1.5 grid size-10 -translate-y-1/2 cursor-pointer place-items-center rounded-md text-muted-foreground transition-colors hover:bg-muted hover:text-foreground focus-visible:outline-2 focus-visible:outline-ring"
                  >
                    {showPassword ? <EyeOff aria-hidden className="size-5" /> : <Eye aria-hidden className="size-5" />}
                  </button>
                </div>
              </div>
            </div>

            {error && (
              <p role="alert" className="flex items-start gap-2 rounded-md border border-foreground bg-muted px-3.5 py-2.5 text-body text-foreground">
                <CircleAlert aria-hidden className="mt-0.5 size-5 shrink-0" />
                {error}
              </p>
            )}

            <Button type="submit" disabled={!ready || pending} className="h-[52px] w-full">
              {pending ? "Memeriksa…" : "Masuk"}
            </Button>

            {MOCKING && <DemoAccountsHint />}
          </form>
        </div>
      </main>
    </div>
  );
}
