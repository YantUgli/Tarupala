// Server-side stand-in for "msw/browser" (its package export is null under the node
// condition). Never called: the worker only starts in the browser (providers.tsx).
export function setupWorker(): never {
  throw new Error("msw/browser is browser-only");
}
