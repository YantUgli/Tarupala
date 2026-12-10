import createClient from "openapi-fetch";
import type { components, paths } from "./schema";

/** All requests go to /api/v1 on the same origin (Caddy routes /api/* to the api service). */
export const API_BASE = "/api/v1";

function baseUrl() {
  // openapi-fetch builds a Request, which needs an absolute URL outside the browser (tests).
  return typeof window === "undefined" ? API_BASE : new URL(API_BASE, window.location.origin).href;
}

export const api = createClient<paths>({
  baseUrl: baseUrl(),
  credentials: "include",
  // Look fetch up on every call so MSW (node) interception installed later still applies.
  fetch: (request) => globalThis.fetch(request),
});

export type Schemas = components["schemas"];
export type Overview = Schemas["Overview"];
export type CensusSurveyCreate = Schemas["CensusSurveyCreate"];
