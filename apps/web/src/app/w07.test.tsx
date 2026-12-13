/**
 * W07: Grafik (L-G1), Pesan (L-N1), Pengaturan baca (L-S1), Blok & titik baca (L-D3),
 * rendered as the real app against MSW serving the contract examples.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { http, HttpResponse } from "msw/http";
import { describe, expect, it, vi } from "vitest";
import type { Overview, Schemas } from "@/lib/api/client";
import type { Role } from "@/lib/nav";
import { setStage } from "@/lib/stage";
import { contract, mockSession, toMswPath } from "@/mocks/handlers";
import { server } from "@/mocks/node";
import { renderApp } from "@/test/render-app";
import { setViewport } from "@/test/viewport";
import { limitSentences, otherRows } from "@/components/settings/settings-screen";

vi.mock("next/navigation", async () => (await import("@/test/navigation-mock")).navigationMock);

type Notification = Schemas["Notification"];
const demo = contract.examples.OverviewDemo as Overview;
const COOP = demo.cooperative.id;
const settings = contract.examples.SettingsDemo as Schemas["Settings"];
const path = (operationId: string) => toMswPath(contract.operations.find((o) => o.operationId === operationId)!.path);
const SERIES_KEY = `GET /api/v1/cooperatives/${COOP}/series/catch-weekly`;
const NOTIF_KEY = `GET /api/v1/cooperatives/${COOP}/notifications`;

async function openAs(role: Role, url: string) {
  mockSession.set(role);
  renderApp(url);
  await screen.findByTestId("app-header");
}

function serveOverview(body: Overview) {
  server.use(http.get(path("getOverview"), () => HttpResponse.json(body)));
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

/** Colour classes of alert levels must never appear on these screens (principle 3 and 6). */
function expectNoAlertColours(root: HTMLElement) {
  expect(root.innerHTML).not.toMatch(/alert-(yellow|red)/);
}

describe("Grafik (L-G1)", () => {
  it("HP 360: 10,3 against limit 10, SIMULASI, S1 13 above the limit, S2–S4 simulasi, neutral colours", async () => {
    setViewport(360);
    await openAs("manager", "/dasbor/grafik");
    expect(await screen.findByTestId("chart-avg")).toHaveTextContent("10,3");
    const card = screen.getByTestId("catch-card");
    expect(card).toHaveTextContent("Batas 10");
    expect(within(card).getAllByText(/^simulasi$/i).length).toBeGreaterThan(0);
    // direct labels on the peak (12,5) and this week (10,3)
    expect(within(card).getByText("12,5")).toBeInTheDocument();
    const s1 = screen.getByTestId("per-trap-S1");
    expect(s1).toHaveTextContent("13");
    expect(s1).toHaveTextContent(/di atas batas/i);
    expect(s1).toHaveTextContent("blok B3");
    expect(within(s1).queryByText(/^simulasi$/i)).toBeNull();
    for (const [code, n] of [["S2", "9"], ["S3", "10"], ["S4", "9"]]) {
      const row = screen.getByTestId(`per-trap-${code}`);
      expect(row).toHaveTextContent(n);
      expect(within(row).getByText(/^simulasi$/i)).toBeInTheDocument();
      expect(row).not.toHaveTextContent(/di atas batas/i);
    }
    expectNoAlertColours(screen.getByRole("main"));
  });

  it("tap a bar reads that week; 'Lihat sebagai tabel' shows week × sentinel", async () => {
    setViewport(360);
    await openAs("manager", "/dasbor/grafik");
    await screen.findByTestId("chart-avg");
    fireEvent.click(screen.getByRole("button", { name: /minggu 7–13 Des: 12,5/ }));
    expect(screen.getByTestId("week-readout")).toHaveTextContent("Minggu 7–13 Des 2026: 12,5 ekor per perangkap");
    expect(screen.getByTestId("week-readout")).toHaveTextContent("S1: 17");
    expect(screen.queryByTestId("week-table")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Lihat sebagai tabel" }));
    const table = screen.getByTestId("week-table");
    const last = within(table).getByRole("row", { name: /Minggu ini/ });
    expect(last).toHaveTextContent("10,3");
    expect(last).toHaveTextContent("13");
    expect(within(table).getAllByRole("row")).toHaveLength(10);
  });

  it("desktop: wide chart, four small charts on one axis (S1 fisik, S2–S4 simulasi) and the table", async () => {
    setViewport(1280);
    await openAs("tarupala_admin", "/dasbor/grafik");
    await screen.findByTestId("chart-avg");
    const smalls = within(screen.getByTestId("sentinel-charts"));
    expect(smalls.getByTestId("sentinel-chart-S1")).toHaveTextContent("fisik");
    for (const c of ["S2", "S3", "S4"]) expect(within(screen.getByTestId(`sentinel-chart-${c}`)).getByText(/^simulasi$/i)).toBeInTheDocument();
    expect(screen.getByTestId("week-table")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Lihat sebagai tabel" })).toBeNull();
  });

  it("panggung: per-sentinel table with the sum, 'simulasi' label of 18 px with its own class, not text-badge", async () => {
    setViewport(1366);
    setStage(true);
    await openAs("manager", "/dasbor/grafik");
    const stage = await screen.findByTestId("charts-stage");
    expect(within(stage).getByTestId("per-trap-S1")).toHaveTextContent("13");
    expect(screen.getByTestId("stage-average-sum")).toHaveTextContent("(13 + 9 + 10 + 9) ÷ 4 = 10,3");
    const caption = stage.querySelector(".sim-label-stage") as HTMLElement;
    expect(caption).toHaveTextContent("simulasi");
    expect(caption.className).not.toMatch(/text-badge/);
    const css = await import("node:fs").then((fs) => fs.readFileSync("src/app/globals.css", "utf8"));
    expect(css).toMatch(/\.sim-label-stage\s*\{[^}]*font-size:\s*var\(--text-stage-label\)/);
    expect(css).toMatch(/--text-stage-label:\s*18px/);
  });

  it("reloads the series when avg_per_trap changes, and not when the overview changes otherwise", async () => {
    await countRequests(async (counts) => {
      setViewport(360);
      await openAs("manager", "/dasbor/grafik");
      await screen.findByTestId("chart-avg");
      expect(counts.get(SERIES_KEY)).toBe(1);
      // other part of the overview changes: no reload of the series
      serveOverview({ ...demo, server_time: "2026-12-16T02:25:00Z" });
      const overviewKey = `GET /api/v1/cooperatives/${COOP}/overview`;
      const before = counts.get(overviewKey) ?? 0;
      await waitFor(() => expect(counts.get(overviewKey)).toBeGreaterThan(before + 1), { timeout: 8000 });
      expect(counts.get(SERIES_KEY)).toBe(1);
      // avg changes: the series is loaded again, and the bar shows the new number
      serveOverview({ ...demo, catch: { ...demo.catch, avg_per_trap: 11.5 } });
      await waitFor(() => expect(counts.get(SERIES_KEY)).toBe(2), { timeout: 8000 });
      expect(screen.getByTestId("chart-avg")).toHaveTextContent("11,5");
    });
  }, 30000);

  it("field officer may open it (link from Beranda)", async () => {
    setViewport(360);
    await openAs("field_officer", "/dasbor/grafik");
    expect(await screen.findByTestId("chart-avg")).toHaveTextContent("10,3");
  });
});

const NOTIF = (over: Partial<Notification> & { id: string }): Notification => ({
  ...(contract.examples.NotificationCatchYellow as Notification),
  ...over,
});
const five: Notification[] = [
  NOTIF({ id: "90000000-0000-4000-8000-0000000000a1", status: "queued", sent_at: null, status_updated_at: null, created_at: "2026-12-16T02:15:00Z" }),
  NOTIF({ id: "90000000-0000-4000-8000-0000000000a2", status: "sent", created_at: "2026-12-16T02:14:00Z" }),
  NOTIF({ id: "90000000-0000-4000-8000-0000000000a3", status: "delivered", status_updated_at: "2026-12-16T02:14:30Z", created_at: "2026-12-16T02:13:00Z" }),
  NOTIF({ id: "90000000-0000-4000-8000-0000000000a4", status: "read", status_updated_at: "2026-12-16T02:16:00Z", created_at: "2026-12-16T02:12:00Z" }),
  NOTIF({
    id: "90000000-0000-4000-8000-0000000000a5",
    status: "failed",
    channel: "whatsapp",
    attempt_count: 3,
    error: "nomor tidak terdaftar di WhatsApp",
    created_at: "2026-12-16T02:11:00Z",
  }),
];

describe("Pesan (L-N1)", () => {
  it("HP: bubbles with the full text, recipient · role, preview label, link to the alert", async () => {
    setViewport(360);
    await openAs("manager", "/dasbor/pesan");
    const item = await screen.findByTestId("notification");
    const example = contract.examples.NotificationCatchYellow as Notification;
    expect(within(item).getByTestId("notification-text").textContent).toBe(example.rendered_text);
    expect(item).toHaveTextContent("ambang 10"); // text is not rewritten in the web
    expect(item).toHaveTextContent("Pengurus Contoh · Pengurus");
    expect(item).toHaveTextContent("Terkirim 09.12");
    expect(item).toHaveTextContent("pratinjau, tidak lewat WhatsApp");
    expect(within(item).getByRole("link", { name: "Lihat peringatannya" })).toHaveAttribute("href", `/dasbor/peringatan/${example.alert_id}`);
  });

  it("status in words for all five statuses; failed is neutral with reason and attempts", async () => {
    server.use(http.get(path("listNotifications"), () => HttpResponse.json({ items: five, next_before: null })));
    setViewport(360);
    await openAs("ics_officer", "/dasbor/pesan");
    await screen.findAllByTestId("notification");
    const words = screen.getAllByTestId("notification-status").map((e) => e.textContent);
    expect(words).toEqual(["Menunggu dikirim", "Terkirim 09.12", "Sampai 09.14", "Dibaca 09.16", "Gagal dikirim, dicoba 3×"]);
    const failed = screen.getAllByTestId("notification")[4];
    expect(failed).toHaveTextContent("Alasan: nomor tidak terdaftar di WhatsApp");
    expect(failed).toHaveTextContent("Sudah dicoba 3×");
    expect(failed).not.toHaveTextContent("pratinjau"); // channel whatsapp
    expectNoAlertColours(failed);
  });

  it("'Muat lebih banyak' asks for the next page with before=next_before", async () => {
    const urls: URL[] = [];
    server.use(
      http.get(path("listNotifications"), ({ request }) => {
        const url = new URL(request.url);
        urls.push(url);
        return url.searchParams.get("before")
          ? HttpResponse.json({ items: [five[4]], next_before: null })
          : HttpResponse.json({ items: five.slice(0, 4), next_before: five[3].created_at });
      }),
    );
    setViewport(360);
    await openAs("manager", "/dasbor/pesan");
    await screen.findAllByTestId("notification");
    expect(screen.getAllByTestId("notification")).toHaveLength(4);
    fireEvent.click(screen.getByRole("button", { name: "Muat lebih banyak" }));
    await waitFor(() => expect(screen.getAllByTestId("notification")).toHaveLength(5));
    expect(urls.at(-1)!.searchParams.get("before")).toBe(five[3].created_at);
    expect(screen.queryByRole("button", { name: "Muat lebih banyak" })).toBeNull();
  });

  it("desktop: table on the left, full text on the right, status filter sends status", async () => {
    const statuses: (string | null)[] = [];
    server.use(
      http.get(path("listNotifications"), ({ request }) => {
        const s = new URL(request.url).searchParams.getAll("status");
        statuses.push(s[0] ?? null);
        return HttpResponse.json({ items: s.length ? five.filter((n) => s.includes(n.status)) : five, next_before: null });
      }),
    );
    setViewport(1280);
    await openAs("tarupala_admin", "/dasbor/pesan");
    await screen.findAllByTestId("notification-row");
    expect(screen.getAllByTestId("notification-row")).toHaveLength(5);
    expect(screen.getByTestId("notification-detail")).toHaveTextContent(five[0].rendered_text);
    fireEvent.click(screen.getAllByRole("button", { name: /Buka pesan untuk/ })[4]);
    expect(screen.getByTestId("notification-detail")).toHaveTextContent("Alasan: nomor tidak terdaftar");
    fireEvent.click(screen.getByRole("button", { name: "Gagal dikirim" }));
    await waitFor(() => expect(screen.getAllByTestId("notification-row")).toHaveLength(1));
    expect(statuses.at(-1)).toBe("failed");
  });

  it("reloads when overview.latest_notifications changes, with no timer of its own", async () => {
    await countRequests(async (counts) => {
      setViewport(360);
      await openAs("manager", "/dasbor/pesan");
      await screen.findByTestId("notification");
      expect(counts.get(NOTIF_KEY)).toBe(1);
      const n = demo.latest_notifications[0];
      serveOverview({ ...demo, latest_notifications: [{ ...n, status: "failed", attempt_count: 2, status_updated_at: "2026-12-16T02:30:00Z" }] });
      await waitFor(() => expect(counts.get(NOTIF_KEY)).toBe(2), { timeout: 8000 });
    });
  }, 20000);

  it("field officer cannot open it (sent to their home) and the API refuses too (K46)", async () => {
    setViewport(360);
    await openAs("field_officer", "/dasbor/pesan");
    await waitFor(() => expect(screen.queryByTestId("notification")).toBeNull());
    expect(screen.queryByRole("heading", { name: "Pesan" })).toBeNull();
    mockSession.set("field_officer");
    const res = await fetch(`http://localhost/api/v1/cooperatives/${COOP}/notifications`);
    expect(res.status).toBe(403);
  });
});

describe("Pengaturan (L-S1, baca)", () => {
  it("the three limits as plain sentences from SettingsDemo, 'batas' and never 'ambang'", async () => {
    setViewport(360);
    await openAs("manager", "/dasbor/pengaturan");
    expect(await screen.findByTestId("limit-catch")).toHaveTextContent(
      "Kuning bila rata-rata tangkapan lebih dari 10 ekor per perangkap per minggu.",
    );
    expect(screen.getByTestId("limit-census")).toHaveTextContent("pokok terserang 5 per hektare");
    expect(screen.getByTestId("limit-census")).toHaveTextContent("pelepah rusak 5%");
    const peat = screen.getByTestId("limit-peat");
    expect(peat).toHaveTextContent("40 cm");
    expect(peat).toHaveTextContent("margin 5 cm");
    expect(peat).toHaveTextContent("2 bacaan berturut-turut");
    const main = screen.getByRole("main");
    expect(main.textContent).not.toMatch(/ambang/i);
    expect(main).toHaveTextContent("Mengubah batas belum tersedia di versi ini.");
    expect(within(main).queryByRole("button")).toBeNull(); // no "Ubah", no demo_mode switch
    expect(within(main).queryByRole("switch")).toBeNull();
    expectNoAlertColours(main);
  });

  it("other parameters as label–value rows, demo mode as a word, Indonesian numbers", () => {
    const rows = Object.fromEntries(otherRows(settings).map((r) => [r.label, r.value]));
    expect(rows["Tren naik"]).toBe("2 minggu berturut-turut, naik minimal 50%, rata-rata minimal 5 ekor");
    expect(rows["Jeda sensus"]).toBe("30 hari");
    expect(rows["Feromon"]).toBe("ganti tiap 8 minggu (pengingat 7 hari sebelumnya)");
    expect(rows["Perangkat dianggap offline"]).toBe("bila diam lebih dari 2× interval kirim, minimal 30 detik");
    expect(rows["Mode peragaan"]).toBe("Nyala");
    expect(otherRows({ ...settings, demo_mode: false }).find((r) => r.label === "Mode peragaan")!.value).toBe("Mati");
    expect(rows["Interval kirim perangkat"]).toBe("tiap 5 detik");
    expect(limitSentences({ ...settings, peat_warning_margin_cm: 2.5 })[2].text).toContain("37,5 cm (margin 2,5 cm)");
  });

  it("admin opens it; ICS and field officer are sent away", async () => {
    setViewport(1280);
    await openAs("tarupala_admin", "/dasbor/pengaturan");
    expect(await screen.findByTestId("limit-catch")).toBeInTheDocument();
  });

  it.each<Role>(["ics_officer", "field_officer"])("%s cannot open it", async (role) => {
    setViewport(360);
    await openAs(role, "/dasbor/pengaturan");
    await waitFor(() => expect(screen.queryByTestId("limit-catch")).toBeNull());
    expect(screen.queryByRole("heading", { name: "Pengaturan" })).toBeNull();
  });
});

describe("Blok & titik pantau (L-D3, baca)", () => {
  it("HP: cards B3–B6, land type in words, risk window as neutral text, point sources in words", async () => {
    setViewport(360);
    await openAs("tarupala_admin", "/dasbor/blok");
    const b3 = await screen.findByTestId("block-B3");
    expect(b3).toHaveTextContent("25 ha");
    expect(b3).toHaveTextContent("Gambut");
    expect(b3).toHaveTextContent("16 Jan 2026");
    expect(within(b3).getByTestId("risk-text")).toHaveTextContent("Masa rawan bulan ke-15, sampai 15 Apr 2027");
    expect(b3.innerHTML).not.toMatch(/alert-(yellow|red)/);
    for (const code of ["B4", "B5", "B6"]) expect(screen.getByTestId(`block-${code}`)).toBeInTheDocument();
    const s1 = within(b3).getByTestId("block-point-S1");
    expect(s1).toHaveTextContent("Papan TRP-D01");
    expect(within(s1).queryByText(/^simulasi$/i)).toBeNull();
    expect(within(b3).getByTestId("block-point-H1")).toHaveTextContent("Hujan");
    expect(within(b3).getByTestId("block-point-G1")).toHaveTextContent("Gambut");
    const s2 = within(screen.getByTestId("block-B4")).getByTestId("block-point-S2");
    expect(s2).toHaveTextContent("Simulasi TRP-SIM-02");
    expect(within(s2).getByText(/^simulasi$/i)).toBeInTheDocument();
    expect(s2).toHaveTextContent("Kumbang");
  });

  it("a point without an active mapping reads as offline in words", async () => {
    const items = contract.demoMaster.monitoringPoints.map((p) => (p.code === "S3" ? { ...p, source: null } : p));
    server.use(http.get(path("listMonitoringPoints"), () => HttpResponse.json({ items })));
    setViewport(360);
    await openAs("tarupala_admin", "/dasbor/blok");
    expect(await screen.findByTestId("block-point-S3")).toHaveTextContent("Offline: belum ada sensor yang dipetakan");
  });

  it("desktop: table + detail panel; picking B4 shows its point", async () => {
    setViewport(1280);
    await openAs("tarupala_admin", "/dasbor/blok");
    const detail = await screen.findByTestId("block-detail");
    expect(detail).toHaveTextContent("B3");
    expect(within(detail).getByTestId("block-point-S1")).toHaveTextContent("Papan TRP-D01");
    fireEvent.click(within(screen.getByTestId("block-B4")).getByRole("button", { name: "B4" }));
    expect(screen.getByTestId("block-detail")).toHaveTextContent("S2");
    expect(screen.getByTestId("block-detail")).toHaveTextContent("Simulasi TRP-SIM-02");
  });

  it("only admin: manager is sent away", async () => {
    setViewport(360);
    await openAs("manager", "/dasbor/blok");
    await waitFor(() => expect(screen.queryByTestId("block-B3")).toBeNull());
    expect(screen.queryByRole("heading", { name: /Blok & titik pantau/ })).toBeNull();
  });
});
