/**
 * W04: Peringatan list (L-A1) and detail (L-A2) on phone and desktop, rendered as the real
 * app against MSW serving the contract examples (OverviewDemo, AlertDetailCatchYellow).
 */
import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { http, HttpResponse } from "msw/http";
import { describe, expect, it, vi } from "vitest";
import type { Overview, Schemas } from "@/lib/api/client";
import type { Role } from "@/lib/nav";
import { setStage } from "@/lib/stage";
import { contract, mockSession, toMswPath } from "@/mocks/handlers";
import { server } from "@/mocks/node";
import { location } from "@/test/navigation-mock";
import { renderApp } from "@/test/render-app";
import { setViewport } from "@/test/viewport";

vi.mock("next/navigation", async () => (await import("@/test/navigation-mock")).navigationMock);

type AlertSummary = Schemas["AlertSummary"];
type AlertDetail = Schemas["AlertDetail"];

const demo = contract.examples.OverviewDemo as Overview;
const detail = contract.examples.AlertDetailCatchYellow as AlertDetail;
const COOP = demo.cooperative.id;
const OVERVIEW = toMswPath(contract.operations.find((o) => o.operationId === "getOverview")!.path);
const LIST = toMswPath(contract.operations.find((o) => o.operationId === "listAlerts")!.path);
const LIST_PATH = `/api/v1/cooperatives/${COOP}/alerts`;
const CATCH = "a0000000-0000-4000-8000-000000000001";
const RED = "a0000000-0000-4000-8000-000000000002";
const PEAT = "a0000000-0000-4000-8000-000000000003";
const MESSAGE_TEXT = detail.notifications[0].rendered_text;

async function openAs(role: Role, url: string) {
  mockSession.set(role);
  renderApp(url);
  await screen.findByTestId("app-header");
}

/** Requests by "METHOD /path" (and full URLs) while `fn` runs. */
async function recordRequests(fn: (log: { key: string; url: URL; request: Request }[]) => Promise<void>) {
  const log: { key: string; url: URL; request: Request }[] = [];
  const on = ({ request }: { request: Request }) => {
    const url = new URL(request.url);
    log.push({ key: `${request.method} ${url.pathname}`, url, request: request.clone() });
  };
  server.events.on("request:start", on);
  try {
    await fn(log);
  } finally {
    server.events.removeListener("request:start", on);
  }
}
const count = (log: { key: string }[], key: string) => log.filter((l) => l.key === key).length;

const rows = () => screen.getAllByTestId("alert-row");
const hasSim = (el: HTMLElement) => within(el).queryByText(/^simulasi$/i) !== null;

/** An info notice made from a contract summary, for list ordering only (test data). */
const notice: AlertSummary = {
  ...(contract.examples.AlertSummaryCatchYellow as AlertSummary),
  id: "a0000000-0000-4000-8000-0000000000f2",
  type: "high_risk_period",
  level: "info",
  title: "Blok B3 masuk masa rawan kumbang (bulan ke-14 setelah tumbang)",
  block_code: "B3",
  opened_at: "2026-12-16T02:30:00Z",
  involves_simulated: false,
};

describe("Daftar peringatan HP 360 (L-A1)", () => {
  it("Terbuka: the 3 open alerts of OverviewDemo, Merah → Kuning, with status line and SIMULASI", async () => {
    setViewport(360);
    await recordRequests(async (log) => {
      await openAs("manager", "/dasbor/peringatan");
      expect(await screen.findByRole("heading", { level: 1, name: "Peringatan" })).toBeInTheDocument();
      await waitFor(() => expect(rows()).toHaveLength(3));
      const listCall = log.find((l) => l.key === `GET ${LIST_PATH}`)!;
      expect(listCall.url.searchParams.getAll("status")).toEqual(["open", "acknowledged"]);
    });
    expect(rows().map((r) => r.dataset.level)).toEqual(["red", "yellow", "yellow"]);
    expect(rows().map((r) => r.getAttribute("href"))).toEqual([RED, PEAT, CATCH].map((id) => `/dasbor/peringatan/${id}`));
    expect(rows()[0]).toHaveTextContent("MerahBanyak pokok terserangKendalikan kumbang di blok B3");
    expect(rows()[2]).toHaveTextContent("Kumbang banyak tertangkapCek pucuk tanaman dekat S1");
    expect(within(rows()[2]).getByTestId("alert-row-status")).toHaveTextContent("TerbukaDipicu 1×Dibuka 09.12");
    expect(rows().map(hasSim)).toEqual([false, false, true]);
    expect(screen.queryByTestId("notices")).toBeNull();
  });

  it("Selesai: the resolved fixture alert (status=resolved), dated because it is not today", async () => {
    setViewport(360);
    await openAs("manager", "/dasbor/peringatan");
    await waitFor(() => expect(rows()).toHaveLength(3));
    await recordRequests(async (log) => {
      fireEvent.click(screen.getByRole("tab", { name: "Selesai" }));
      await waitFor(() => expect(location.search).toBe("?tab=selesai"));
      await waitFor(() => expect(rows()).toHaveLength(1));
      expect(log.find((l) => l.key === `GET ${LIST_PATH}`)!.url.searchParams.getAll("status")).toEqual(["resolved"]);
    });
    expect(screen.getByRole("tab", { name: "Selesai" })).toHaveAttribute("aria-selected", "true");
    expect(rows()[0]).toHaveTextContent("Kumbang banyak tertangkap");
    expect(within(rows()[0]).getByTestId("alert-row-status")).toHaveTextContent("SelesaiDipicu 1×Dibuka 9 Des 2026 09.00");
    expect(hasSim(rows()[0])).toBe(true);
  });

  it("Selesai empty: neutral sentence", async () => {
    server.use(http.get(LIST, () => HttpResponse.json({ items: [], next_before: null })));
    setViewport(360);
    await openAs("manager", "/dasbor/peringatan?tab=selesai");
    expect(await screen.findByText("Belum ada peringatan yang selesai.")).toBeInTheDocument();
  });

  it("info notices sit under 'Pemberitahuan', below Merah and Kuning, in neutral style", async () => {
    server.use(
      http.get(LIST, () => HttpResponse.json({ items: [notice, ...contract.alertLists.open], next_before: null })),
    );
    setViewport(360);
    await openAs("manager", "/dasbor/peringatan");
    await waitFor(() => expect(rows()).toHaveLength(4));
    expect(rows().map((r) => r.dataset.level)).toEqual(["red", "yellow", "yellow", "info"]);
    const notices = screen.getByTestId("notices");
    expect(within(notices).getByRole("heading", { name: "Pemberitahuan" })).toBeInTheDocument();
    expect(within(notices).getAllByTestId("alert-row")).toHaveLength(1);
    expect(notices.querySelector("[class*='alert-yellow'], [class*='alert-red']")).toBeNull();
  });

  it("level filter: labelled segments, the API is asked for that level", async () => {
    setViewport(360);
    await openAs("manager", "/dasbor/peringatan");
    await waitFor(() => expect(rows()).toHaveLength(3));
    const filter = screen.getByRole("radiogroup", { name: "Saring tingkat" });
    expect(within(filter).getAllByRole("radio").map((b) => b.textContent)).toEqual(["Semua", "Merah", "Kuning", "Pemberitahuan"]);
    await recordRequests(async (log) => {
      fireEvent.click(within(filter).getByRole("radio", { name: "Kuning" }));
      await waitFor(() => expect(rows()).toHaveLength(2));
      expect(log.find((l) => l.key === `GET ${LIST_PATH}`)!.url.searchParams.getAll("level")).toEqual(["yellow"]);
    });
    expect(rows().map((r) => r.dataset.level)).toEqual(["yellow", "yellow"]);
    expect(location.search).toBe("?tingkat=kuning");
  });

  it("next page: 'Muat lebih banyak' sends before=next_before and appends the rows", async () => {
    const [red, peat, catchAlert] = contract.alertLists.open;
    server.use(
      http.get(LIST, ({ request }) => {
        const before = new URL(request.url).searchParams.get("before");
        return HttpResponse.json(
          before === catchAlert.opened_at
            ? { items: [], next_before: null }
            : before
              ? { items: [catchAlert], next_before: null }
              : { items: [peat, red], next_before: red.opened_at },
        );
      }),
    );
    setViewport(360);
    await openAs("manager", "/dasbor/peringatan");
    await waitFor(() => expect(rows()).toHaveLength(2));
    await recordRequests(async (log) => {
      fireEvent.click(screen.getByRole("button", { name: "Muat lebih banyak" }));
      await waitFor(() => expect(rows()).toHaveLength(3));
      expect(log.find((l) => l.key === `GET ${LIST_PATH}`)!.url.searchParams.get("before")).toBe(red.opened_at);
    });
    expect(rows().map((r) => r.dataset.level)).toEqual(["red", "yellow", "yellow"]);
    expect(screen.queryByRole("button", { name: "Muat lebih banyak" })).toBeNull();
  });
});

describe("Rincian peringatan HP 360 (L-A2)", () => {
  it("AlertDetailCatchYellow: todo, 10,3 / batas 10, folds with 10,25, S1–S4, full message, no actions", async () => {
    setViewport(360);
    await openAs("manager", `/dasbor/peringatan/${CATCH}`);
    const view = await screen.findByTestId("alert-detail");
    expect(screen.getByRole("link", { name: "Kembali ke Peringatan" })).toHaveAttribute("href", "/dasbor/peringatan");
    expect(within(view).getByRole("heading", { level: 1 })).toHaveTextContent("Kumbang banyak tertangkap");
    expect(hasSim(view.querySelector("header")!)).toBe(true);
    expect(screen.getByTestId("alert-meta")).toHaveTextContent("Dibuka Rabu, 16 Des 2026, 09.12 WIB · Terbuka · dipicu 1 kali");
    expect(screen.getByTestId("alert-todo")).toHaveTextContent("Cek pucuk tanaman di dekat S1, blok B3, minggu ini. Lalu catat hasilnya.");
    expect(screen.getByTestId("alert-metric")).toHaveTextContent(/^10,3$/);
    expect(screen.getByTestId("alert-why")).toHaveTextContent("batas 10");
    expect(screen.getByTestId("alert-why")).toHaveTextContent("Rata-rata 4 perangkap minggu ini. Paling banyak di S1: 13 ekor.");

    // phone: folds are <details>, closed until tapped
    for (const id of ["fold-traps", "fold-compare", "fold-messages", "fold-actions"]) {
      expect(screen.getByTestId(id).tagName).toBe("DETAILS");
      expect(screen.getByTestId(id)).not.toHaveAttribute("open");
    }
    expect(screen.getByTestId("alert-compare")).toHaveTextContent("Saat dibuat 10,3 · terakhir 10,3 · angka asli sistem 10,25");
    expect(screen.getByTestId("alert-compare")).toHaveTextContent("Dipicu 1 kali");
    expect(screen.getByTestId("trap-S1")).toHaveTextContent("S1 · B313 ekordi atas batasfisik");
    expect(hasSim(screen.getByTestId("trap-S1"))).toBe(false);
    for (const [code, n] of [["S2", 9], ["S3", 10], ["S4", 9]] as const) {
      expect(screen.getByTestId(`trap-${code}`)).toHaveTextContent(`${n} ekor`);
      expect(hasSim(screen.getByTestId(`trap-${code}`))).toBe(true);
    }
    const messages = screen.getByTestId("fold-messages");
    expect(messages).toHaveTextContent(MESSAGE_TEXT);
    expect(messages).toHaveTextContent("pratinjau, tidak lewat WhatsApp");
    expect(messages).toHaveTextContent("Ke Pengurus Contoh (Pengurus)");
    expect(screen.getByTestId("fold-actions")).toHaveTextContent("Belum ada tindakan yang dicatat.");
    expect(screen.getByTestId("close-note")).toHaveTextContent("Menutup peringatan tersedia di versi berikutnya.");
    expect(screen.queryByRole("button", { name: /tutup/i })).toBeNull();
  });

  it("Merah sensus (AlertDetailCensusRed): 6,0 pokok terserang per ha, batas 5, no simulasi label (K48)", async () => {
    setViewport(360);
    await openAs("manager", `/dasbor/peringatan/${RED}`);
    const view = await screen.findByTestId("alert-detail");
    expect(view.dataset.level).toBe("red");
    expect(within(view).getByTestId("alert-metric")).toHaveTextContent("6,0");
    const why = within(view).getByTestId("alert-why");
    expect(why).toHaveTextContent("6,0 pokok terserang per ha");
    expect(why).toHaveTextContent("batas 5");
    expect(hasSim(view)).toBe(false);
    expect(within(view).queryByTestId("trap-table")).toBeNull();
    expect(screen.queryByText("Rincian peringatan ini belum tersedia.")).toBeNull();
  });

  it("Kuning gambut (AlertDetailPeatYellow): 37 cm di bawah permukaan, batas 40, readings 36 and 37 (K48)", async () => {
    setViewport(360);
    await openAs("manager", `/dasbor/peringatan/${PEAT}`);
    const view = await screen.findByTestId("alert-detail");
    expect(view.dataset.level).toBe("yellow");
    expect(within(view).getByTestId("alert-metric")).toHaveTextContent("37");
    const why = within(view).getByTestId("alert-why");
    expect(why).toHaveTextContent("37 cm di bawah permukaan");
    expect(why).toHaveTextContent("batas 40");
    const readings = within(view).getByTestId("peat-readings");
    expect(readings).toHaveTextContent("36 cm");
    expect(readings).toHaveTextContent("37 cm");
    expect(hasSim(view)).toBe(false);
  });

  it("an alert without a detail (404) → neutral sentence", async () => {
    setViewport(360);
    await openAs("manager", "/dasbor/peringatan/a0000000-0000-4000-8000-0000000000ff");
    expect(await screen.findByText("Rincian peringatan ini belum tersedia.")).toBeInTheDocument();
    expect(document.querySelector("[class*='alert-yellow'], [class*='alert-red']")).toBeNull();
  });

  it("field officer: no message part or text (K46), told who closes and what to do", async () => {
    setViewport(360);
    await openAs("field_officer", `/dasbor/peringatan/${CATCH}`);
    await screen.findByTestId("alert-detail");
    expect(screen.queryByTestId("fold-messages")).toBeNull();
    expect(screen.queryByText("Pesan yang dikirim")).toBeNull();
    expect(document.body.textContent).not.toContain(MESSAGE_TEXT.slice(0, 40));
    expect(screen.getByTestId("close-note")).toHaveTextContent("Pengurus yang menutup peringatan ini.Laporkan hasil cek ke pengurus.");
    expect(screen.getByTestId("fold-traps")).toBeInTheDocument();
  });

  it("field officer list is the same list", async () => {
    setViewport(360);
    await openAs("field_officer", "/dasbor/peringatan");
    await waitFor(() => expect(rows()).toHaveLength(3));
    expect(rows().map((r) => r.dataset.level)).toEqual(["red", "yellow", "yellow"]);
  });
});

describe("Desktop 1280 (D06 layar 2)", () => {
  it("list + detail at once; without a choice the first alert (Merah) is open; a row opens its detail", async () => {
    setViewport(1280);
    await openAs("manager", "/dasbor/peringatan");
    await waitFor(() => expect(rows()).toHaveLength(3));
    expect(screen.getByTestId("alerts-list-column")).toBeInTheDocument();
    const panel = screen.getByTestId("alert-panel");
    expect(rows()[0]).toHaveAttribute("data-selected", "true");
    expect(rows()[0].dataset.level).toBe("red");
    // the selection line is primary, never a status colour
    expect(rows()[0].className).toMatch(/\bborder-primary\b/);
    expect(rows()[0].className).not.toMatch(/alert-(red|yellow)/);
    // Merah opens first, with its detail (AlertDetailCensusRed, K48)
    const red = await within(panel).findByTestId("alert-detail");
    expect(red.dataset.level).toBe("red");
    expect(within(red).getByTestId("alert-why")).toHaveTextContent("6,0 pokok terserang per ha");
    expect(within(red).getByTestId("alert-why")).toHaveTextContent("batas 5");
    expect(within(panel).queryByText("Rincian peringatan ini belum tersedia.")).toBeNull();

    // next/link does not go through the navigation mock: follow the row's href
    act(() => location.go(rows()[2].getAttribute("href")!));
    await waitFor(() => expect(location.pathname).toBe(`/dasbor/peringatan/${CATCH}`));
    const view = await within(screen.getByTestId("alert-panel")).findByTestId("alert-detail");
    expect(rows()).toHaveLength(3);
    expect(rows()[2]).toHaveAttribute("data-selected", "true");
    expect(rows()[0]).not.toHaveAttribute("data-selected");
    expect(within(view).getByTestId("alert-meta")).toHaveTextContent("Dibuka Rabu, 16 Des 2026, 09.12 WIB · Terbuka · dipicu 1 kali");
    expect(within(view).getByTestId("alert-metric")).toHaveTextContent("10,3");
    // all folds open: plain sections, not <details>
    for (const id of ["fold-traps", "fold-compare", "fold-messages", "fold-actions"]) {
      expect(within(view).getByTestId(id).tagName).toBe("SECTION");
    }
    expect(within(view).getByTestId("fold-messages")).toHaveTextContent(MESSAGE_TEXT);
    expect(screen.getByTestId("alert-panel").className).toMatch(/overflow-y-auto/);
  });

  it("yellow/red only on alert level badges (list + detail)", async () => {
    setViewport(1280);
    await openAs("manager", `/dasbor/peringatan/${CATCH}`);
    await screen.findByTestId("alert-detail");
    await waitFor(() => expect(rows()).toHaveLength(3));
    const coloured = [...document.querySelectorAll<HTMLElement>("[class*='alert-yellow'], [class*='alert-red']")];
    expect(coloured.length).toBe(4); // 3 rows + the detail badge
    for (const el of coloured) {
      expect(el.tagName).toBe("SPAN");
      expect(el.dataset.level === "red" || el.dataset.level === "yellow").toBe(true);
    }
  });

  it("Mode panggung: no text under 18 px on this screen (scale tokens only)", async () => {
    setViewport(1366);
    setStage(true);
    await openAs("manager", `/dasbor/peringatan/${CATCH}`);
    await screen.findByTestId("alert-detail");
    const sizeClass = /^(?:[a-z-]+:)*text-((?:stage-)?(?:display|metric|metric-sm|message-lg|title|title-mobile|heading|alert-title|body-lg|body|label|badge)|xs|sm|base|lg|[2-9]?xl|\[[^\]]+\])$/;
    const found = new Set<string>();
    for (const el of document.body.querySelectorAll<HTMLElement>("*")) for (const c of el.classList) {
      const m = sizeClass.exec(c);
      if (m) found.add(m[1]);
    }
    const bad = [...found].filter((s) => /^(xs|sm|base|lg|[2-9]?xl)$/.test(s) || (/^\[/.test(s) && !(parseFloat(s.slice(1)) >= 18)));
    expect(bad).toEqual([]);
    const css = readFileSync(resolve(import.meta.dirname, "globals.css"), "utf8");
    const stageBlock = /\[data-stage\]\s*\{([^}]*)\}/.exec(css)![1];
    for (const s of found) {
      if (s.startsWith("stage-")) continue;
      expect(new RegExp(`--text-${s}:\\s*var\\(--text-stage-`).test(stageBlock), `--text-${s} has no stage mapping`).toBe(true);
    }
  });
});

describe("reload on overview change, no new polling (K34, K43)", () => {
  it("list and detail load once, and reload when this alert changes in the polled overview", async () => {
    setViewport(1280);
    const alertKey = `GET ${LIST_PATH}/${CATCH}`;
    const listKey = `GET ${LIST_PATH}`;
    const overviewKey = `GET /api/v1/cooperatives/${COOP}/overview`;
    await recordRequests(async (log) => {
      await openAs("manager", `/dasbor/peringatan/${CATCH}`);
      await screen.findByTestId("alert-detail");
      // a few polls with nothing changed: list and detail stay at one request each
      await waitFor(() => expect(count(log, overviewKey)).toBeGreaterThanOrEqual(2), { timeout: 5000 });
      expect(count(log, alertKey)).toBe(1);
      expect(count(log, listKey)).toBe(1);
      const repeated = [...new Set(log.map((l) => l.key))].filter((k) => k !== overviewKey && count(log, k) > 1);
      expect(repeated).toEqual([]);

      // the catch alert is triggered again → next poll changes last_triggered_at
      const changed: Overview = {
        ...demo,
        open_alerts: {
          ...demo.open_alerts,
          items: demo.open_alerts.items.map((a) =>
            a.id === CATCH ? { ...a, last_triggered_at: "2026-12-16T02:25:00Z", trigger_count: 2 } : a,
          ),
        },
      };
      server.use(http.get(OVERVIEW, () => HttpResponse.json(changed)));
      await waitFor(() => expect(count(log, alertKey)).toBe(2), { timeout: 5000 });
      await waitFor(() => expect(count(log, listKey)).toBe(2));
    });
  }, 15000);
});

describe("Keluar (langkah 0, K47)", () => {
  it("sends Content-Type: application/json and the mock session is gone", async () => {
    setViewport(1280);
    await recordRequests(async (log) => {
      await openAs("manager", "/dasbor/peringatan");
      fireEvent.click(within(screen.getByTestId("side-nav")).getByRole("button", { name: "Keluar" }));
      await waitFor(() => expect(location.pathname).toBe("/masuk"));
      const logout = log.find((l) => l.key === "POST /api/v1/auth/logout")!;
      expect(logout.request.headers.get("Content-Type")).toBe("application/json");
    });
    expect(mockSession.get()).toBeNull();
  });
});
