import { describe, expect, it } from "vitest";
import { toE164 } from "./phone";

describe("toE164", () => {
  it("accepts the ways people type an Indonesian number", () => {
    expect(toE164("+6281200000002")).toBe("+6281200000002");
    expect(toE164("081200000002")).toBe("+6281200000002");
    expect(toE164("0812-0000-0002")).toBe("+6281200000002");
    expect(toE164("62 812 0000 0002")).toBe("+6281200000002");
  });
  it("leaves anything else to the API", () => {
    expect(toE164(" abc ")).toBe("abc");
  });
});
