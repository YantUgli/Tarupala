/** Production stand-in for load.ts (aliased in next.config.ts): no mocks, no demo data. */
import type { loadDemoAccounts as LoadDemoAccounts, loadWorker as LoadWorker } from "./load";

export type { DemoAccount } from "./load";

export const loadWorker: typeof LoadWorker = () => Promise.reject(new Error("mocking is off in this build"));
export const loadDemoAccounts: typeof LoadDemoAccounts = () => Promise.resolve([]);
