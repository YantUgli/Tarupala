/**
 * W05: Sensus per langkah (D04 L-C1–L-C5) rendered as the real app against MSW, which answers
 * submitCensusSurvey from the contract example CensusSurveyDemo (B3, 136/6, 1 ha, 0/0).
 */
import { QueryClient } from "@tanstack/react-query";
import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { http, HttpResponse } from "msw/http";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { CensusSurveyCreate, Overview, Schemas } from "@/lib/api/client";
import type { Role } from "@/lib/nav";
import { contract, mockSession, toMswPath } from "@/mocks/handlers";
import { server } from "@/mocks/node";
import { location } from "@/test/navigation-mock";
import { renderApp } from "@/test/render-app";
import { setViewport } from "@/test/viewport";

vi.mock("next/navigation", async () => (await import("@/test/navigation-mock")).navigationMock);

const demo = contract.examples.CensusSurveyDemo as Schemas["CensusSurvey"];
const COOP = (contract.examples.OverviewDemo as Overview).cooperative.id;
const SUBMIT = contract.operations.find((o) => o.operationId === "submitCensusSurvey")!;
const SUBMIT_MSW = toMswPath(SUBMIT.path);
const SUBMIT_PATH = `/api/v1/cooperatives/${COOP}/census-surveys`;
const OVERVIEW_PATH = `/api/v1/cooperatives/${COOP}/overview`;

type Logged = { key: string; body: CensusSurveyCreate | null };

/** Every request while the test runs, with the census bodies parsed. */
function recordRequests() {
  const log: Logged[] = [];
  const on = async ({ request }: { request: Request }) => {
    const url = new URL(request.url);
    const key = `${request.method} ${url.pathname}`;
    const entry: Logged = { key, body: null };
    log.push(entry);
    if (request.method === "POST") entry.body = (await request.clone().json()) as CensusSurveyCreate;
  };
  server.events.on("request:start", on);
  return { log, stop: () => server.events.removeListener("request:start", on) };
}

let recorder: ReturnType<typeof recordRequests>;
afterEach(() => recorder?.stop());

async function openCensus(role: Role, width = 360) {
  setViewport(width);
  mockSession.set(role);
  recorder = recordRequests();
  renderApp("/sensus/isi");
  await screen.findByTestId("census-steps");
  await screen.findByTestId("block-B3");
}

const step = () => screen.getByTestId("census-step").textContent;
const next = () => fireEvent.click(screen.getByRole("button", { name: /Lanjut/ }));
const type = (label: RegExp, value: string) => fireEvent.change(screen.getByLabelText(label), { target: { value } });
const statusColours = () => document.querySelectorAll("[class*='alert-yellow'], [class*='alert-red']");
const submits = () => recorder.log.filter((l) => l.key === `POST ${SUBMIT_PATH}`);

/** Steps 1–3 with the CensusSurveyDemo numbers; ends on step 4 (periksa). */
async function fillDemo() {
  expect(step()).toBe("1 dari 4");
  fireEvent.click(within(screen.getByTestId("block-B3")).getByRole("radio"));
  type(/Tanggal sensus/, demo.surveyed_at);
  next();
  await waitFor(() => expect(step()).toBe("2 dari 4"));
  expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Sensus blok B3");
  type(/pokok yang diamati/, String(demo.palms_observed));
  type(/terserang kumbang/, String(demo.palms_attacked));
  next();
  await waitFor(() => expect(step()).toBe("3 dari 4"));
  type(/hektar yang diamati/, String(demo.area_observed_ha));
  type(/pelepah yang diamati/, String(demo.fronds_observed));
  type(/pelepah yang rusak/, String(demo.fronds_damaged));
  next();
  await waitFor(() => expect(step()).toBe("4 dari 4"));
}

const send = () => fireEvent.click(screen.getByRole("button", { name: "Kirim sensus" }));

describe("Sensus per langkah HP 360 (L-C1–L-C5)", () => {
  it.each<Role>(["field_officer", "tarupala_admin"])("%s: 4 steps with CensusSurveyDemo → Terkirim 09.14, 6,0 pokok terserang per ha", async (role) => {
    await openCensus(role);
    await fillDemo();
    const summary = screen.getByTestId("census-summary");
    expect(summary).toHaveTextContent("Rabu, 16 Des 2026");
    expect(summary).toHaveTextContent("Pokok diamati136");
    expect(summary).toHaveTextContent("Pokok terserang6");
    expect(summary).toHaveTextContent("Luas diamati1 ha");
    expect(summary).toHaveTextContent("Pelepahdilewati");
    expect(screen.getByTestId("census-preview")).toHaveTextContent("6,0 pokok terserang per ha");
    expect(screen.getByTestId("census-preview")).not.toHaveTextContent("pelepah rusak"); // fronds 0/0

    send();
    const sent = await screen.findByTestId("census-sent");
    expect(within(sent).getByRole("heading", { level: 1 })).toHaveTextContent("Terkirim 09.14"); // received_at 02:14:02Z
    expect(within(sent).getByTestId("census-result")).toHaveTextContent("6,0 pokok terserang per ha");
    expect(within(sent).getByRole("button", { name: "Isi blok lain" })).toBeInTheDocument();
    expect(within(sent).getByRole("link", { name: "Kembali ke beranda" })).toHaveAttribute(
      "href",
      role === "field_officer" ? "/sensus" : "/dasbor/peragaan",
    );

    const [req] = submits();
    expect(req.body).toMatchObject({
      block_id: demo.block_id,
      surveyed_at: demo.surveyed_at,
      palms_observed: 136,
      palms_attacked: 6,
      area_observed_ha: 1,
      fronds_observed: 0,
      fronds_damaged: 0,
      notes: null,
    });
    expect(req.body!.id).toMatch(/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
    expect(statusColours()).toHaveLength(0);
  });

  it("Isi blok lain: a new isian with a new UUID", async () => {
    await openCensus("field_officer");
    await fillDemo();
    send();
    fireEvent.click(await screen.findByRole("button", { name: "Isi blok lain" }));
    await waitFor(() => expect(step()).toBe("1 dari 4"));
    expect(within(screen.getByTestId("block-B3")).getByRole("radio")).not.toBeChecked();
    await fillDemo();
    send();
    await screen.findByTestId("census-sent");
    const [a, b] = submits();
    expect(a.body!.id).not.toBe(b.body!.id);
  });

  it("validation per step, in plain words, before moving on", async () => {
    await openCensus("field_officer");
    next();
    expect(await screen.findByText("Pilih blok")).toBeInTheDocument();
    expect(step()).toBe("1 dari 4");
    fireEvent.click(within(screen.getByTestId("block-B3")).getByRole("radio"));
    next();
    await waitFor(() => expect(step()).toBe("2 dari 4"));

    type(/pokok yang diamati/, "5");
    type(/terserang kumbang/, "6");
    next();
    expect(await screen.findByText("Pokok terserang tidak boleh lebih banyak dari pokok diamati")).toBeInTheDocument();
    expect(step()).toBe("2 dari 4");
    type(/pokok yang diamati/, "");
    next();
    expect(await screen.findByText("Pokok diamati: isi dengan angka")).toBeInTheDocument();
    type(/pokok yang diamati/, "136");
    next();
    await waitFor(() => expect(step()).toBe("3 dari 4"));

    next(); // area still empty
    expect(await screen.findByText("Luas diamati: isi dengan angka")).toBeInTheDocument();
    type(/hektar yang diamati/, "0,5"); // comma decimal from the number keyboard
    type(/pelepah yang diamati/, "2");
    type(/pelepah yang rusak/, "3");
    next();
    expect(await screen.findByText("Pelepah rusak tidak boleh lebih banyak dari pelepah diamati")).toBeInTheDocument();
    expect(step()).toBe("3 dari 4");
    type(/pelepah yang rusak/, "1");
    next();
    await waitFor(() => expect(step()).toBe("4 dari 4"));
    // 6 / 0,5 ha = 12,0; 1 of 2 fronds = 50,0 %
    expect(screen.getByTestId("census-preview")).toHaveTextContent("12,0 pokok terserang per ha");
    expect(screen.getByTestId("census-preview")).toHaveTextContent("50,0% pelepah rusak");
    // the errors are neutral text, never yellow/red
    expect(statusColours()).toHaveLength(0);
  });

  it("Kembali keeps what was typed", async () => {
    await openCensus("field_officer");
    await fillDemo();
    fireEvent.click(screen.getByRole("button", { name: /Kembali/ }));
    await waitFor(() => expect(step()).toBe("3 dari 4"));
    fireEvent.click(screen.getByRole("button", { name: /Kembali/ }));
    await waitFor(() => expect(step()).toBe("2 dari 4"));
    expect(screen.getByLabelText(/pokok yang diamati/)).toHaveValue("136");
  });

  it("− / + change the count and never go below 0", async () => {
    await openCensus("field_officer");
    fireEvent.click(within(screen.getByTestId("block-B3")).getByRole("radio"));
    next();
    await waitFor(() => expect(step()).toBe("2 dari 4"));
    const add = screen.getByRole("button", { name: "Tambah pokok terserang" });
    const sub = screen.getByRole("button", { name: "Kurangi pokok terserang" });
    expect(sub).toBeDisabled();
    fireEvent.click(add);
    fireEvent.click(add);
    expect(screen.getByLabelText(/terserang kumbang/)).toHaveValue("2");
    fireEvent.click(sub);
    expect(screen.getByLabelText(/terserang kumbang/)).toHaveValue("1");
    expect(screen.getByLabelText(/terserang kumbang/)).toHaveAttribute("inputmode", "numeric");
  });

  it("touch targets ≥48 px: counter buttons and fields, block cards, date (h-14 = 56 px)", async () => {
    await openCensus("field_officer");
    const big = /(^|\s)(size|h|min-h)-(1[2-9]|[2-9]\d|\[(4[89]|[5-9]\d|\d{3})px\])(\s|$)/;
    for (const el of document.querySelectorAll<HTMLElement>("[data-touch]")) expect(el.className).toMatch(big);
    fireEvent.click(within(screen.getByTestId("block-B3")).getByRole("radio"));
    next();
    await waitFor(() => expect(step()).toBe("2 dari 4"));
    const touch = document.querySelectorAll<HTMLElement>("[data-touch]");
    expect(touch).toHaveLength(6); // 2 counters × (−, field, +)
    for (const el of touch) expect(el.className).toMatch(big);
    next();
    await waitFor(() => expect(step()).toBe("3 dari 4"));
    expect(screen.getByLabelText(/hektar yang diamati/)).toHaveAttribute("inputmode", "decimal");
    for (const el of document.querySelectorAll<HTMLElement>("[data-touch]")) expect(el.className).toMatch(big);
  });

  it("the census limit (5) is never rendered and getSettings is never called", async () => {
    await openCensus("tarupala_admin");
    const seen: string[] = [];
    const look = () => seen.push(document.body.textContent ?? "");
    look();
    fireEvent.click(within(screen.getByTestId("block-B3")).getByRole("radio"));
    next();
    await waitFor(() => expect(step()).toBe("2 dari 4"));
    look();
    type(/pokok yang diamati/, "136");
    type(/terserang kumbang/, "6");
    next();
    await waitFor(() => expect(step()).toBe("3 dari 4"));
    look();
    type(/hektar yang diamati/, "1");
    next();
    await waitFor(() => expect(step()).toBe("4 dari 4"));
    look();
    send();
    await screen.findByTestId("census-sent");
    look();
    for (const text of seen) expect(text.match(/.{0,40}\b(batas|ambang|melewati)\b.{0,40}/i)?.[0] ?? null).toBeNull();
    expect(recorder.log.some((l) => l.key.endsWith("/settings"))).toBe(false);
  });

  it("network error → neutral Tersimpan di HP, then Coba kirim sekarang resends the same id → Terkirim", async () => {
    await openCensus("field_officer");
    await fillDemo();
    server.use(http.post(SUBMIT_MSW, () => HttpResponse.error(), { once: true }));
    send();
    const unsent = await screen.findByTestId("census-queued");
    expect(within(unsent).getByRole("heading", { level: 1 })).toHaveTextContent("Tersimpan di HP, belum terkirim");
    expect(statusColours()).toHaveLength(0);

    fireEvent.click(within(unsent).getByRole("button", { name: "Coba kirim sekarang" }));
    await screen.findByTestId("census-sent");
    const [first, second] = submits();
    expect(second.body!.id).toBe(first.body!.id);
    expect(second.body!.client_created_at).toBe(first.body!.client_created_at);
  });

  it("a resend of a stored isian (200) also ends on Terkirim with the same id", async () => {
    await openCensus("field_officer");
    await fillDemo();
    // the first request reaches the server, but the answer is lost on the way back
    server.use(
      http.post(SUBMIT_MSW, async ({ request }) => {
        await fetch(new Request(request.url, { method: "POST", headers: request.headers, body: await request.text() }));
        return HttpResponse.error();
      }, { once: true }),
    );
    send();
    await screen.findByTestId("census-queued");
    fireEvent.click(screen.getByRole("button", { name: "Coba kirim sekarang" }));
    expect(await screen.findByTestId("census-sent")).toHaveTextContent("6,0 pokok terserang per ha");
    const ids = new Set(submits().map((s) => s.body!.id));
    expect(ids.size).toBe(1);
  });

  it("409 census_id_conflict → neutral message, Mulai isian baru starts over with a new id", async () => {
    await openCensus("field_officer");
    await fillDemo();
    server.use(
      http.post(SUBMIT_MSW, () =>
        HttpResponse.json(
          { type: "about:blank", title: "Conflict", status: 409, code: "census_id_conflict", detail: "Id isian sudah dipakai." },
          { status: 409, headers: { "Content-Type": "application/problem+json" } },
        ),
        { once: true },
      ),
    );
    send();
    const conflict = await screen.findByTestId("census-conflict");
    expect(statusColours()).toHaveLength(0);
    fireEvent.click(within(conflict).getByRole("button", { name: "Mulai isian baru" }));
    await waitFor(() => expect(step()).toBe("1 dari 4"));
    await fillDemo();
    send();
    await screen.findByTestId("census-sent");
    const [a, b] = submits();
    expect(b.body!.id).not.toBe(a.body!.id);
  });

  it("422 from the server → back to the step that asks for the field, with errors[] under it", async () => {
    await openCensus("field_officer");
    await fillDemo();
    server.use(
      http.post(SUBMIT_MSW, () =>
        HttpResponse.json(
          {
            type: "about:blank",
            title: "Unprocessable Content",
            status: 422,
            code: "validation_error",
            detail: "Ada isian yang tidak sah.",
            errors: [{ field: "palms_attacked", message: "Pokok terserang tidak boleh lebih banyak dari pokok diamati." }],
          },
          { status: 422, headers: { "Content-Type": "application/problem+json" } },
        ),
        { once: true },
      ),
    );
    send();
    await waitFor(() => expect(step()).toBe("2 dari 4"));
    const field = screen.getByLabelText(/terserang kumbang/);
    expect(field).toHaveAttribute("aria-invalid", "true");
    expect(screen.getByTestId("counter-palms_attacked")).toHaveTextContent(
      "Pokok terserang tidak boleh lebih banyak dari pokok diamati.",
    );
    expect(statusColours()).toHaveLength(0);
  });

  it("after sending, the overview cache is invalidated (Merah shows without waiting for the poll)", async () => {
    const spy = vi.spyOn(QueryClient.prototype, "invalidateQueries");
    try {
      await openCensus("tarupala_admin");
      await fillDemo();
      const before = recorder.log.filter((l) => l.key === `GET ${OVERVIEW_PATH}`).length;
      const sentAt = Date.now();
      send();
      await screen.findByTestId("census-sent");
      expect(spy).toHaveBeenCalledWith({ queryKey: ["overview", COOP] });
      expect(spy).toHaveBeenCalledWith({ queryKey: ["census-surveys", COOP] }); // Riwayat sensus (W10)
      await waitFor(() => expect(recorder.log.filter((l) => l.key === `GET ${OVERVIEW_PATH}`).length).toBe(before + 1));
      expect(Date.now() - sentAt).toBeLessThan(3000); // sooner than the next 3 s poll
    } finally {
      spy.mockRestore();
    }
  });

  it("only overview is polled: the flow loads blocks once and sends one POST", async () => {
    await openCensus("field_officer");
    await fillDemo();
    send();
    await screen.findByTestId("census-sent");
    const keys = new Set(recorder.log.map((l) => l.key));
    expect([...keys].sort()).toEqual(
      [
        `GET ${OVERVIEW_PATH}`,
        `GET /api/v1/cooperatives/${COOP}/blocks`,
        "GET /api/v1/auth/me",
        `POST ${SUBMIT_PATH}`,
      ].sort(),
    );
    expect(recorder.log.filter((l) => l.key.endsWith("/blocks"))).toHaveLength(1);
  });

  it("401 while sending → /masuk (the isian stays in the phone queue, see w08.test)", async () => {
    await openCensus("field_officer");
    await fillDemo();
    act(() => mockSession.set(null));
    send();
    await waitFor(() => expect(location.pathname).toBe("/masuk"));
  });
});

describe("Sensus desktop 1280", () => {
  it("the same steps in a ±560 px card, one step at a time", async () => {
    await openCensus("manager", 1280);
    const card = screen.getByTestId("census-steps");
    expect(card.className).toMatch(/max-w-\[560px\]/);
    expect(card.className).toMatch(/mx-auto/);
    expect(step()).toBe("1 dari 4");
    expect(screen.queryByLabelText(/pokok yang diamati/)).toBeNull();
    await fillDemo();
    expect(screen.queryByLabelText(/pokok yang diamati/)).toBeNull();
    send();
    expect(await screen.findByTestId("census-sent")).toHaveTextContent("6,0 pokok terserang per ha");
    expect(statusColours()).toHaveLength(0);
  });
});
