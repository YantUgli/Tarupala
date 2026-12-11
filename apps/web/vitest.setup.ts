import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterAll, afterEach, beforeAll } from "vitest";
import { mockSession, resetCensusMock, resetDemoMock } from "./src/mocks/handlers";
import { server } from "./src/mocks/node";

beforeAll(() => server.listen({ onUnhandledFrame: "error" }));
afterEach(() => {
  cleanup();
  server.resetHandlers();
  mockSession.set(null);
  resetCensusMock();
  resetDemoMock();
  localStorage.clear();
  document.documentElement.removeAttribute("data-stage");
});
afterAll(() => server.close());
