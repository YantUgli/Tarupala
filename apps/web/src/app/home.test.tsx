/**
 * W03: Beranda (phone, desktop, Mode panggung) and Beranda petugas, rendered as the real app
 * against MSW serving the contract examples (OverviewDemo).
 */
import { act, screen, waitFor, within } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { http, HttpResponse } from "msw/http";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { Overview } from "@/lib/api/client";
import type { Role } from "@/lib/nav";
import { setStage } from "@/lib/stage";
import { NEW_BADGE_MS } from "@/lib/use-new-alerts";
import { contract, mockSession, toMswPath } from "@/mocks/handlers";
import { server } from "@/mocks/node";
import { renderApp } from "@/test/render-app";
import { setViewport } from "@/test/viewport";

vi.mock("next/navigation", async () => (await import("@/test/navigation-mock")).navigationMock);

const demo = contract.examples.OverviewDemo as Overview;
const OVERVIEW = toMswPath(contract.operations.find((o) => o.operationId === "getOverview")!.path);
const SERIES_PATH = `/api/v1/cooperatives/${demo.cooperative.id}/series/catch-weekly`;
const MESSAGE_TEXT = demo.latest_notifications[0].rendered_text;

afterEach(() => vi.useRealTimers());

async function openAs(role: Role, url: string) {
  mockSession.set(role);
  renderApp(url);
  await screen.findByTestId("app-header");
}

/** Serve `body` as the overview from now on (what the next poll returns). */
function serveOverview(body: Overview) {
  server.use(http.get(OVERVIEW, () => HttpResponse.json(body)));
}

/** Count requests by "METHOD /path" while `fn` runs. */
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

const cards = () => screen.getAllByTestId("alert-card");
const hasSim = (el: HTMLElement) => within(el).queryByText(/^simulasi$/i) !== null;

describe("Beranda HP 360 (L-B1)", () => {
  it("OverviewDemo: 4 hal perlu dicek, red → yellow → info (neutral), Keadaan kebun with exact numbers", async () => {
    setViewport(360);
    await openAs("manager", "/dasbor");
    expect(await screen.findByRole("heading", { level: 1, name: "4 hal perlu dicek" })).toBeInTheDocument();

    expect(cards().map((c) => c.dataset.level)).toEqual(["red", "yellow", "yellow", "info"]);
    expect(cards().map((c) => c.getAttribute("href"))).toEqual(
      [
        "a0000000-0000-4000-8000-000000000002",
        "a0000000-0000-4000-8000-000000000003",
        "a0000000-0000-4000-8000-000000000001",
        "a0000000-0000-4000-8000-0000000000f2",
      ].map(
        (id) => `/dasbor/peringatan/${id}`,
      ),
    );
    expect(cards()[0]).toHaveTextContent("MerahBanyak pokok terserangKendalikan kumbang di blok B3");
    expect(cards()[1]).toHaveTextContent("Air gambut turun");
    expect(cards()[2]).toHaveTextContent("Kumbang banyak tertangkapCek pucuk tanaman dekat S1");
    // K49: the info item (masa rawan B3) shows last, in neutral style, without yellow/red
    expect(cards()[3]).toHaveTextContent("PemberitahuanBlok B3 masuk masa rawan kumbang");
    expect(cards()[3].querySelector("[class*='alert-yellow'], [class*='alert-red']")).toBeNull();
    // only the catch alert involves simulated data
    expect(cards().map(hasSim)).toEqual([false, false, true, false]);

    const kumbang = screen.getByTestId("garden-catch");
    expect(within(kumbang).getByTestId("avg-per-trap")).toHaveTextContent("10,3");
    expect(kumbang).toHaveTextContent("batas 10");
    expect(hasSim(kumbang)).toBe(true);
    const hujan = screen.getByTestId("garden-rain");
    expect(hujan).toHaveTextContent("1,0");
    expect(hujan).toHaveTextContent("3,4 mm minggu ini");
    expect(hasSim(hujan)).toBe(false);
    const gambut = screen.getByTestId("garden-peat");
    expect(gambut).toHaveTextContent("37");
    expect(within(gambut).getByTestId("peat-zone")).toHaveTextContent(/mendekati batas/i);
    expect(hasSim(gambut)).toBe(false);

    expect(screen.getByRole("link", { name: /Isi sensus/ })).toHaveAttribute("href", "/sensus/isi");
    // no yellow/red badge in the header, and no message text on the phone Beranda (L-N1)
    expect(screen.getByTestId("app-header").textContent).not.toMatch(/kuning|merah/i);
    expect(screen.getByTestId("app-header").querySelector("[data-level]")).toBeNull();
    expect(document.body.textContent).not.toContain(MESSAGE_TEXT.slice(0, 40));
  });

  it("no open alerts: 'Tidak ada yang perlu dicek', the garden still shows", async () => {
    serveOverview({ ...demo, open_alerts: { count_by_level: { red: 0, yellow: 0, info: 0 }, items: [] } });
    setViewport(360);
    await openAs("manager", "/dasbor");
    expect(await screen.findByRole("heading", { level: 1, name: "Tidak ada yang perlu dicek" })).toBeInTheDocument();
    expect(screen.queryAllByTestId("alert-card")).toEqual([]);
    expect(screen.getByTestId("avg-per-trap")).toHaveTextContent("10,3");
    expect(screen.getByTestId("garden-peat")).toHaveTextContent("37");
  });

  it("yellow/red only on alert level badges", async () => {
    setViewport(360);
    await openAs("manager", "/dasbor");
    await screen.findAllByTestId("alert-card");
    const coloured = [...document.querySelectorAll<HTMLElement>("[class*='alert-yellow'], [class*='alert-red']")];
    expect(coloured.length).toBe(3);
    for (const el of coloured) expect(el.dataset.level === "red" || el.dataset.level === "yellow").toBe(true);
  });
});

describe("Beranda desktop 1280 (D06 layar 1)", () => {
  it("points table, latest message in full, 9-week chart", async () => {
    setViewport(1280);
    await openAs("manager", "/dasbor");
    await screen.findByRole("heading", { level: 1, name: "4 hal perlu dicek" });
    expect(cards().map((c) => c.dataset.level)).toEqual(["red", "yellow", "yellow", "info"]);

    const expected: Record<string, [string, boolean]> = {
      S1: ["13 ekor", false],
      S2: ["9 ekor", true],
      S3: ["10 ekor", true],
      S4: ["9 ekor", true],
      H1: ["1,0 mm", false],
      G1: ["37 cm", false],
    };
    for (const [code, [value, sim]] of Object.entries(expected)) {
      const row = screen.getByTestId(`point-${code}`);
      expect(row).toHaveTextContent(value);
      expect(hasSim(row)).toBe(sim);
    }
    expect(screen.getByTestId("point-S1")).toHaveTextContent(/di atas batas/i);
    expect(screen.getByTestId("point-H1")).toHaveTextContent("hari ini · 3,4 mm minggu ini");
    expect(screen.getByText("Tanpa label SIMULASI: sensor fisik di papan.")).toBeInTheDocument();

    const message = screen.getByTestId("latest-message");
    expect(message).toHaveTextContent(MESSAGE_TEXT);
    expect(message).toHaveTextContent("pratinjau, tidak lewat WhatsApp");
    expect(message).toHaveTextContent("Ke Pengurus Contoh (Pengurus)");
    expect(within(message).getByTestId("message-status")).toHaveTextContent("Terkirim 09.20") // newest of the 5 OverviewDemo messages (K49);

    expect(await screen.findByTestId("weekly-current")).toHaveTextContent("Minggu ini: 10,3 ekor per perangkap");
    const chart = screen.getByTestId("weekly-chart");
    expect(chart).toHaveTextContent("19 Okt");
    expect(within(chart).getAllByRole("listitem")).toHaveLength(9);
    expect(hasSim(screen.getByTestId("garden-catch"))).toBe(true);
    expect(screen.getByTestId("garden-rain")).toHaveTextContent("3,4 mm minggu ini");
    expect(screen.getByTestId("peat-scale")).toHaveTextContent("batas 40");
    expect(screen.getByTestId("app-header").querySelector("[data-level]")).toBeNull();
  });

  it("a failed message is said in words", async () => {
    const n = demo.latest_notifications[0];
    serveOverview({ ...demo, latest_notifications: [{ ...n, status: "failed", error: "nomor tidak terdaftar", status_updated_at: "2026-12-16T02:13:00Z" }] });
    setViewport(1280);
    await openAs("manager", "/dasbor");
    expect(await screen.findByTestId("message-status")).toHaveTextContent("Gagal dikirim 09.13");
    expect(screen.getByTestId("latest-message")).toHaveTextContent("Alasan: nomor tidak terdaftar");
  });

  it("this week's bar follows the overview; the series is loaded once and only getOverview repeats", async () => {
    await countRequests(async (counts) => {
      setViewport(1280);
      await openAs("manager", "/dasbor");
      expect(await screen.findByTestId("weekly-current")).toHaveTextContent("10,3");
      serveOverview({ ...demo, catch: { ...demo.catch, avg_per_trap: 11.5 } });
      await waitFor(() => expect(screen.getByTestId("weekly-current")).toHaveTextContent("11,5"), { timeout: 5000 });
      expect(screen.getByTestId("avg-per-trap")).toHaveTextContent("11,5");
      const overviewKey = `GET /api/v1/cooperatives/${demo.cooperative.id}/overview`;
      expect(counts.get(overviewKey)).toBeGreaterThanOrEqual(2);
      expect(counts.get(`GET ${SERIES_PATH}`)).toBe(1);
      expect([...counts].filter(([k, n]) => k !== overviewKey && n > 1)).toEqual([]);
    });
  });
});

describe("BARU badge (W03 langkah 5)", () => {
  const newAlert: Overview["open_alerts"]["items"][number] = {
    ...demo.open_alerts.items[1],
    id: "a0000000-0000-4000-8000-0000000000ff",
    title: "Muka air G1 41 cm di bawah permukaan, melewati batas 40 cm",
    level: "red",
    opened_at: "2026-12-16T02:21:00Z",
  };

  it.each([360, 1280, 1366])("appears for an alert that arrives through polling and goes after ±10 s (%i px)", async (width) => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    setViewport(width);
    if (width === 1366) setStage(true);
    await openAs("manager", "/dasbor");
    await screen.findAllByTestId("alert-card");
    expect(screen.queryByTestId("new-badge")).toBeNull(); // first load: nothing is new

    serveOverview({
      ...demo,
      open_alerts: { count_by_level: { red: 2, yellow: 2, info: 0 }, items: [newAlert, ...demo.open_alerts.items] },
    });
    await act(() => vi.advanceTimersByTimeAsync(3100)); // next poll
    const badge = await screen.findByTestId("new-badge");
    const card = badge.closest<HTMLElement>("[data-testid=alert-card]")!;
    expect(card.getAttribute("href")).toBe(`/dasbor/peringatan/${newAlert.id}`);
    expect(screen.getAllByTestId("new-badge")).toHaveLength(1);
    expect(badge.className).not.toMatch(/animate|alert-(yellow|red)/);

    await act(() => vi.advanceTimersByTimeAsync(NEW_BADGE_MS - 3000));
    expect(screen.getByTestId("new-badge")).toBeInTheDocument();
    await act(() => vi.advanceTimersByTimeAsync(3100));
    expect(screen.queryByTestId("new-badge")).toBeNull();
  });
});

describe("Mode panggung 1366×768 (D06 layar 3)", () => {
  async function openStage() {
    setViewport(1366);
    setStage(true);
    await openAs("manager", "/dasbor");
    return screen.findByTestId("home-stage");
  }

  it("three zones: alerts, Kumbang minggu ini with S1–S4, latest message; peat + rain band", async () => {
    const stage = await openStage();
    // W02 hides the side navigation with CSS on stage (`stage:hidden`)
    expect(screen.getByTestId("side-nav").className).toContain("stage:hidden");
    expect(within(stage).getByRole("heading", { level: 1 })).toHaveTextContent("4 hal perlu dicek");
    // stage shows the 3 most urgent; the info item is the "dan 1 lainnya" line (K49)
    expect(cards().map((c) => c.dataset.level)).toEqual(["red", "yellow", "yellow"]);
    expect(screen.getByTestId("alerts-more")).toHaveTextContent("dan 1 lainnya");

    const zone = screen.getByTestId("stage-catch");
    expect(within(zone).getByTestId("avg-per-trap")).toHaveTextContent("10,3");
    expect(zone).toHaveTextContent("/ batas 10");
    expect(zone).toHaveTextContent("Paling banyak S1: 13 ekor.");
    expect(within(zone).getAllByText(/^simulasi$/i)).toHaveLength(4); // 1 badge + S2–S4 labels
    expect(screen.getByTestId("stage-bar-S1")).toHaveTextContent("13S1fisik");
    expect(screen.getByTestId("stage-bar-S2")).toHaveTextContent("9S2simulasi");
    expect(screen.getByTestId("stage-bar-S3")).toHaveTextContent("10S3simulasi");
    expect(screen.getByTestId("stage-bar-S4")).toHaveTextContent("9S4simulasi");
    expect(zone).not.toHaveTextContent(/di atas batas/i); // D06 answer 2

    expect(screen.getByTestId("latest-message")).toHaveTextContent(MESSAGE_TEXT);
    expect(screen.getByTestId("stage-peat")).toHaveTextContent(/Air gambut G1\s*37\s*cm\s*mendekati batas/i);
    expect(screen.getByTestId("stage-rain")).toHaveTextContent(/1,0\s*mm hari ini\s*3,4\s*mm minggu ini/);
    expect(screen.getByTestId("app-header").querySelector("[data-level]")).toBeNull();
  });

  it("more than 3 alerts: the 3 most urgent + 'dan N lainnya'", async () => {
    const extra = (i: number, level: "red" | "yellow") => ({ ...demo.open_alerts.items[2], id: `a0000000-0000-4000-8000-00000000010${i}`, level });
    serveOverview({
      ...demo,
      open_alerts: { count_by_level: { red: 2, yellow: 3, info: 1 }, items: [...demo.open_alerts.items, extra(1, "yellow"), extra(2, "red")] },
    });
    await openStage();
    expect(cards().map((c) => c.dataset.level)).toEqual(["red", "red", "yellow"]);
    expect(screen.getByTestId("alerts-more")).toHaveTextContent("dan 3 lainnya");
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("6 hal perlu dicek");
  });

  it("no text below 18 px: only scale tokens that Mode panggung maps to ≥18 px", async () => {
    await openStage();
    // 1) every font-size class on screen is a project token (no Tailwind text-xs/sm/base, no text-[..px] under 18)
    const sizeClass = /^(?:[a-z-]+:)*text-((?:stage-)?(?:display|metric|metric-sm|message-lg|title|title-mobile|heading|alert-title|body-lg|body|label|badge)|xs|sm|base|lg|[2-9]?xl|\[[^\]]+\])$/;
    const found = new Set<string>();
    for (const el of document.body.querySelectorAll<HTMLElement>("*")) {
      for (const c of el.classList) {
        const m = sizeClass.exec(c);
        if (m) found.add(m[1]);
      }
    }
    const bad = [...found].filter((s) => /^(xs|sm|base|lg|[2-9]?xl)$/.test(s) || (/^\[/.test(s) && !(parseFloat(s.slice(1)) >= 18)));
    expect(bad).toEqual([]);
    expect(found.size).toBeGreaterThan(3);

    // 2) globals.css: under [data-stage] every base token becomes a stage-* token, and all are ≥18 px
    const css = readFileSync(resolve(import.meta.dirname, "globals.css"), "utf8");
    const stageBlock = /\[data-stage\]\s*\{([^}]*)\}/.exec(css)![1];
    const px = (name: string) => Number(new RegExp(`--text-${name}:\\s*(\\d+)px`).exec(css)?.[1]);
    for (const s of found) {
      const token = s.replace(/^stage-/, "");
      const target = s.startsWith("stage-") ? s : new RegExp(`--text-${token}:\\s*var\\(--text-(stage-[a-z-]+)\\)`).exec(stageBlock)?.[1];
      expect(target, `--text-${s} has no stage mapping`).toBeTruthy();
      expect(px(target!), `${s} → ${target}`).toBeGreaterThanOrEqual(18);
    }
  });
});

describe("Beranda petugas /sensus (L-B2)", () => {
  it.each([360, 1280])("big 'Isi sensus' card, open alerts, no messages (%i px)", async (width) => {
    setViewport(width);
    await openAs("field_officer", "/sensus");
    expect(await screen.findByRole("heading", { level: 1, name: "4 hal perlu dicek" })).toBeInTheDocument();
    const census = screen.getByTestId("census-card");
    expect(census).toHaveAttribute("href", "/sensus/isi");
    expect(census).toHaveTextContent(/^Isi sensus$/);
    expect(document.body.textContent).not.toMatch(/Terakhir diisi/);
    expect(cards().map((c) => c.dataset.level)).toEqual(["red", "yellow", "yellow", "info"]);
    expect(cards()[2]).toHaveTextContent("Cek pucuk tanaman dekat S1");
    expect(hasSim(cards()[2])).toBe(true);
    expect(screen.queryByText("Pesan terakhir")).toBeNull();
    expect(screen.queryByTestId("latest-message")).toBeNull();
    expect(document.body.textContent).not.toContain(MESSAGE_TEXT.slice(0, 40));
  });
});
