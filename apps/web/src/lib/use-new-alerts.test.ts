import { act, renderHook } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { NEW_BADGE_MS, useNewAlertIds } from "./use-new-alerts";

afterEach(() => vi.useRealTimers());

describe("useNewAlertIds (BARU, W03 langkah 5)", () => {
  it("nothing is new on the first load", () => {
    const { result, rerender } = renderHook(({ ids }) => useNewAlertIds(ids), { initialProps: { ids: undefined as string[] | undefined } });
    expect(result.current.size).toBe(0);
    rerender({ ids: ["a", "b"] });
    expect(result.current.size).toBe(0);
  });

  it("an id that arrives through a later poll is new for ±10 s, then not", () => {
    vi.useFakeTimers();
    const { result, rerender } = renderHook(({ ids }) => useNewAlertIds(ids), { initialProps: { ids: ["a"] } });
    rerender({ ids: ["a", "b"] });
    expect([...result.current]).toEqual(["b"]);
    act(() => vi.advanceTimersByTime(NEW_BADGE_MS - 1));
    expect(result.current.has("b")).toBe(true);
    // a later poll with the same ids does not restart the timer
    rerender({ ids: ["b", "a"] });
    act(() => vi.advanceTimersByTime(1));
    expect(result.current.has("b")).toBe(false);
  });

  it("each new id gets its own 10 s; a returning id is not new again", () => {
    vi.useFakeTimers();
    const { result, rerender } = renderHook(({ ids }) => useNewAlertIds(ids), { initialProps: { ids: ["a"] } });
    rerender({ ids: ["a", "b"] });
    act(() => vi.advanceTimersByTime(6000));
    rerender({ ids: ["a", "b", "c"] });
    expect([...result.current].sort()).toEqual(["b", "c"]);
    act(() => vi.advanceTimersByTime(4000));
    expect([...result.current]).toEqual(["c"]);
    act(() => vi.advanceTimersByTime(6000));
    expect(result.current.size).toBe(0);
    rerender({ ids: ["a", "c"] }); // b closed
    rerender({ ids: ["a", "b", "c"] }); // b back: already seen
    expect(result.current.size).toBe(0);
  });
});
