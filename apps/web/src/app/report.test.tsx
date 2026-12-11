/**
 * W06: Rekap bulanan (L-R1) and its print version (L-R2), as the real app against MSW serving
 * MonthlyReportDemo (2026-12). "This month" comes from OverviewDemo.server_time (16 Des 2026).
 */
import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { Role } from "@/lib/nav";
import { mockSession } from "@/mocks/handlers";
import { server } from "@/mocks/node";
import { renderApp } from "@/test/render-app";
import { setViewport } from "@/test/viewport";

vi.mock("next/navigation", async () => (await import("@/test/navigation-mock")).navigationMock);

afterEach(() => vi.restoreAllMocks());

async function openReport(role: Role = "ics_officer", width = 360) {
  setViewport(width);
  mockSession.set(role);
  renderApp("/dasbor/rekap");
  await screen.findByTestId("app-header");
  await screen.findByTestId("closed-line");
}

const hasSim = (el: HTMLElement) => within(el).queryAllByText(/^simulasi$/i).length > 0;

describe("Rekap bulanan HP 360 (L-R1)", () => {
  it("MonthlyReportDemo: Desember 2026, 4 / 2 / 1, 1 dari 4 ditutup, Belum ditutup Merah → Kuning", async () => {
    await openReport();
    expect(screen.getByRole("heading", { level: 1, name: "Rekap bulanan" })).toBeInTheDocument();
    expect(screen.getByTestId("report-month")).toHaveTextContent("Desember 2026");
    expect(screen.getByTestId("count-alerts")).toHaveTextContent("4peringatan");
    expect(screen.getByTestId("count-actions")).toHaveTextContent("2tindakan");
    expect(screen.getByTestId("count-census")).toHaveTextContent("1sensus");
    expect(screen.getByTestId("closed-line")).toHaveTextContent("1 dari 4 peringatan sudah ditutup");

    const open = screen.getAllByTestId("open-alert");
    expect(open.map((o) => o.querySelector("[data-level]")!.getAttribute("data-level"))).toEqual(["red", "yellow", "yellow"]);
    expect(open[0]).toHaveTextContent("MerahBanyak pokok terserang");
    expect(open[1]).toHaveTextContent("Air gambut turun");
    expect(open[2]).toHaveTextContent("Kumbang banyak tertangkap");
    expect(open.map(hasSim)).toEqual([false, false, true]);
    expect(open[0]).toHaveTextContent("Dibuka 16 Des 2026 · belum ditindaklanjuti");
    expect(screen.getByTestId("print-button")).toHaveTextContent("Cetak");
  });

  it("(b) in folds: Angka lain (113 ekor SIMULASI, 58,6 mm), alerts with notes, 2 actions, 1 census", async () => {
    await openReport("manager");
    const numbers = screen.getByTestId("fold-numbers");
    expect(numbers.tagName).toBe("DETAILS");
    expect(numbers).not.toHaveAttribute("open");
    expect(within(numbers).getByTestId("catch-total")).toHaveTextContent("113 ekor kumbang tertangkap");
    expect(hasSim(within(numbers).getByTestId("catch-total"))).toBe(true);
    expect(within(numbers).getByTestId("rain-total")).toHaveTextContent("58,6 mm hujan");
    expect(hasSim(within(numbers).getByTestId("rain-total"))).toBe(false);

    const alerts = screen.getByTestId("fold-alerts");
    expect(alerts).toHaveTextContent("Peringatan bulan ini (4)");
    expect(alerts).toHaveTextContent("Catatan: Tanaman di sekitar S1 dicek: 4 pokok berlubang di pucuk.");
    expect(alerts).toHaveTextContent("Sudah ditutup");
    expect(within(alerts).getAllByText(/Belum ditindaklanjuti/)).toHaveLength(3);

    const actions = screen.getByTestId("fold-actions");
    expect(actions).toHaveTextContent("Tindakan (2)");
    expect(actions).toHaveTextContent("Pengecekan");
    expect(actions).toHaveTextContent("4 pokok berlubang");
    expect(actions).toHaveTextContent("Larva dikumpulkan");
    expect(actions).toHaveTextContent("37 larva");

    const census = screen.getByTestId("fold-census");
    expect(census).toHaveTextContent("Sensus (1)");
    expect(census).toHaveTextContent("Blok B3, 16 Des 2026");
    expect(census).toHaveTextContent("6,0 pokok terserang per ha (6 dari 136 pokok, 1 ha)");
    expect(screen.queryByTestId("table-alerts")).toBeNull();
  });

  it("month picker: ← loads November (empty), → back to December; no month after this one", async () => {
    await openReport();
    const next = screen.getByRole("button", { name: "Bulan berikutnya" });
    expect(next).toBeDisabled();
    const periods: string[] = [];
    const on = ({ request }: { request: Request }) => {
      const m = /\/reports\/monthly\/([^/]+)$/.exec(new URL(request.url).pathname);
      if (m) periods.push(m[1]);
    };
    server.events.on("request:start", on);
    try {
      fireEvent.click(screen.getByRole("button", { name: "Bulan sebelumnya" }));
      await waitFor(() => expect(screen.getByTestId("report-month")).toHaveTextContent("November 2026"));
      await waitFor(() => expect(screen.getByTestId("closed-line")).toHaveTextContent("Tidak ada peringatan Kuning atau Merah bulan ini"));
      expect(screen.getByTestId("count-alerts")).toHaveTextContent("0peringatan");
      expect(screen.getByText("Semua peringatan bulan ini sudah ditutup.")).toBeInTheDocument();
      expect(screen.getByRole("button", { name: "Bulan berikutnya" })).toBeEnabled();
      fireEvent.click(screen.getByRole("button", { name: "Bulan berikutnya" }));
      await waitFor(() => expect(screen.getByTestId("report-month")).toHaveTextContent("Desember 2026"));
      await waitFor(() => expect(screen.getByTestId("count-alerts")).toHaveTextContent("4peringatan"));
    } finally {
      server.events.removeListener("request:start", on);
    }
    expect(periods[0]).toBe("2026-11");
  });
});

describe("Rekap desktop 1280 (RR7)", () => {
  it("everything at once as tables: alerts with follow-up and notes, actions, census, weekly catch", async () => {
    await openReport("ics_officer", 1280);
    expect(screen.queryByTestId("fold-alerts")).toBeNull();
    const rows = within(screen.getByTestId("table-alerts")).getAllByTestId("report-alert-row");
    expect(rows).toHaveLength(4);
    expect(rows[0]).toHaveTextContent("Rata-rata tangkapan 12,5 ekor/perangkap; tertinggi S1 blok B3 (17)");
    expect(rows[0]).toHaveTextContent("Sudah ditutup");
    expect(rows[0]).toHaveTextContent("Larva dikumpulkan dari tumpukan batang tua");
    expect(rows.slice(1).map((r) => r.textContent)).toEqual(rows.slice(1).map(() => expect.stringContaining("Belum ditindaklanjuti")));
    expect(rows.map(hasSim)).toEqual([true, true, false, false]);

    expect(within(screen.getByTestId("table-actions")).getAllByRole("row")).toHaveLength(3);
    expect(screen.getByTestId("table-census")).toHaveTextContent("136");
    const weekly = screen.getByTestId("table-weekly");
    expect(within(weekly).getAllByRole("row")).toHaveLength(4);
    expect(weekly).toHaveTextContent("S1 fisik");
    expect(weekly).toHaveTextContent("S2 simulasi");
    expect(weekly).toHaveTextContent("14–20 Des 2026");
    expect(weekly).toHaveTextContent("10,3");
    expect(screen.getByTestId("catch-total")).toHaveTextContent("113 ekor");
    expect(screen.getByTestId("rain-total")).toHaveTextContent("58,6 mm");
  });
});

describe("Rekap versi cetak (L-R2)", () => {
  it("print classes: shell and controls hidden, letterhead shown; Cetak calls window.print", async () => {
    const print = vi.spyOn(window, "print").mockImplementation(() => {});
    await openReport("manager", 1280);
    expect(screen.getByTestId("app-header").className).toMatch(/\bprint:hidden\b/);
    expect(screen.getByTestId("side-nav").className).toMatch(/\bprint:hidden\b/);
    expect(screen.getByTestId("print-button").parentElement!.className).toMatch(/\bprint:hidden\b/);
    expect(screen.getByRole("navigation", { name: "Pilih bulan" }).className).toMatch(/\bprint:hidden\b/);

    const head = screen.getByTestId("print-letterhead");
    expect(head.className).toMatch(/\bhidden\b.*\bprint:block\b/);
    expect(head).toHaveTextContent("Tarupala");
    expect(head).toHaveTextContent("Rekap bulanan PHT Desember 2026");
    expect(head).toHaveTextContent("KUD Percontohan Tarupala · Kampar, Riau · 100 ha");
    expect(head).toHaveTextContent("Dibuat 16 Des 2026, 09.25 WIB");
    expect(head.querySelector("img")).toBeNull(); // no raster logo

    fireEvent.click(screen.getByTestId("print-button"));
    expect(print).toHaveBeenCalledTimes(1);
  });

  it("printing from a phone switches to the full tables (beforeprint), and back after", async () => {
    await openReport("manager", 360);
    expect(screen.queryByTestId("table-alerts")).toBeNull();
    act(() => {
      window.dispatchEvent(new Event("beforeprint"));
    });
    expect(screen.getByTestId("table-alerts")).toBeInTheDocument();
    expect(screen.queryByTestId("fold-alerts")).toBeNull();
    act(() => {
      window.dispatchEvent(new Event("afterprint"));
    });
    await waitFor(() => expect(screen.getByTestId("fold-alerts")).toBeInTheDocument());
  });

  it("A4 portrait page rule in globals.css", () => {
    const css = readFileSync(resolve(import.meta.dirname, "globals.css"), "utf8");
    expect(css).toMatch(/@page\s*\{[^}]*size:\s*A4 portrait/);
  });
});
