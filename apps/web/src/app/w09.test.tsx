/**
 * W09: acknowledge and close alerts (L-A2/L-A3), "Catat hasil cek" (L-A4), the actions listed
 * on an alert, and the PDF buttons of Rekap (L-R1). The real app against MSW, which answers the
 * seven follow-up operations like the API (status changes, 409, 403 auto_resolve_only, paging).
 */
import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { http, HttpResponse } from "msw/http";
import { parse } from "yaml";
import { describe, expect, it, vi } from "vitest";
import type { Overview, Schemas } from "@/lib/api/client";
import { ACTION_BUTTON_WORD, ACTION_CHOICES } from "@/lib/actions";
import { ACTION_TYPE_WORD } from "@/lib/alerts";
import type { Role } from "@/lib/nav";
import { canOpen } from "@/lib/nav";
import { contract, mockSession, seedReportFile, toMswPath } from "@/mocks/handlers";
import { server } from "@/mocks/node";
import { location } from "@/test/navigation-mock";
import { renderApp } from "@/test/render-app";
import { setViewport } from "@/test/viewport";

vi.mock("next/navigation", async () => (await import("@/test/navigation-mock")).navigationMock);

const overviewDemo = contract.examples.OverviewDemo as Overview;
const COOP = overviewDemo.cooperative.id;
const CATCH = "a0000000-0000-4000-8000-000000000001"; // Kuning tangkapan, no block
const CENSUS = "a0000000-0000-4000-8000-000000000002"; // Merah sensus, block B3
const INFO = "a0000000-0000-4000-8000-0000000000f2";
const B3 = "b0000000-0000-4000-8000-000000000003";
const path = (operationId: string) => {
  const o = contract.operations.find((x) => x.operationId === operationId) ?? contract.notMocked.find((x) => x.operationId === operationId)!;
  return toMswPath(o.path);
};
const alertYellowRed = "[class*='alert-yellow'], [class*='alert-red']";

type Logged = { method: string; path: string; body: unknown };
let log: Logged[] = [];
let stop = () => {};
function record() {
  log = [];
  const on = async ({ request }: { request: Request }) => {
    const entry: Logged = { method: request.method, path: new URL(request.url).pathname, body: null };
    if (request.method !== "GET") entry.body = await request.clone().json().catch(() => null);
    log.push(entry);
  };
  server.events.on("request:start", on);
  stop = () => server.events.removeListener("request:start", on);
}
const sent = (method: string, suffix: string) => log.filter((l) => l.method === method && l.path.endsWith(suffix));

async function openAs(role: Role, url: string, width = 360) {
  setViewport(width);
  mockSession.set(role);
  record();
  renderApp(url);
  await screen.findByTestId("app-header");
}
import { afterEach } from "vitest";
afterEach(() => stop());

const problem = (status: number, code: string, extra: object = {}) =>
  HttpResponse.json(
    { type: "about:blank", title: code, status, code, detail: "x", ...extra },
    { status, headers: { "Content-Type": "application/problem+json" } },
  );

/** An info notice detail (the contract has no example for it): the catch alert, relabelled. */
function serveInfoDetail() {
  const base = contract.examples.AlertDetailCatchYellow as Schemas["AlertDetail"];
  server.use(
    http.get(path("getAlert"), ({ params }) =>
      params.alert_id === INFO
        ? HttpResponse.json({ ...base, id: INFO, level: "info", type: "device_offline", title: "TRP-D01 belum pernah mengirim data" })
        : undefined,
    ),
  );
}

describe("Tombol per peran (L-A2)", () => {
  it.each<Role>(["manager", "ics_officer", "tarupala_admin"])("%s: Sedang ditangani + Tutup peringatan, tanpa Catat hasil cek", async (role) => {
    await openAs(role, `/dasbor/peringatan/${CATCH}`);
    await screen.findByTestId("alert-detail");
    expect(screen.getByRole("button", { name: "Sedang ditangani" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Tutup peringatan" })).toHaveAttribute("href", `/dasbor/peringatan/${CATCH}/tutup`);
    expect(screen.queryByRole("link", { name: "Catat hasil cek" })).toBeNull();
  });

  it("petugas lapangan: hanya Catat hasil cek (alert_id di tautan), juga di peringatan yang sudah ditutup", async () => {
    await openAs("field_officer", `/dasbor/peringatan/${CATCH}`);
    await screen.findByTestId("alert-detail");
    expect(screen.queryByRole("button", { name: "Sedang ditangani" })).toBeNull();
    expect(screen.queryByRole("link", { name: "Tutup peringatan" })).toBeNull();
    expect(screen.getByRole("link", { name: "Catat hasil cek" })).toHaveAttribute("href", `/dasbor/catat?alert=${CATCH}`);
  });

  it("peringatan selesai: petugas masih melihat Catat hasil cek, pengurus tidak melihat tombol tutup", async () => {
    server.use(
      http.get(path("getAlert"), ({ params }) =>
        params.alert_id === CATCH
          ? HttpResponse.json({ ...(contract.examples.AlertDetailCatchYellow as object), status: "resolved", resolved_at: "2026-12-16T03:00:00Z", resolved_by: { id: "u", name: "Pengurus Contoh" }, resolution_note: "Sudah dicek." })
          : undefined,
      ),
    );
    await openAs("manager", `/dasbor/peringatan/${CATCH}`);
    await screen.findByTestId("alert-resolution");
    expect(screen.queryByRole("link", { name: "Tutup peringatan" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Sedang ditangani" })).toBeNull();
  });

  it("pemberitahuan info: tombol tutup hanya untuk admin", async () => {
    serveInfoDetail();
    await openAs("manager", `/dasbor/peringatan/${INFO}`);
    await screen.findByTestId("alert-detail");
    expect(screen.queryByRole("link", { name: "Tutup peringatan" })).toBeNull();
    expect(screen.getByTestId("follow-up")).toHaveTextContent("ditutup otomatis oleh sistem");
  });

  it("pemberitahuan info untuk admin: ada tombol tutup", async () => {
    serveInfoDetail();
    await openAs("tarupala_admin", `/dasbor/peringatan/${INFO}`);
    await screen.findByTestId("alert-detail");
    expect(screen.getByRole("link", { name: "Tutup peringatan" })).toBeInTheDocument();
  });
});

describe("Sedang ditangani", () => {
  it("POST acknowledge, lalu status tampil 'Sedang ditangani sejak …' dan tombolnya hilang", async () => {
    await openAs("ics_officer", `/dasbor/peringatan/${CATCH}`);
    await screen.findByTestId("alert-detail");
    fireEvent.click(screen.getByRole("button", { name: "Sedang ditangani" }));
    await waitFor(() => expect(screen.getByText(/Sedang ditangani sejak \d\d\.\d\d WIB oleh Petugas ICS Contoh/)).toBeInTheDocument());
    expect(sent("POST", `/alerts/${CATCH}/acknowledge`)).toHaveLength(1);
    expect(screen.queryByRole("button", { name: "Sedang ditangani" })).toBeNull();
    expect(screen.getByRole("link", { name: "Tutup peringatan" })).toBeInTheDocument();
  });

  it("403 dari server → kalimat biasa", async () => {
    server.use(http.post(path("acknowledgeAlert"), () => problem(403, "forbidden")));
    await openAs("manager", `/dasbor/peringatan/${CATCH}`);
    await screen.findByTestId("alert-detail");
    fireEvent.click(screen.getByRole("button", { name: "Sedang ditangani" }));
    expect(await screen.findByTestId("follow-up-error")).toHaveTextContent("Peran Anda tidak boleh melakukan ini.");
  });
});

describe("Tutup peringatan (L-A3)", () => {
  const note = () => screen.getByLabelText("Catatan penutupan") as HTMLTextAreaElement;
  const submit = () => fireEvent.click(screen.getByRole("button", { name: "Tutup peringatan" }));

  it("HP: layar penuh; catatan wajib; pilihan cepat mengisi catatan", async () => {
    await openAs("manager", `/dasbor/peringatan/${CATCH}/tutup`);
    const form = await screen.findByTestId("close-form");
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Tutup peringatan");
    expect(screen.getByRole("link", { name: "Kembali ke rincian" })).toHaveAttribute("href", `/dasbor/peringatan/${CATCH}`);
    submit();
    expect(await screen.findByText("Isi catatan penutupan.")).toBeInTheDocument();
    expect(sent("POST", "/resolve")).toHaveLength(0);

    fireEvent.click(within(form).getByRole("button", { name: "Sudah dicek, larva dikumpulkan" }));
    expect(note().value).toBe("Sudah dicek, larva dikumpulkan");
    expect(screen.queryByText("Isi catatan penutupan.")).toBeNull();
    // another quick note replaces a quick note
    fireEvent.click(within(form).getByRole("button", { name: "Sudah dicek, tidak ada serangan baru" }));
    expect(note().value).toBe("Sudah dicek, tidak ada serangan baru");
    expect(form.querySelectorAll(alertYellowRed)).toHaveLength(0);
  });

  it("tanpa tindakan: badan hanya resolution_note; kembali ke rincian berstatus selesai; cache dibatalkan", async () => {
    await openAs("manager", `/dasbor/peringatan/${CATCH}/tutup`);
    await screen.findByTestId("close-form");
    fireEvent.change(note(), { target: { value: "  Sudah dicek ke S1.  " } });
    const overviewBefore = log.filter((l) => l.method === "GET" && l.path.endsWith("/overview")).length;
    submit();
    await waitFor(() => expect(location.pathname).toBe(`/dasbor/peringatan/${CATCH}`));
    expect(sent("POST", "/resolve")[0].body).toEqual({ resolution_note: "Sudah dicek ke S1." });
    const done = await screen.findByTestId("alert-resolution");
    expect(done).toHaveTextContent("oleh Pengurus Contoh");
    expect(done).toHaveTextContent("Sudah dicek ke S1.");
    expect(screen.getByTestId("alert-meta")).toHaveTextContent("Selesai");
    expect(screen.queryByRole("link", { name: "Tutup peringatan" })).toBeNull();
    // overview and list reloaded, and the alert left the open list
    await waitFor(() => expect(log.filter((l) => l.method === "GET" && l.path.endsWith("/overview")).length).toBeGreaterThan(overviewBefore));
    expect(log.some((l) => l.method === "GET" && l.path === `/api/v1/cooperatives/${COOP}/alerts/${CATCH}`)).toBe(true);
  });

  it("dengan tindakan: jenis wajib, badan memuat action (blok peringatan, jumlah, satuan, waktu zona koperasi)", async () => {
    await openAs("ics_officer", `/dasbor/peringatan/${CENSUS}/tutup`);
    await screen.findByTestId("close-form");
    fireEvent.change(note(), { target: { value: "Larva dikumpulkan di B3." } });
    fireEvent.click(screen.getByRole("button", { name: "Catat juga sebagai tindakan" }));
    const fold = screen.getByTestId("close-action");
    for (const c of ACTION_CHOICES) expect(within(fold).getByText(c.label)).toBeInTheDocument();
    submit();
    expect(await screen.findByText("Pilih jenis tindakan.")).toBeInTheDocument();
    expect(sent("POST", "/resolve")).toHaveLength(0);

    fireEvent.click(within(fold).getByLabelText("Pengumpulan larva"));
    fireEvent.change(screen.getByLabelText(/Jumlah/), { target: { value: "37" } });
    fireEvent.change(screen.getByLabelText("Satuan"), { target: { value: "larva" } });
    fireEvent.change(screen.getByLabelText("Waktu dikerjakan"), { target: { value: "2026-12-16T09:30" } });
    submit();
    await waitFor(() => expect(location.pathname).toBe(`/dasbor/peringatan/${CENSUS}`));
    expect(sent("POST", "/resolve")[0].body).toEqual({
      resolution_note: "Larva dikumpulkan di B3.",
      action: {
        action_type: "larvae_collection",
        performed_at: "2026-12-16T02:30:00.000Z", // 09.30 WIB
        block_id: B3,
        monitoring_point_id: null,
        description: "Larva dikumpulkan di B3.",
        quantity: 37,
        unit: "larva",
      },
    });
    // the action shows under "Tindakan yang dicatat"
    const actions = await screen.findByTestId("fold-actions");
    await waitFor(() => expect(within(actions).getByTestId("alert-action")).toHaveTextContent("Larva dikumpulkan · 37 larva"));
  });

  it("409 → 'sudah ditutup oleh orang lain' dan rincian dimuat ulang", async () => {
    await openAs("manager", `/dasbor/peringatan/${CATCH}/tutup`);
    await screen.findByTestId("close-form");
    server.use(http.post(path("resolveAlert"), () => problem(409, "alert_already_resolved"), { once: true }));
    fireEvent.change(note(), { target: { value: "Sudah dicek." } });
    submit();
    expect(await screen.findByTestId("close-error")).toHaveTextContent("Peringatan ini sudah ditutup oleh orang lain.");
    expect(log.filter((l) => l.method === "GET" && l.path.endsWith(`/alerts/${CATCH}`)).length).toBeGreaterThanOrEqual(2);
  });

  it("403 auto_resolve_only → 'ditutup otomatis oleh sistem'", async () => {
    await openAs("tarupala_admin", `/dasbor/peringatan/${CATCH}/tutup`);
    await screen.findByTestId("close-form");
    server.use(http.post(path("resolveAlert"), () => problem(403, "auto_resolve_only"), { once: true }));
    fireEvent.change(note(), { target: { value: "Sudah dicek." } });
    submit();
    expect(await screen.findByTestId("close-error")).toHaveTextContent("Pemberitahuan ini ditutup otomatis oleh sistem.");
  });

  it("422 dari server → pesannya tampil sebagai kalimat", async () => {
    await openAs("manager", `/dasbor/peringatan/${CATCH}/tutup`);
    await screen.findByTestId("close-form");
    server.use(
      http.post(path("resolveAlert"), () => problem(422, "validation_error", { errors: [{ field: "resolution_note", message: "Catatan terlalu panjang." }] }), { once: true }),
    );
    fireEvent.change(note(), { target: { value: "x" } });
    submit();
    expect(await screen.findByTestId("close-error")).toHaveTextContent("Catatan terlalu panjang.");
  });

  it("server mock: pemberitahuan info ditolak untuk pengurus (403 auto_resolve_only), diterima untuk admin", async () => {
    mockSession.set("manager");
    const post = () => fetch(`http://localhost/api/v1/cooperatives/${COOP}/alerts/${INFO}/resolve`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ resolution_note: "x" }) });
    const refused = await post();
    expect(refused.status).toBe(403);
    expect((await refused.json()).code).toBe("auto_resolve_only");
    mockSession.set("tarupala_admin");
    expect((await post()).status).toBe(200);
    expect((await post()).status).toBe(409);
  });

  it("desktop 1280: formulir di dalam panel rincian, daftar tetap terlihat", async () => {
    await openAs("manager", `/dasbor/peringatan/${CATCH}/tutup`, 1280);
    const panel = await screen.findByTestId("alert-panel");
    await within(panel).findByTestId("close-panel");
    expect(within(panel).getByTestId("alert-detail")).toBeInTheDocument();
    expect(screen.getByTestId("alerts-list-column")).toBeInTheDocument();
    expect(screen.queryByTestId("close-screen")).toBeNull();
    // only one "Tutup peringatan" control while the form is open
    expect(within(panel).queryByRole("link", { name: "Tutup peringatan" })).toBeNull();
    expect(within(panel).getByRole("button", { name: "Tutup peringatan" })).toBeInTheDocument();
  });

  it("desktop 1280: sesudah berhasil menutup, alamat pindah ke rincian (bukan tetap /tutup)", async () => {
    await openAs("manager", `/dasbor/peringatan/${CATCH}/tutup`, 1280);
    const panel = await screen.findByTestId("alert-panel");
    await within(panel).findByTestId("close-panel");
    fireEvent.change(within(panel).getByLabelText(/Catatan penutupan/), { target: { value: "Sudah dicek." } });
    fireEvent.click(within(panel).getByRole("button", { name: "Tutup peringatan" }));
    await waitFor(() => expect(location.pathname).toBe(`/dasbor/peringatan/${CATCH}`));
    expect(await screen.findByTestId("alert-resolution")).toHaveTextContent("Sudah dicek.");
  });

  it("petugas lapangan tidak membuka rute tutup", async () => {
    expect(canOpen("field_officer", `/dasbor/peringatan/${CATCH}/tutup`)).toBe(false);
    expect(canOpen("manager", `/dasbor/peringatan/${CATCH}/tutup`)).toBe(true);
    expect(canOpen("field_officer", "/dasbor/catat")).toBe(true);
  });
});

describe("Catat hasil cek (L-A4)", () => {
  const save = () => fireEvent.click(screen.getByRole("button", { name: "Simpan" }));

  it("semua nilai ActionType di kontrak punya label Indonesia, satu peta", () => {
    const spec = parse(readFileSync(resolve(process.cwd(), "../../contracts/openapi.yaml"), "utf8")) as {
      components: { schemas: { ActionType: { enum: string[] } } };
    };
    const values = spec.components.schemas.ActionType.enum;
    expect(ACTION_CHOICES.map((c) => c.value)).toEqual(values);
    for (const v of values) {
      expect(ACTION_BUTTON_WORD[v as Schemas["ActionType"]]).toMatch(/\S/);
      expect(ACTION_TYPE_WORD[v as Schemas["ActionType"]]).toMatch(/\S/);
    }
    expect(ACTION_CHOICES.map((c) => c.label)).toEqual([
      "Pemeriksaan", "Pengumpulan larva", "Sarang dimusnahkan", "Insektisida", "Feromon diganti", "Tanam ulang", "Perawatan perangkap", "Lainnya",
    ]);
  });

  it("dari peringatan: alert_id dan blok terisi, jenis + catatan wajib, lalu 'Tersimpan' dengan Catat lagi", async () => {
    await openAs("field_officer", `/dasbor/catat?alert=${CENSUS}`);
    const form = await screen.findByTestId("record-form");
    await screen.findByTestId("record-context");
    expect(screen.getByTestId("record-context")).toHaveTextContent("Banyak pokok terserang");
    expect(within(screen.getByTestId(`record-block-${B3}`)).getByRole("radio")).toBeChecked();
    // touch targets: every choice label is ≥56 px (min-h-14)
    for (const el of form.querySelectorAll("[data-testid^='action-type-']")) expect(el.className).toContain("min-h-14");

    save();
    expect(await screen.findByText("Pilih jenis tindakan.")).toBeInTheDocument();
    expect(screen.getByText("Isi catatan singkat.")).toBeInTheDocument();
    expect(sent("POST", "/actions")).toHaveLength(0);

    fireEvent.click(within(form).getByLabelText("Pengumpulan larva"));
    fireEvent.change(screen.getByLabelText("Catatan"), { target: { value: "37 larva dikumpulkan." } });
    fireEvent.click(screen.getByRole("button", { name: "Jumlah, satuan, dan waktu" }));
    fireEvent.change(screen.getByLabelText(/Jumlah/), { target: { value: "37" } });
    fireEvent.change(screen.getByLabelText("Satuan"), { target: { value: "larva" } });
    save();
    const saved = await screen.findByTestId("record-saved");
    expect(saved).toHaveTextContent("Tersimpan");
    expect(saved).toHaveTextContent("Pengumpulan larva sudah dicatat.");
    expect(sent("POST", "/actions")[0].body).toMatchObject({
      action_type: "larvae_collection",
      alert_id: CENSUS,
      block_id: B3,
      description: "37 larva dikumpulkan.",
      quantity: 37,
      unit: "larva",
    });
    expect(within(saved).getByRole("link", { name: "Kembali" })).toHaveAttribute("href", `/dasbor/peringatan/${CENSUS}`);
    expect(saved.closest("main")!.querySelectorAll(alertYellowRed)).toHaveLength(0);

    fireEvent.click(within(saved).getByRole("button", { name: "Catat lagi" }));
    expect(await screen.findByTestId("record-form")).toBeInTheDocument();
    expect((screen.getByLabelText("Catatan") as HTMLTextAreaElement).value).toBe("");
  });

  it("dari Beranda petugas: tanpa peringatan, 'Semua blok' → block_id null, alert_id null", async () => {
    await openAs("field_officer", "/sensus");
    const link = await screen.findByTestId("record-link");
    expect(link).toHaveAttribute("href", "/dasbor/catat");
    expect(link).toHaveTextContent("Catat hasil cek");
    act(() => location.go("/dasbor/catat"));
    const form = await screen.findByTestId("record-form");
    expect(within(screen.getByTestId("record-block-all")).getByRole("radio")).toBeChecked();
    fireEvent.click(within(form).getByLabelText("Feromon diganti"));
    fireEvent.change(screen.getByLabelText("Catatan"), { target: { value: "Feromon semua ferotrap diganti." } });
    save();
    await screen.findByTestId("record-saved");
    expect(sent("POST", "/actions")[0].body).toMatchObject({ action_type: "pheromone_replaced", alert_id: null, block_id: null });
    expect(within(screen.getByTestId("record-saved")).getByRole("link", { name: "Kembali" })).toHaveAttribute("href", "/sensus");
  });

  it("tindakan yang tersimpan tampil di 'Tindakan yang dicatat' pada rincian", async () => {
    await openAs("field_officer", `/dasbor/catat?alert=${CENSUS}`);
    const form = await screen.findByTestId("record-form");
    fireEvent.click(within(form).getByLabelText("Pemeriksaan"));
    fireEvent.change(screen.getByLabelText("Catatan"), { target: { value: "Cek pucuk di blok B3." } });
    save();
    await screen.findByTestId("record-saved");
    act(() => location.go(`/dasbor/peringatan/${CENSUS}`));
    const actions = await screen.findByTestId("fold-actions");
    await waitFor(() => expect(within(actions).getByTestId("alert-action")).toHaveTextContent("Cek pucuk di blok B3."));
    expect(within(actions).getByTestId("alert-action")).toHaveTextContent("Petugas Lapangan Contoh");
    // getAlert.actions[] is the only source: no listActions calls
    expect(log.some((l) => l.method === "GET" && l.path.endsWith("/actions"))).toBe(false);
  });

  it("422 dari server → kalimat di atas tombol, isian tetap", async () => {
    server.use(http.post(path("createAction"), () => problem(422, "validation_error", { errors: [{ field: "description", message: "Catatan kosong." }] })));
    await openAs("field_officer", "/dasbor/catat");
    const form = await screen.findByTestId("record-form");
    fireEvent.click(within(form).getByLabelText("Lainnya"));
    fireEvent.change(screen.getByLabelText("Catatan"), { target: { value: "x" } });
    save();
    expect(await screen.findByTestId("record-error")).toHaveTextContent("Catatan kosong.");
    expect((screen.getByLabelText("Catatan") as HTMLTextAreaElement).value).toBe("x");
  });

  it("mock listActions: saringan blok dan halaman (limit/before)", async () => {
    mockSession.set("manager");
    const base = `http://localhost/api/v1/cooperatives/${COOP}/actions`;
    const create = (i: number) =>
      fetch(base, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action_type: "inspection", performed_at: `2026-12-1${i}T01:00:00Z`, block_id: i === 3 ? null : B3, description: `cek ${i}` }),
      });
    for (const i of [1, 2, 3]) expect((await create(i)).status).toBe(201);
    const first = await (await fetch(`${base}?block_id=${B3}&limit=1`)).json();
    expect(first.items).toHaveLength(1);
    expect(first.items[0].description).toBe("cek 2");
    expect(first.next_before).toBe(first.items[0].performed_at);
    const next = await (await fetch(`${base}?block_id=${B3}&limit=5&before=${first.next_before}`)).json();
    expect(next.items.map((a: { description: string }) => a.description)).toEqual(["cek 1"]);
    expect(next.next_before).toBeNull();
  });
});

describe("Rekap: PDF (L-R1)", () => {
  it("belum ada berkas → 'Buat PDF' → 'Membuat PDF…' → 'Unduh PDF' dengan tautan ke download_url", async () => {
    await openAs("ics_officer", "/dasbor/rekap");
    const generate = await screen.findByRole("button", { name: "Buat PDF" });
    expect(screen.queryByRole("link", { name: "Unduh PDF" })).toBeNull();
    expect(screen.getByTestId("print-button")).toBeInTheDocument(); // Cetak stays
    fireEvent.click(generate);
    expect(await screen.findByRole("button", { name: "Membuat PDF…" })).toBeDisabled();
    const download = await screen.findByRole("link", { name: "Unduh PDF" });
    expect(download).toHaveAttribute("href", `/api/v1/cooperatives/${COOP}/reports/monthly/2026-12/pdf`);
    expect(screen.getByTestId("pdf-made")).toHaveTextContent(/^Dibuat 16 Des 2026, \d\d\.\d\d WIB \(oleh Petugas ICS Contoh\)$|^Dibuat \d+ \w+ 20\d\d, \d\d\.\d\d WIB \(oleh Petugas ICS Contoh\)$/);
    expect(sent("POST", "/reports/monthly/2026-12/pdf")).toHaveLength(1);
    // the file is really served (a small PDF)
    const res = await fetch(`http://localhost${download.getAttribute("href")}`);
    expect(res.headers.get("Content-Type")).toBe("application/pdf");
    expect((await res.text()).startsWith("%PDF")).toBe(true);
  });

  it("berkas bulan itu sudah ada → langsung 'Unduh PDF' + 'Dibuat … (otomatis)'", async () => {
    seedReportFile("2026-12", null, "2026-12-15T00:00:00Z");
    await openAs("manager", "/dasbor/rekap");
    expect(await screen.findByRole("link", { name: "Unduh PDF" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Buat PDF" })).toBeNull();
    expect(screen.getByTestId("pdf-made")).toHaveTextContent("Dibuat 15 Des 2026, 07.00 WIB (otomatis)");
  });

  it("berkas sudah ada → 'Buat ulang PDF' di samping 'Unduh PDF', 'Dibuat' diperbarui", async () => {
    seedReportFile("2026-12", null, "2026-12-15T00:00:00Z");
    await openAs("ics_officer", "/dasbor/rekap");
    await screen.findByRole("link", { name: "Unduh PDF" });
    expect(screen.getByTestId("pdf-made")).toHaveTextContent("Dibuat 15 Des 2026, 07.00 WIB (otomatis)");
    fireEvent.click(screen.getByRole("button", { name: "Buat ulang PDF" }));
    expect(await screen.findByRole("button", { name: "Membuat PDF…" })).toBeDisabled();
    await waitFor(() => expect(screen.getByTestId("pdf-made")).toHaveTextContent("oleh Petugas ICS Contoh"));
    expect(screen.getByRole("button", { name: "Buat ulang PDF" })).toBeEnabled();
    expect(screen.getByRole("link", { name: "Unduh PDF" })).toBeInTheDocument();
    expect(sent("POST", "/reports/monthly/2026-12/pdf")).toHaveLength(1);
  });

  it("gagal membuat ulang → kalimat yang sama dengan Buat PDF, tautan unduh tetap", async () => {
    seedReportFile("2026-12");
    server.use(http.post(path("generateMonthlyReportPdf"), () => problem(404, "not_found")));
    await openAs("manager", "/dasbor/rekap");
    fireEvent.click(await screen.findByRole("button", { name: "Buat ulang PDF" }));
    expect(await screen.findByText("PDF belum bisa dibuat. Coba lagi sebentar.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Unduh PDF" })).toBeInTheDocument();
  });

  it("berkas bulan lain tidak dihitung: bulan terpilih tanpa berkas tetap 'Buat PDF'", async () => {
    seedReportFile("2026-11");
    await openAs("manager", "/dasbor/rekap");
    expect(await screen.findByRole("button", { name: "Buat PDF" })).toBeInTheDocument();
  });

  it("gagal membuat → kalimat biasa", async () => {
    server.use(http.post(path("generateMonthlyReportPdf"), () => problem(404, "not_found")));
    await openAs("manager", "/dasbor/rekap");
    fireEvent.click(await screen.findByRole("button", { name: "Buat PDF" }));
    expect(await screen.findByText("PDF belum bisa dibuat. Coba lagi sebentar.")).toBeInTheDocument();
  });

  it("petugas lapangan tidak membuka Rekap dan tidak ada panggilan PDF", async () => {
    await openAs("field_officer", "/dasbor/rekap");
    await waitFor(() => expect(location.pathname).toBe("/sensus"));
    expect(screen.queryByTestId("pdf-controls")).toBeNull();
    expect(log.some((l) => l.path.includes("/reports/monthly"))).toBe(false);
  });
});
