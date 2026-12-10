import { http, HttpResponse } from "msw/http";
import generated from "./contract-examples.gen.json";

/**
 * One handler per contract operation that has an example, serving that example verbatim.
 * Data comes from contract-examples.gen.json (generated from contracts/openapi.yaml by
 * `pnpm gen:api`), never copied by hand.
 */
export const contract = generated as {
  contractVersion: string;
  examples: Record<string, unknown>;
  operations: Array<{
    operationId: string;
    priority: string;
    method: "get" | "post" | "put" | "patch" | "delete";
    path: string;
    status: number;
    example: string | null;
    body: unknown;
  }>;
  notMocked: Array<{ operationId: string; priority: string }>;
};

/** "/cooperatives/{cooperative_id}" → "*\/api/v1/cooperatives/:cooperative_id" (any origin). */
export function toMswPath(path: string) {
  return "*/api/v1" + path.replace(/\{(\w+)\}/g, ":$1");
}

export const handlers = contract.operations.map((op) =>
  http[op.method](toMswPath(op.path), () =>
    op.body === null
      ? new HttpResponse(null, { status: op.status })
      : HttpResponse.json(op.body as Record<string, unknown>, { status: op.status }),
  ),
);
