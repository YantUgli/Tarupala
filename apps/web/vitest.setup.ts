import "@testing-library/jest-dom/vitest";
import "fake-indexeddb/auto";
import { IDBFactory } from "fake-indexeddb";
import { cleanup } from "@testing-library/react";
import { afterAll, afterEach, beforeAll } from "vitest";
import { resetQueueConnection } from "./src/lib/census-queue";
import { resetCensusSync } from "./src/lib/census-sync";
import { mockSession, resetCensusMock, resetDemoMock } from "./src/mocks/handlers";
import { server } from "./src/mocks/node";

beforeAll(() => server.listen({ onUnhandledFrame: "error" }));
afterEach(() => {
  cleanup();
  // The phone queue (IndexedDB) and the in-memory send state start empty in every test.
  resetQueueConnection();
  resetCensusSync();
  globalThis.indexedDB = new IDBFactory();
  server.resetHandlers();
  mockSession.set(null);
  resetCensusMock();
  resetDemoMock();
  localStorage.clear();
  document.documentElement.removeAttribute("data-stage");
});
afterAll(() => server.close());
