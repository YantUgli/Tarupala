"use client";

import { useState, type FormEvent } from "react";
import { AppShell } from "@/components/app-shell";
import { useApiReady } from "@/components/providers";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api/client";

const inputClass =
  "h-12 w-full rounded-md border border-input bg-card px-3 text-body focus-visible:outline-2 focus-visible:outline-ring";

/** Placeholder sign-in. Real session handling and role-based navigation are ticket W02. */
export default function SignInPage() {
  const [message, setMessage] = useState<string | null>(null);
  const ready = useApiReady();

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const { data } = await api.POST("/auth/login", {
      body: { phone_e164: String(form.get("phone")), password: String(form.get("password")) },
    });
    setMessage(data ? `Masuk sebagai ${data.user.name}.` : "Nomor HP atau kata sandi salah.");
  }

  return (
    <AppShell title="Masuk">
      <form onSubmit={onSubmit} className="max-w-sm space-y-4 rounded-lg border border-border bg-card p-4">
        <div>
          <label htmlFor="phone" className="mb-1 block text-label">
            Nomor HP
          </label>
          <input id="phone" name="phone" type="tel" inputMode="tel" autoComplete="tel" placeholder="+62812…" className={inputClass} required />
        </div>
        <div>
          <label htmlFor="password" className="mb-1 block text-label">
            Kata sandi
          </label>
          <input id="password" name="password" type="password" autoComplete="current-password" className={inputClass} required />
        </div>
        <Button type="submit" disabled={!ready} className="w-full">
          Masuk
        </Button>
        {message && (
          <p role="status" className="text-body">
            {message}
          </p>
        )}
      </form>
    </AppShell>
  );
}
