import createClient, { type Middleware } from "openapi-fetch";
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

/**
 * 401 from any API call means the session is gone (D04 4.0): the app goes back to /masuk with
 * a neutral message. Providers registers the handler. Not for login (wrong password) and not
 * for /auth/me: the app shell handles that one, because a first visit without any session is
 * not "session ended".
 */
let onUnauthorized: (() => void) | null = null;
export function setUnauthorizedHandler(fn: (() => void) | null) {
  onUnauthorized = fn;
}

const sessionGuard: Middleware = {
  onResponse({ request, response }) {
    const path = new URL(request.url).pathname;
    if (response.status === 401 && !path.endsWith("/auth/login") && !path.endsWith("/auth/me")) onUnauthorized?.();
  },
};
/**
 * CSRF rule (01 §7, K47): every POST/PUT/PATCH/DELETE must carry `Content-Type:
 * application/json`, even without a body, or the API answers 422. openapi-fetch only sets it
 * when there is a body, so bodiless calls such as POST /auth/logout get it here.
 */
export const jsonContentType: Middleware = {
  onRequest({ request }) {
    if (request.method !== "GET" && request.method !== "HEAD" && !request.headers.has("Content-Type")) {
      request.headers.set("Content-Type", "application/json");
    }
    return request;
  },
};

api.use(jsonContentType, sessionGuard);

/** An API answer that is not 2xx. `status` 0 = no answer at all (network down). */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code?: string,
    /** Problem `detail`, or the first `errors[].message` of a 422: a plain sentence from the API. */
    readonly detail?: string,
  ) {
    super(status === 0 ? "network" : `API ${status}${code ? ` ${code}` : ""}`);
    this.name = "ApiError";
  }
}

/** True when the server could not be reached (D04 4.0 "Luring / server tak terjangkau"). */
export function isOffline(error: unknown): boolean {
  if (error instanceof ApiError) return error.status === 0 || error.status === 502 || error.status === 503 || error.status === 504;
  return error instanceof TypeError; // fetch() rejects with TypeError when the network is down
}

/** Await an openapi-fetch call: data on 2xx, ApiError otherwise (network errors included). */
export async function unwrap<T>(p: Promise<{ data?: T; error?: unknown; response: Response }>): Promise<T> {
  let result: Awaited<typeof p>;
  try {
    result = await p;
  } catch {
    throw new ApiError(0);
  }
  const { data, error, response } = result;
  if (error !== undefined || data === undefined) {
    const problem = typeof error === "object" && error ? (error as Partial<Schemas["Problem"]>) : {};
    const code = problem.code !== undefined ? String(problem.code) : undefined;
    const detail = problem.errors?.[0]?.message ?? problem.detail;
    throw new ApiError(response.status, code, typeof detail === "string" ? detail : undefined);
  }
  return data;
}

export type Schemas = components["schemas"];
export type Overview = Schemas["Overview"];
export type CensusSurveyCreate = Schemas["CensusSurveyCreate"];
