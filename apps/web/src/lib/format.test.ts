import { describe, expect, it } from "vitest";
import {
  fmtWeekdayDate,
  fmtDate,
  fmtDateRange,
  fmtDateTime,
  fmtDec,
  fmtIsoWeek,
  fmtMonth,
  fmtNum,
  fmtClock,
  fmtTime,
  fromLocalInput,
  toLocalInput,
  isoWeekBounds,
  localDate,
} from "./format";

describe("fmtDec (same as whatsapp/templates.py fmt_dec, ROUND_HALF_UP)", () => {
  // Expected values produced by templates.fmt_dec.
  it.each([
    [10.25, "10,3"],
    [1.005, "1,0"],
    [0.05, "0,1"],
    [-0.05, "-0,1"],
    [-2.25, "-2,3"],
    [9.95, "10,0"],
    [99.95, "100,0"],
    [6, "6,0"],
    [0, "0,0"],
    [37.0, "37,0"],
    [1e-7, "0,0"],
    [123456.789, "123456,8"],
    [0.15, "0,2"],
    [2.675, "2,7"],
  ])("fmtDec(%s) → %s", (x, expected) => {
    expect(fmtDec(x)).toBe(expected);
  });

  it("supports other precisions", () => {
    expect(fmtDec(10.25, 2)).toBe("10,25");
    expect(fmtDec(1.005, 2)).toBe("1,01");
  });
});

describe("fmtNum", () => {
  it("drops decimals for whole numbers", () => {
    expect(fmtNum(37)).toBe("37");
    expect(fmtNum(37.5)).toBe("37,5");
  });
});

describe("dates", () => {
  it("formats a date as 16 Des 2026", () => {
    expect(fmtDate("2026-12-16")).toBe("16 Des 2026");
    expect(fmtMonth("2026-12")).toBe("Desember 2026");
  });

  it("formats ranges like templates.fmt_range", () => {
    expect(fmtDateRange("2026-12-14", "2026-12-20")).toBe("14–20 Des 2026");
    expect(fmtDateRange("2026-11-30", "2026-12-06")).toBe("30 Nov–6 Des 2026");
    expect(fmtDateRange("2026-12-28", "2027-01-03")).toBe("28 Des 2026–3 Jan 2027");
  });

  it("turns an ISO week into its Monday–Sunday range", () => {
    expect(isoWeekBounds("2026-W51")).toEqual(["2026-12-14", "2026-12-20"]);
    expect(fmtIsoWeek("2026-W51")).toBe("14–20 Des 2026");
    expect(fmtIsoWeek("2026-W53")).toBe("28 Des 2026–3 Jan 2027");
    expect(fmtIsoWeek("2027-W01")).toBe("4–10 Jan 2027");
  });
});

describe("times in the cooperative's zone", () => {
  it("shows UTC times in WIB", () => {
    expect(fmtTime("2026-12-16T02:20:11Z")).toBe("09.20 WIB");
    expect(fmtClock("2026-12-16T02:20:11Z")).toBe("09.20");
    expect(fmtClock("2026-12-16T02:20:11Z", "Asia/Makassar")).toBe("10.20");
    expect(fmtTime("2026-12-16T02:20:11Z", "Asia/Jakarta", true)).toBe("09.20.11 WIB");
    expect(fmtDateTime("2026-12-16T02:20:11Z")).toBe("16 Des 2026, 09.20 WIB");
  });

  it("moves the calendar day across midnight", () => {
    expect(localDate("2026-12-15T17:30:00Z")).toBe("2026-12-16");
    expect(fmtDateTime("2026-12-15T17:30:00Z")).toBe("16 Des 2026, 00.30 WIB");
  });

  it("names other Indonesian zones", () => {
    expect(fmtTime("2026-12-16T02:20:11Z", "Asia/Makassar")).toBe("10.20 WITA");
  });
});

describe("fmtWeekdayDate", () => {
  it("a calendar date with its weekday (census date)", () => {
    expect(fmtWeekdayDate("2026-12-16")).toBe("Rabu, 16 Des 2026");
    expect(fmtWeekdayDate("2027-01-10")).toBe("Minggu, 10 Jan 2027");
  });
});

describe("datetime-local in the cooperative's zone (W09)", () => {
  it("toLocalInput: UTC → wall clock of the zone", () => {
    expect(toLocalInput("2026-12-16T02:30:00Z", "Asia/Jakarta")).toBe("2026-12-16T09:30");
    expect(toLocalInput("2026-12-15T18:05:00Z", "Asia/Jakarta")).toBe("2026-12-16T01:05"); // next day in WIB
    expect(toLocalInput("2026-12-16T02:30:00Z", "Asia/Makassar")).toBe("2026-12-16T10:30");
  });

  it("fromLocalInput: wall clock of the zone → UTC, and back", () => {
    expect(fromLocalInput("2026-12-16T09:30", "Asia/Jakarta")).toBe("2026-12-16T02:30:00.000Z");
    expect(fromLocalInput("2026-12-16T01:05", "Asia/Jakarta")).toBe("2026-12-15T18:05:00.000Z");
    expect(toLocalInput(fromLocalInput("2026-12-16T23:59", "Asia/Jayapura")!, "Asia/Jayapura")).toBe("2026-12-16T23:59");
  });

  it("fromLocalInput: not a date → null", () => {
    expect(fromLocalInput("", "Asia/Jakarta")).toBeNull();
    expect(fromLocalInput("16/12/2026 09:30", "Asia/Jakarta")).toBeNull();
  });
});
