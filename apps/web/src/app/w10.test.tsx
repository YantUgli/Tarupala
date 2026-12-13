/**
 * W10: Grafik hujan 30 hari and air gambut 48 jam (L-G2), the Beranda rows that open them, and
 * Riwayat sensus (L-C6). The real app against MSW; the series follow the overview like the API.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { http, HttpResponse } from "msw/http";
import { describe, expect, it, vi } from "vitest";
import type { Overview, Schemas } from "@/lib/api/client";
import type { Role } from "@/lib/nav";
import { contract, mockSession, toMswPath } from "@/mocks/handlers";
import { server } from "@/mocks/node";
import { renderApp } from "@/test/render-app";
import { setViewport } from "@/test/viewport";

vi.mock("next/navigation", async () => (await import("@/test/navigation-mock")).navigationMock);

type Rain = Schemas["RainDailySeries"];
type Peat = Schemas["PeatDepthSeries"];
const demo = contract.examples.OverviewDemo as Overview;
const COOP = demo.cooperative.id;
const path = (operationId: string) => {
  const o = contract.operations.find((x) => x.operationId === operationId) ?? contract.notMocked.find((x) => x.operationId === operationId)!;
  return toMswPath(o.path);
};
const RAIN_KEY = `GET /api/v1/cooperatives/${COOP}/series/rain-daily`;
const PEAT_KEY = `GET /api/v1/cooperatives/${COOP}/series/peat-depth`;
const OVERVIEW_KEY = `GET /api/v1/cooperatives/${COOP}/overview`;
const H1 = "50000000-0000-4000-8000-000000000011";
const G1 = "50000000-0000-4000-8000-000000000021";

async function openAs(role: Role, url: string, width = 360) {
  setViewport(width);
  mockSession.set(role);
  renderApp(url);
  await screen.findByTestId("app-header");
}

function serveOverview(body: Overview) {
  server.use(http.get(path("getOverview"), () => HttpResponse.json(body)));
}
const withPoint = (id: string, patch: object): Overview => ({ ...demo, points: demo.points.map((p) => (p.id === id ? { ...p, ...patch } : p)) });

function serveRain(values: (number | null)[], isSimulated = false) {
  const days = values.map((_, i) => `2026-12-${String(16 - (values.length - 1 - i)).padStart(2, "0")}`);
  const body: Rain = { days, gauges: [{ monitoring_point_id: H1, code: "H1", is_simulated: isSimulated, values_mm: values }] };
  server.use(http.get(path("getRainDailySeries"), () => HttpResponse.json(body)));
}
function servePeat(over: Partial<Peat>) {
  const base = contract.operations.find((o) => o.operationId === "getPeatDepthSeries")!.body as Peat;
  server.use(http.get(path("getPeatDepthSeries"), () => HttpResponse.json({ ...base, ...over })));
}

async function countRequests(fn: (counts: Map<string, number>) => Promise<void>) {
  const counts = new Map<string, number>();
  const on = ({ request }: { request: Request }) => {
    const key = `${request.method} ${new URL(request.url).pathname}`;
    counts.set(key, (counts.get(key) ?? 0) + 1);
  };
  server.events.on("request:start", on);
  try {
    await fn(counts);
  } finally {
    server.events.removeListener("request:start", on);
  }
}
const alertColours = (el: HTMLElement) => expect(el.innerHTML).not.toMatch(/alert-(yellow|red)|data-level/);

describe("Grafik: Hujan (L-G2)", () => {
  it("hari ini dan 7 hari terakhir dengan satu desimal dan koma; null bukan 0", async () => {
    serveRain([0, 3, null, 2.4, 0, 1.25, 1.6, 0.3, null, 1, 0, 4.5, 1.2, 1], false);
    await openAs("manager", "/dasbor/grafik");
    const rain = await screen.findByTestId("rain-section");
    await within(rain).findByTestId("rain-today");
    expect(within(rain).getByTestId("rain-today")).toHaveTextContent("1,0");
    // last 7 days: 0.3, (null), 1, 0, 4.5, 1.2, 1 → 8
    expect(within(rain).getByTestId("rain-week")).toHaveTextContent("8,0");
    const bars = within(rain).getAllByTestId(/^rain-bar/);
    expect(bars).toHaveLength(14);
    const gaps = bars.filter((b) => b.dataset.empty === "true");
    expect(gaps).toHaveLength(2);
    for (const g of gaps) expect(g.querySelector("[data-mm]")).toBeNull(); // no 0 mm bar for a missing day
    fireEvent.click(gaps[0]);
    expect(within(rain).getByTestId("rain-readout")).toHaveTextContent("tidak ada data");
    expect(within(rain).getByTestId("rain-readout")).not.toHaveTextContent("0,0 mm");
    // as a table: the same two days read "tidak ada data", not 0
    fireEvent.click(within(rain).getByRole("button", { name: "Lihat hujan sebagai tabel" }));
    const table = await within(rain).findByTestId("rain-table");
    expect(within(table).getAllByText("tidak ada data")).toHaveLength(2);
    alertColours(rain);
  });

  it("lencana SIMULASI hanya bila is_simulated", async () => {
    serveRain([1, 2, 3], true);
    await openAs("ics_officer", "/dasbor/grafik");
    const rain = await screen.findByTestId("rain-H1");
    expect(within(rain).getByText(/simulasi/i)).toBeInTheDocument();
  });

  it("tanpa is_simulated: tidak ada lencana", async () => {
    serveRain([1, 2, 3], false);
    await openAs("ics_officer", "/dasbor/grafik");
    const rain = await screen.findByTestId("rain-H1");
    expect(within(rain).queryByText(/simulasi/i)).toBeNull();
  });

  it("MSW: 30 hari berakhir di hari ini milik overview, ada satu hari tanpa data", async () => {
    await openAs("manager", "/dasbor/grafik");
    const rain = await screen.findByTestId("rain-section");
    await within(rain).findByTestId("rain-today");
    expect(within(rain).getAllByTestId(/^rain-bar/)).toHaveLength(30);
    expect(within(rain).getByTestId("rain-today")).toHaveTextContent("1,0"); // overview H1 today_mm = 1
  });
});

describe("Grafik: Air gambut (L-G2)", () => {
  it("garis 35 dan 40 diambil dari respons, kedalaman ke bawah, tanpa warna Kuning/Merah", async () => {
    servePeat({ warning_line_cm: 33, max_depth_cm: 38 });
    await openAs("manager", "/dasbor/grafik");
    const well = await screen.findByTestId("peat-G1");
    const line = await within(well).findByTestId("peat-line");
    expect(within(well).getByTestId("peat-ref-warning")).toHaveAttribute("data-cm", "33");
    expect(within(well).getByTestId("peat-ref-max")).toHaveAttribute("data-cm", "38");
    expect(line).toHaveTextContent("peringatan 33 cm");
    expect(line).toHaveTextContent("batas 38 cm");
    // depth grows downward: the 33 line sits above the 38 line (smaller y)
    const y = (id: string) => Number(within(well).getByTestId(id).querySelector("line")!.getAttribute("y1"));
    expect(y("peat-ref-warning")).toBeLessThan(y("peat-ref-max"));
    alertColours(screen.getByTestId("peat-section"));
    expect(within(well).getByTestId("peat-now")).toHaveTextContent("37"); // same component as the Beranda row
    expect(within(well).getByTestId("peat-scale")).toBeInTheDocument();
  });

  it("contoh kontrak: 35 dan 40", async () => {
    await openAs("manager", "/dasbor/grafik");
    const well = await screen.findByTestId("peat-G1");
    await within(well).findByTestId("peat-line");
    expect(within(well).getByTestId("peat-ref-warning")).toHaveAttribute("data-cm", "35");
    expect(within(well).getByTestId("peat-ref-max")).toHaveAttribute("data-cm", "40");
  });

  it("SIMULASI dari is_simulated, hilang bila false", async () => {
    servePeat({ is_simulated: true });
    await openAs("manager", "/dasbor/grafik");
    expect(within(await screen.findByTestId("peat-G1")).getByText(/simulasi/i)).toBeInTheDocument();
  });

  it("is_simulated false → tanpa lencana", async () => {
    servePeat({ is_simulated: false });
    await openAs("manager", "/dasbor/grafik");
    const well = await screen.findByTestId("peat-G1");
    await within(well).findByTestId("peat-line");
    expect(within(well).queryByText(/simulasi/i)).toBeNull();
  });

  it("tanpa bacaan 48 jam → kalimat biasa, tanpa grafik", async () => {
    servePeat({ readings: [] });
    await openAs("manager", "/dasbor/grafik");
    expect(await screen.findByTestId("peat-empty")).toBeInTheDocument();
  });
});

describe("Grafik: muat ulang tanpa polling (K34)", () => {
  it("hujan dimuat ulang saat today_mm berubah, bukan saat server_time saja", async () => {
    await countRequests(async (counts) => {
      await openAs("manager", "/dasbor/grafik");
      await screen.findByTestId("rain-today");
      expect(counts.get(RAIN_KEY)).toBe(1);
      serveOverview({ ...demo, server_time: "2026-12-16T02:25:00Z" });
      const before = counts.get(OVERVIEW_KEY) ?? 0;
      await waitFor(() => expect(counts.get(OVERVIEW_KEY)).toBeGreaterThan(before + 1), { timeout: 8000 });
      expect(counts.get(RAIN_KEY)).toBe(1);
      expect(counts.get(PEAT_KEY)).toBe(1);
      serveRain([0, 1, 2]); // what the API would now answer
      serveOverview(withPoint(H1, { rain: { today_mm: 2, week_to_date_mm: 4.4 } }));
      await waitFor(() => expect(counts.get(RAIN_KEY)).toBe(2), { timeout: 8000 });
      expect(counts.get(PEAT_KEY)).toBe(1);
      await waitFor(() => expect(screen.getByTestId("rain-today")).toHaveTextContent("2,0"), { timeout: 4000 });
    });
  }, 40000);

  it("gambut dimuat ulang saat depth_cm berubah (36 → 37), hujan tidak", async () => {
    await countRequests(async (counts) => {
      await openAs("manager", "/dasbor/grafik");
      await screen.findByTestId("peat-line");
      expect(counts.get(PEAT_KEY)).toBe(1);
      serveOverview(withPoint(G1, { peat: { depth_cm: 38, zone: "near_limit", measured_at: "2026-12-16T02:21:10Z" } }));
      await waitFor(() => expect(counts.get(PEAT_KEY)).toBe(2), { timeout: 8000 });
      expect(counts.get(RAIN_KEY)).toBe(1);
      await waitFor(() => expect(screen.getByTestId("peat-now")).toHaveTextContent("38"), { timeout: 4000 });
    });
  }, 40000);
});

describe("Beranda → Grafik (L-B1)", () => {
  it("HP: baris Hujan dan Air gambut menuju #hujan dan #gambut", async () => {
    await openAs("manager", "/dasbor");
    const rain = await screen.findByTestId("garden-rain");
    expect(within(rain).getByRole("link")).toHaveAttribute("href", "/dasbor/grafik#hujan");
    expect(within(screen.getByTestId("garden-peat")).getByRole("link")).toHaveAttribute("href", "/dasbor/grafik#gambut");
    expect(within(screen.getByTestId("garden-catch")).getByRole("link")).toHaveAttribute("href", "/dasbor/grafik");
  });

  it("desktop: judul ubin Hujan dan Air gambut menjadi tautan", async () => {
    await openAs("manager", "/dasbor", 1280);
    expect(within(await screen.findByTestId("garden-rain")).getByRole("link", { name: "Hujan" })).toHaveAttribute("href", "/dasbor/grafik#hujan");
    expect(within(screen.getByTestId("garden-peat")).getByRole("link", { name: "Air gambut" })).toHaveAttribute("href", "/dasbor/grafik#gambut");
  });

  it("bagian di Grafik punya id yang dituju tautan itu", async () => {
    await openAs("manager", "/dasbor/grafik");
    expect((await screen.findByTestId("rain-section")).id).toBe("hujan");
    expect(screen.getByTestId("peat-section").id).toBe("gambut");
  });

  it("petugas lapangan bisa membuka Grafik dan melihat dua bagian itu", async () => {
    await openAs("field_officer", "/dasbor/grafik");
    expect(await screen.findByTestId("rain-section")).toBeInTheDocument();
    expect(await screen.findByTestId("peat-G1")).toBeInTheDocument();
  });
});

describe("Riwayat sensus (L-C6)", () => {
  it("HP: kartu per isian, terbaru di atas, '–' bila pelepah tidak diamati", async () => {
    await openAs("ics_officer", "/dasbor/sensus");
    const list = await screen.findByTestId("census-list");
    const cards = within(list).getAllByTestId("census-item");
    expect(cards).toHaveLength(20); // first page
    expect(cards[0]).toHaveTextContent("Blok B3");
    expect(cards[0]).toHaveTextContent("Petugas Lapangan Contoh");
    expect(cards[0]).toHaveTextContent("per ha");
    expect(cards[0]).toHaveTextContent("Pelepah rusak: 5,0%");
    alertColours(screen.getByRole("heading", { level: 1 }).parentElement!);
  });

  it("damaged_frond_pct null → '–', bukan 0", async () => {
    const survey = (contract.examples.CensusSurveyDemo as Schemas["CensusSurvey"]);
    server.use(http.get(path("listCensusSurveys"), () => HttpResponse.json({ items: [survey], next_before: null })));
    await openAs("manager", "/dasbor/sensus");
    expect(await screen.findByTestId("census-item")).toHaveTextContent("Pelepah rusak: –");
    expect(screen.getByTestId("census-item")).not.toHaveTextContent("0%");
  });

  it("desktop: tabel dengan kolom yang sama", async () => {
    await openAs("manager", "/dasbor/sensus", 1280);
    const table = await screen.findByTestId("census-table");
    for (const h of ["Blok", "Tanggal", "Pokok diamati", "Terserang", "Terserang per ha", "Pelepah rusak", "Petugas"]) {
      expect(within(table).getByRole("columnheader", { name: h })).toBeInTheDocument();
    }
    expect(within(table).getAllByTestId("census-item")).toHaveLength(20);
  });

  it("Muat lebih banyak memakai next_before; sesudah halaman terakhir tombolnya hilang", async () => {
    const seen: (string | null)[] = [];
    const on = ({ request }: { request: Request }) => {
      const u = new URL(request.url);
      if (u.pathname.endsWith("/census-surveys") && !u.searchParams.has("block_id")) seen.push(u.searchParams.get("before"));
    };
    server.events.on("request:start", on);
    try {
      await openAs("manager", "/dasbor/sensus");
      await screen.findByTestId("census-list");
      fireEvent.click(await screen.findByRole("button", { name: "Muat lebih banyak" }));
      await waitFor(() => expect(within(screen.getByTestId("census-list")).getAllByTestId("census-item")).toHaveLength(26));
      expect(seen[0]).toBeNull();
      expect(seen[1]).toMatch(/^\d{4}-\d\d-\d\dT/); // before = next_before of page 1
      expect(screen.queryByRole("button", { name: "Muat lebih banyak" })).toBeNull();
    } finally {
      server.events.removeListener("request:start", on);
    }
  });

  it("saringan blok: block_id dikirim, daftar hanya blok itu; Semua blok mengembalikan", async () => {
    await openAs("manager", "/dasbor/sensus");
    await screen.findByTestId("census-list");
    const select = await screen.findByLabelText("Blok");
    await screen.findByRole("option", { name: "Blok B4" });
    fireEvent.change(select, { target: { value: "b0000000-0000-4000-8000-000000000004" } });
    await waitFor(() => expect(within(screen.getByTestId("census-list")).getAllByTestId("census-item")).toHaveLength(1));
    expect(screen.getByTestId("census-list")).toHaveTextContent("Blok B4");
    fireEvent.change(select, { target: { value: "" } });
    await waitFor(() => expect(within(screen.getByTestId("census-list")).getAllByTestId("census-item")).toHaveLength(20));
    expect(screen.getByRole("option", { name: "Semua blok" })).toBeInTheDocument();
  });

  it("ringkasan: tanggal terakhir per blok, blok yang belum disensus bulan ini disebut netral", async () => {
    await openAs("field_officer", "/dasbor/sensus");
    const summary = await screen.findByTestId("census-summary");
    expect(await within(summary).findByTestId("census-last-B3")).not.toHaveTextContent("belum");
    expect(within(summary).getByTestId("census-last-B5")).toHaveTextContent("belum pernah disensus");
    expect(within(summary).getByTestId("census-last-B4")).toHaveTextContent("belum bulan ini");
    expect(within(summary).getByTestId("census-missing")).toHaveTextContent("Belum disensus bulan ini: B4, B5, B6");
    alertColours(summary);
  });

  it("petugas lapangan: kartu antrean W08 tidak ikut tercampur, tautan dari Beranda petugas", async () => {
    await openAs("field_officer", "/sensus");
    expect(await screen.findByTestId("history-link")).toHaveAttribute("href", "/dasbor/sensus");
  });

  it("gagal memuat → kalimat biasa dengan tombol Coba lagi", async () => {
    server.use(http.get(path("listCensusSurveys"), () => HttpResponse.json({ type: "about:blank", title: "x", status: 500, code: "x" }, { status: 500 })));
    await openAs("manager", "/dasbor/sensus");
    expect(await screen.findByText("Riwayat sensus belum bisa diambil. Coba lagi sebentar.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Coba lagi" })).toBeInTheDocument();
  });
});
