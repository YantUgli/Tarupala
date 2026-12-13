/**
 * W08: the phone queue for census isian (IndexedDB, works on plain HTTP), the auto resend, the
 * Beranda card, and the two W07 curation fixes (Grafik "semua perangkap offline", offline words
 * in Blok & titik). Rendered as the real app against MSW; fake-indexeddb stands in for the phone.
 */
import { QueryClient } from "@tanstack/react-query";
import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { http, HttpResponse } from "msw/http";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { CensusSurveyCreate, Overview, Schemas } from "@/lib/api/client";
import { enqueueSurvey, listQueue, type QueuedSurvey } from "@/lib/census-queue";
import { flushQueue, retryDelay } from "@/lib/census-sync";
import { buildCensusPayload } from "@/lib/census";
import type { Role } from "@/lib/nav";
import { setStage } from "@/lib/stage";
import { contract, mockSession, toMswPath } from "@/mocks/handlers";
import { server } from "@/mocks/node";
import { location } from "@/test/navigation-mock";
import { renderApp } from "@/test/render-app";
import { setViewport } from "@/test/viewport";

vi.mock("next/navigation", async () => (await import("@/test/navigation-mock")).navigationMock);

const demoSurvey = contract.examples.CensusSurveyDemo as Schemas["CensusSurvey"];
const demoOverview = contract.examples.OverviewDemo as Overview;
const COOP = demoOverview.cooperative.id;
const path = (operationId: string) => toMswPath(contract.operations.find((o) => o.operationId === operationId)!.path);
const SUBMIT = path("submitCensusSurvey");
const SUBMIT_PATH = `/api/v1/cooperatives/${COOP}/census-surveys`;
const statusColours = () => document.querySelectorAll("[class*='alert-yellow'], [class*='alert-red']");

const problem = (status: number, code: string, extra: object = {}) =>
  HttpResponse.json(
    { type: "about:blank", title: code, status, code, detail: "x", ...extra },
    { status, headers: { "Content-Type": "application/problem+json" } },
  );

let posts: CensusSurveyCreate[] = [];
let stopRecording = () => {};
function recordPosts() {
  posts = [];
  const on = async ({ request }: { request: Request }) => {
    if (request.method === "POST" && new URL(request.url).pathname === SUBMIT_PATH) {
      posts.push((await request.clone().json()) as CensusSurveyCreate);
    }
  };
  server.events.on("request:start", on);
  stopRecording = () => server.events.removeListener("request:start", on);
}
afterEach(() => stopRecording());

function queued(id: string, over: Partial<QueuedSurvey> = {}): QueuedSurvey {
  const payload = buildCensusPayload(
    {
      block_id: demoSurvey.block_id,
      surveyed_at: demoSurvey.surveyed_at,
      palms_observed: demoSurvey.palms_observed,
      palms_attacked: demoSurvey.palms_attacked,
      area_observed_ha: demoSurvey.area_observed_ha,
      fronds_observed: demoSurvey.fronds_observed,
      fronds_damaged: demoSurvey.fronds_damaged,
      notes: null,
    },
    id,
    new Date("2026-12-12T01:30:00Z"),
  );
  return { id, cooperative_id: COOP, payload, block_code: "B3", saved_at: "2026-12-12T01:41:00Z", ...over };
}
const ID1 = "11111111-1111-4111-8111-111111111111";
const ID2 = "22222222-2222-4222-8222-222222222222";

async function openAs(role: Role, url: string, width = 360) {
  setViewport(width);
  mockSession.set(role);
  recordPosts();
  renderApp(url);
  await screen.findByTestId("app-header");
}

// ── filling the form (same steps as census.test) ────────────────────────────────────────────
const step = () => screen.getByTestId("census-step").textContent;
const next = () => fireEvent.click(screen.getByRole("button", { name: /Lanjut/ }));
const type = (label: RegExp, value: string) => fireEvent.change(screen.getByLabelText(label), { target: { value } });
async function fillDemo() {
  await screen.findByTestId("block-B3");
  fireEvent.click(within(screen.getByTestId("block-B3")).getByRole("radio"));
  type(/Tanggal sensus/, demoSurvey.surveyed_at);
  next();
  await waitFor(() => expect(step()).toBe("2 dari 4"));
  type(/pokok yang diamati/, String(demoSurvey.palms_observed));
  type(/terserang kumbang/, String(demoSurvey.palms_attacked));
  next();
  await waitFor(() => expect(step()).toBe("3 dari 4"));
  type(/hektar yang diamati/, String(demoSurvey.area_observed_ha));
  type(/pelepah yang diamati/, String(demoSurvey.fronds_observed));
  type(/pelepah yang rusak/, String(demoSurvey.fronds_damaged));
  next();
  await waitFor(() => expect(step()).toBe("4 dari 4"));
}
const send = () => fireEvent.click(screen.getByRole("button", { name: "Kirim sensus" }));

describe("Antrean di HP: apa yang masuk antrean", () => {
  it("gagal jaringan → masuk antrean, layar 'Tersimpan di HP, belum terkirim' dengan tiga tombol, tanpa Kuning/Merah", async () => {
    await openAs("field_officer", "/sensus/isi");
    await fillDemo();
    server.use(http.post(SUBMIT, () => HttpResponse.error(), { once: true }));
    send();
    const screenQueued = await screen.findByTestId("census-queued");
    expect(within(screenQueued).getByRole("heading", { level: 1 })).toHaveTextContent("Tersimpan di HP, belum terkirim");
    for (const name of ["Coba kirim sekarang", "Isi blok lain"]) {
      expect(within(screenQueued).getByRole("button", { name })).toBeInTheDocument();
    }
    expect(within(screenQueued).getByRole("link", { name: "Kembali ke beranda" })).toBeInTheDocument();
    expect(statusColours()).toHaveLength(0);
    const items = await listQueue();
    expect(items).toHaveLength(1);
    expect(items[0]).toMatchObject({ id: posts[0].id, cooperative_id: COOP, block_code: "B3" });
    expect(items[0].payload.palms_attacked).toBe(demoSurvey.palms_attacked);
  });

  it("5xx → masuk antrean", async () => {
    await openAs("field_officer", "/sensus/isi");
    await fillDemo();
    server.use(http.post(SUBMIT, () => problem(503, "unavailable"), { once: true }));
    send();
    await screen.findByTestId("census-queued");
    expect(await listQueue()).toHaveLength(1);
  });

  it("422 → tidak diantrekan, kembali ke langkah yang bermasalah", async () => {
    await openAs("field_officer", "/sensus/isi");
    await fillDemo();
    server.use(
      http.post(
        SUBMIT,
        () => problem(422, "validation_error", { errors: [{ field: "palms_attacked", message: "Pokok terserang terlalu banyak." }] }),
        { once: true },
      ),
    );
    send();
    await waitFor(() => expect(step()).toBe("2 dari 4"));
    expect(screen.queryByTestId("census-queued")).toBeNull();
    expect(await listQueue()).toHaveLength(0);
  });

  it("401 → tetap di antrean dan diarahkan ke Masuk; setelah masuk lagi, antrean dikirim dengan id yang sama", async () => {
    await openAs("field_officer", "/sensus/isi");
    await fillDemo();
    act(() => mockSession.set(null));
    send();
    await waitFor(() => expect(location.pathname).toBe("/masuk"));
    await waitFor(async () => expect(await listQueue()).toHaveLength(1));
    const [saved] = await listQueue();

    // sign in again: the app opens and sends the isian by itself
    mockSession.set("field_officer");
    location.go("/sensus");
    await waitFor(async () => expect(await listQueue()).toHaveLength(0));
    expect(posts.at(-1)!.id).toBe(saved.id);
    expect(await screen.findByTestId("queue-sent-notice")).toHaveTextContent(/^Terkirim \d\d\.\d\d$/);
  });

  it("409 → perilaku W05 (bentrok), tidak diantrekan", async () => {
    await openAs("field_officer", "/sensus/isi");
    await fillDemo();
    server.use(http.post(SUBMIT, () => problem(409, "census_id_conflict"), { once: true }));
    send();
    await screen.findByTestId("census-conflict");
    expect(await listQueue()).toHaveLength(0);
  });

  it("tanpa IndexedDB isian tetap di layar (perilaku W05 'Belum terkirim')", async () => {
    const original = globalThis.indexedDB;
    // @ts-expect-error simulate a browser without IndexedDB
    globalThis.indexedDB = undefined;
    try {
      await openAs("field_officer", "/sensus/isi");
      await fillDemo();
      server.use(http.post(SUBMIT, () => HttpResponse.error(), { once: true }));
      send();
      expect(await screen.findByTestId("census-unsent")).toHaveTextContent("Isian masih ada di layar ini.");
    } finally {
      globalThis.indexedDB = original;
    }
  });
});

describe("Antrean di HP: kirim ulang", () => {
  it("memakai id dan isi yang sama; layar tersimpan berubah jadi Terkirim", async () => {
    await openAs("field_officer", "/sensus/isi");
    await fillDemo();
    server.use(http.post(SUBMIT, () => HttpResponse.error(), { once: true }));
    send();
    await screen.findByTestId("census-queued");
    fireEvent.click(screen.getByRole("button", { name: "Coba kirim sekarang" }));
    await screen.findByTestId("census-sent");
    expect(posts.length).toBeGreaterThanOrEqual(2);
    expect(new Set(posts.map((p) => p.id)).size).toBe(1);
    expect(posts[1]).toEqual(posts[0]); // same body, same client_created_at
    expect(await listQueue()).toHaveLength(0);
  });

  it("kartu Beranda petugas: jumlah dan daftar benar, hilang setelah terkirim, lalu 'Terkirim 09.14'", async () => {
    await enqueueSurvey(queued(ID1));
    await enqueueSurvey(queued(ID2, { saved_at: "2026-12-12T02:05:00Z", block_code: "B4" }));
    // the first automatic attempt (app opens) fails; the officer taps the button later
    server.use(http.post(SUBMIT, () => HttpResponse.error(), { once: true }));
    await openAs("field_officer", "/sensus");
    const card = await screen.findByTestId("queue-card");
    expect(within(card).getByRole("heading", { level: 2 })).toHaveTextContent("2 isian belum terkirim");
    const rows = within(card).getByTestId("queue-list").querySelectorAll("li");
    expect(rows[0]).toHaveTextContent("Blok B3");
    expect(rows[0]).toHaveTextContent("disimpan 08.41"); // 01:41 UTC = 08.41 WIB
    expect(rows[1]).toHaveTextContent("Blok B4");
    expect(card.querySelectorAll("[class*='alert-yellow'], [class*='alert-red']")).toHaveLength(0);
    // a queued isian is not a census the server holds: no Merah sensus, no "terkirim" yet
    expect(screen.queryByTestId("queue-sent-notice")).toBeNull();

    fireEvent.click(await within(card).findByRole("button", { name: "Coba kirim sekarang" }));
    await waitFor(() => expect(screen.queryByTestId("queue-card")).toBeNull());
    expect(screen.getByTestId("queue-sent-notice")).toHaveTextContent(/^Terkirim \d\d\.\d\d$/);
    expect(await listQueue()).toHaveLength(0);
    // oldest first, same ids as saved
    expect(posts.filter((p) => p.id === ID1 || p.id === ID2).map((p) => p.id).slice(-2)).toEqual([ID1, ID2]);
  });

  it("sudah dikirim → server membalas 200 untuk id yang sama dan antrean kosong (tidak ada isian kedua)", async () => {
    // the first POST reaches the server but its answer is lost
    await enqueueSurvey(queued(ID1));
    server.use(
      http.post(
        SUBMIT,
        async ({ request }) => {
          await fetch(new Request(request.url, { method: "POST", headers: request.headers, body: await request.text() }));
          return HttpResponse.error();
        },
        { once: true },
      ),
    );
    await openAs("field_officer", "/sensus");
    await screen.findByTestId("queue-card");
    fireEvent.click(await screen.findByRole("button", { name: "Coba kirim sekarang" }));
    await waitFor(() => expect(screen.queryByTestId("queue-card")).toBeNull());
    expect(new Set(posts.map((p) => p.id))).toEqual(new Set([ID1]));
  });

  it("dua pemicu bersamaan (online + tombol) hanya mengirim sekali", async () => {
    await enqueueSurvey(queued(ID1));
    let calls = 0;
    server.use(
      http.post(SUBMIT, async () => {
        calls += 1;
        await new Promise((r) => setTimeout(r, 150));
        return HttpResponse.json({ ...demoSurvey, id: ID1 }, { status: 201 });
      }),
    );
    await openAs("field_officer", "/sensus");
    await screen.findByTestId("queue-card");
    // the automatic attempt at open is already running; add `online` and the button
    act(() => {
      window.dispatchEvent(new Event("online"));
    });
    fireEvent.click(screen.getByRole("button", { name: /Coba kirim sekarang|Mengirim/ }));
    await waitFor(() => expect(screen.queryByTestId("queue-card")).toBeNull());
    expect(calls).toBe(1);
  });

  it("flushQueue langsung: dua panggilan bersamaan berbagi satu proses", async () => {
    await enqueueSurvey(queued(ID1));
    recordPosts();
    const client = new QueryClient();
    const [a, b] = await Promise.all([flushQueue(COOP, client), flushQueue(COOP, client)]);
    expect(a).toBe(b);
    expect(posts).toHaveLength(1);
  });

  it("isian koperasi lain tidak dikirim dan tidak ditampilkan", async () => {
    await enqueueSurvey(queued(ID1, { cooperative_id: "99999999-9999-4999-8999-999999999999" }));
    await openAs("field_officer", "/sensus");
    await screen.findByTestId("census-card");
    await new Promise((r) => setTimeout(r, 100));
    expect(posts).toHaveLength(0);
    expect(screen.queryByTestId("queue-card")).toBeNull();
    expect(await listQueue()).toHaveLength(1);
  });

  it("409 saat kirim ulang → keluar dari antrean, petugas diberi tahu netral", async () => {
    await enqueueSurvey(queued(ID1));
    server.use(http.post(SUBMIT, () => problem(409, "census_id_conflict")));
    await openAs("field_officer", "/sensus");
    const notice = await screen.findByTestId("queue-dropped-notice");
    expect(notice).toHaveTextContent("1 isian tidak dikirim");
    expect(await listQueue()).toHaveLength(0);
    await waitFor(() => expect(screen.queryByTestId("queue-card")).toBeNull());
    expect(notice.querySelectorAll("[class*='alert-yellow'], [class*='alert-red']")).toHaveLength(0);
  });

  it("5xx saat kirim ulang → tetap di antrean, kartu menulis netral", async () => {
    await enqueueSurvey(queued(ID1));
    server.use(http.post(SUBMIT, () => problem(500, "internal")));
    await openAs("field_officer", "/sensus");
    const card = await screen.findByTestId("queue-card");
    await waitFor(() => expect(card).toHaveTextContent("Belum tersambung ke server"));
    expect(await listQueue()).toHaveLength(1);
  });

  it("jeda coba lagi: 15 dtk, lalu berlipat sampai 5 menit", () => {
    expect([0, 1, 2, 3, 4, 5, 9].map(retryDelay)).toEqual([15_000, 30_000, 60_000, 120_000, 240_000, 300_000, 300_000]);
  });
});

describe("Keluar akun dengan antrean", () => {
  it("memperingatkan; bila batal tetap masuk, bila lanjut antrean tetap tersimpan di HP", async () => {
    await enqueueSurvey(queued(ID1));
    await enqueueSurvey(queued(ID2));
    server.use(http.post(SUBMIT, () => HttpResponse.error()));
    await openAs("manager", "/dasbor", 1280);
    await waitFor(async () => expect(await listQueue()).toHaveLength(2));
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(false);
    const signOut = () => fireEvent.click(within(screen.getByTestId("side-nav")).getByRole("button", { name: "Keluar" }));
    signOut();
    expect(confirm).toHaveBeenCalledWith("Ada 2 isian yang belum terkirim. Bila keluar, isian tetap tersimpan di HP ini.");
    expect(location.pathname).toBe("/dasbor");

    confirm.mockReturnValue(true);
    signOut();
    await waitFor(() => expect(location.pathname).toBe("/masuk"));
    expect(await listQueue()).toHaveLength(2);
    confirm.mockRestore();
  });

  it("tanpa antrean keluar langsung, tanpa peringatan", async () => {
    await openAs("manager", "/dasbor", 1280);
    const confirm = vi.spyOn(window, "confirm");
    fireEvent.click(within(screen.getByTestId("side-nav")).getByRole("button", { name: "Keluar" }));
    await waitFor(() => expect(location.pathname).toBe("/masuk"));
    expect(confirm).not.toHaveBeenCalled();
    confirm.mockRestore();
  });
});

describe("HTTP biasa: tanpa service worker", () => {
  it("navigator tanpa serviceWorker: Beranda petugas dan formulir jalan tanpa galat", async () => {
    expect("serviceWorker" in navigator).toBe(false);
    const errors = vi.spyOn(console, "error").mockImplementation(() => {});
    const warns = vi.spyOn(console, "warn").mockImplementation(() => {});
    await openAs("field_officer", "/sensus");
    await screen.findByTestId("census-card");
    location.go("/sensus/isi");
    await screen.findByTestId("census-steps");
    expect(errors).not.toHaveBeenCalled();
    expect(warns).not.toHaveBeenCalled();
    errors.mockRestore();
    warns.mockRestore();
  });
});

// ── W07 curation fixes ──────────────────────────────────────────────────────────────────────

describe("Grafik: semua perangkap offline", () => {
  const allOffline: Overview = {
    ...demoOverview,
    catch: { ...demoOverview.catch, avg_per_trap: null, above_threshold: false, sentinels_counted: 0, offline_points: ["S1", "S2", "S3", "S4"] },
  };

  it("HP: 'Belum ada rata-rata: semua perangkap offline', bukan 'tidak ada data'", async () => {
    server.use(http.get(path("getOverview"), () => HttpResponse.json(allOffline)));
    await openAs("manager", "/dasbor/grafik");
    expect(await screen.findByTestId("all-offline")).toHaveTextContent("Belum ada rata-rata: semua perangkap offline");
    expect(screen.getByTestId("week-readout")).toHaveTextContent("Belum ada rata-rata: semua perangkap offline");
    expect(screen.getByTestId("week-readout")).not.toHaveTextContent("tidak ada data");
  });

  it("panel panggung memakai kalimat yang sama", async () => {
    server.use(http.get(path("getOverview"), () => HttpResponse.json(allOffline)));
    setStage(true);
    await openAs("manager", "/dasbor/grafik", 1280);
    expect(await screen.findByTestId("all-offline")).toHaveTextContent("Belum ada rata-rata: semua perangkap offline");
    setStage(false);
  });

  it("hanya sebagian offline: rata-rata tetap tampil, kalimat itu tidak muncul", async () => {
    const some: Overview = { ...demoOverview, catch: { ...demoOverview.catch, offline_points: ["S4"] } };
    server.use(http.get(path("getOverview"), () => HttpResponse.json(some)));
    await openAs("manager", "/dasbor/grafik");
    await screen.findByTestId("chart-avg");
    expect(screen.queryByTestId("all-offline")).toBeNull();
  });
});

describe("Blok & titik: kata offline dari listDevices", () => {
  const devices = () => contract.demoMaster.devices;

  it("papan offline → '· offline'; belum pernah mengirim → '· belum pernah mengirim'; online tetap polos", async () => {
    const list = devices().map((d) => {
      if (d.device_uid === "TRP-D01") return { ...d, is_offline: true };
      if (d.device_uid === "TRP-SIM-03") return { ...d, last_seen_at: null, is_offline: false };
      return d;
    });
    server.use(http.get(path("listDevices"), () => HttpResponse.json({ items: list })));
    await openAs("tarupala_admin", "/dasbor/blok");
    expect(await screen.findByTestId("block-point-S1")).toBeInTheDocument();
    await waitFor(() => expect(screen.getByTestId("block-point-S1")).toHaveTextContent("Papan TRP-D01 · offline"));
    expect(screen.getByTestId("block-point-S3")).toHaveTextContent("Simulasi TRP-SIM-03 · belum pernah mengirim");
    expect(screen.getByTestId("block-point-S2")).not.toHaveTextContent(/offline|belum pernah/);
    expect(screen.getByRole("main").innerHTML).not.toMatch(/alert-(yellow|red)/);
  });

  it("bila listDevices gagal, sumber tetap tampil tanpa kata tambahan", async () => {
    server.use(http.get(path("listDevices"), () => problem(500, "internal")));
    await openAs("tarupala_admin", "/dasbor/blok");
    expect(await screen.findByTestId("block-point-S1")).toHaveTextContent("Papan TRP-D01");
    expect(screen.getByTestId("block-point-S1")).not.toHaveTextContent("offline");
  });
});
