/**
 * Entry to everything mock-only (MSW worker, demo accounts). App code imports mocks ONLY
 * through this module. When NEXT_PUBLIC_API_MOCKING is not "enabled" at build time,
 * next.config.ts aliases it to load-off.ts, so no contract example and no demo password is
 * in the production bundle (W03 langkah 7). Turbopack still emits chunks for import() in dead
 * branches, hence the alias instead of an `if`.
 */
import type { Role } from "@/lib/nav";

export type DemoAccount = { name: string; phone_e164: string; role: Role; password: string };

export function loadWorker() {
  return import("./browser").then((m) => m.worker);
}

export function loadDemoAccounts(): Promise<DemoAccount[]> {
  return import("./contract-examples.gen.json").then((m) => m.default.demoAccounts as DemoAccount[]);
}
