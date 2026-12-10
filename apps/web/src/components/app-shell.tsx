import Link from "next/link";
import type { ReactNode } from "react";

// Skeleton shell only. Role-based navigation and phone/desktop layouts are ticket W02.
const LINKS = [
  { href: "/dasbor", label: "Dasbor" },
  { href: "/dasbor/rekap", label: "Rekap" },
  { href: "/sensus", label: "Sensus" },
  { href: "/masuk", label: "Masuk" },
] as const;

export function AppShell({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="flex min-h-full flex-1 flex-col">
      <header className="bg-primary text-primary-foreground">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
          <span className="text-body-lg">Tarupala</span>
          <nav aria-label="Navigasi kerangka" className="flex flex-wrap gap-4 text-label">
            {LINKS.map((l) => (
              <Link key={l.href} href={l.href} className="text-primary-muted-foreground hover:text-primary-foreground">
                {l.label}
              </Link>
            ))}
          </nav>
        </div>
      </header>
      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-6">
        <h1 className="mb-4 text-title-mobile md:text-title">{title}</h1>
        {children}
      </main>
    </div>
  );
}
