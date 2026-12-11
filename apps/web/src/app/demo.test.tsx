/**
 * W06: Panel peragaan (L-D1) and Perangkat (L-D2), rendered as the real app against MSW
 * (contract examples + fixture points/devices, with the API's demo rules in handlers.ts).
 */
import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { http, HttpResponse } from "msw/http";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { Overview } from "@/lib/api/client";
import type { Role } from "@/lib/nav";
import { contract, mockSession, setMockDemoMode, toMswPath } from "@/mocks/handlers";
import { server } from "@/mocks/node";
import { location } from "@/test/navigation-mock";
import { renderApp } from "@/test/render-app";
import { setViewport } from "@/test/viewport";

vi.mock("next/navigation", async () => (await import("@/test/navigation-mock")).navigationMock);

afterEach(() => vi.useRealTimers());

const demo = contract.examples.OverviewDemo as Overview;
const COOP = demo.cooperative.id;
const path = (operationId: string) => toMswPath(contract.operations.find((o) => o.operationId === operationId)!.path);
const device = (uid: string) => contract.demoMaster.devices.find((d) => d.device_uid === uid)!;
const point = (code: string) => contract.demoMaster.monitoringPoints.find((p) => p.code === code)!;

async function openAs(role: Role, url: string) {
  mockSession.set(role);
  renderApp(url);
  await screen.findByTestId("app-header");
}

/** Records the JSON bodies sent as "METHOD /path" while `fn` runs. */
async function recordBodies(fn: (log: { key: string; body: unknown }[]) => Promise<void>) {
  const log: { key: string; body: unknown }[] = [];
  const on = async ({ request }: { request: Request }) => {
    const key = `${request.method} ${new URL(request.url).pathname}`;
    const body = request.method === "GET" ? null : await request.clone().json().catch(() => null);
    log.push({ key, body });
  };
  server.events.on("request:start", on);
  try {
    await fn(log);
  } finally {
    server.events.removeListener("request:start", on);
  }
}

const card = (code: string) => screen.getByTestId(`demo-point-${code}`);
const button = (el: HTMLElement, name: string | RegExp) => within(el).getByRole("button", { name });
const SOURCE_PATH = (code: string) => `PUT /api/v1/cooperatives/${COOP}/monitoring-points/${point(code).id}/source`;
const INJECT_PATH = `POST /api/v1/cooperatives/${COOP}/demo/inject`;

async function openPanel(width = 360) {
  setViewport(width);
  await openAs("tarupala_admin", "/dasbor/peragaan");
  await screen.findByTestId("demo-point-S1");
}

async function toSimulation(code: string) {
  fireEvent.click(button(card(code), "Pindah ke simulasi"));
  await waitFor(() => expect(within(card(code)).getByTestId("demo-source")).toHaveTextContent("Simulasi TRP-SIM-01"));
}

describe("Panel peragaan (L-D1)", () => {
  it("one card per board point S1, H1, G1: source in words, latest value from the overview, input off on the board", async () => {
    await openPanel();
    expect(screen.getByRole("heading", { level: 1, name: "Panel peragaan" })).toBeInTheDocument();
    const cards = screen.getAllByTestId(/^demo-point-/);
    expect(cards.map((c) => c.dataset.testid)).toEqual(["demo-point-S1", "demo-point-H1", "demo-point-G1"]);
    for (const c of cards) {
      expect(within(c).getByTestId("demo-source")).toHaveTextContent("Sumber: Papan TRP-D01");
      expect(within(c).queryByText(/^simulasi$/i)).toBeNull();
      expect(button(c, "Pindah ke simulasi")).toBeEnabled();
      expect(within(c).getByTestId("inject-hint")).toHaveTextContent("Titik ini sedang memakai papan. Pindahkan ke simulasi dulu.");
    }
    await waitFor(() => expect(within(card("S1")).getByTestId("demo-value")).toHaveTextContent("13 ekor minggu ini"));
    expect(within(card("H1")).getByTestId("demo-value")).toHaveTextContent("1,0 mm hujan hari ini");
    expect(within(card("G1")).getByTestId("demo-value")).toHaveTextContent("Air 37 cm di bawah permukaan");
    expect(card("S1")).toHaveTextContent("Data terakhir 09.20.10 WIB");

    expect(button(card("S1"), "+1 tangkapan")).toBeDisabled();
    expect(button(card("S1"), "+5 tangkapan")).toBeDisabled();
    expect(button(card("H1"), "+1 pulsa hujan")).toBeDisabled();
    expect(button(card("G1"), "Kirim")).toBeDisabled();
    // ≥56 px buttons on the phone (h-14), 48 px from 1024 px
    expect(button(card("S1"), "Pindah ke simulasi").className).toMatch(/\bh-14\b.*\blg:h-12\b/);
    expect(screen.getByText("Belum ada input tiruan di sesi ini.")).toBeInTheDocument();
  });

  it("S1 to simulation and back: device and sensor from listDevices, +1 and +5, log of the results", async () => {
    await openPanel();
    await recordBodies(async (log) => {
      await toSimulation("S1");
      expect(log.find((l) => l.key === SOURCE_PATH("S1"))!.body).toEqual({ device_id: device("TRP-SIM-01").id, sensor_key: "ir1" });
    });
    const s1 = card("S1");
    expect(within(s1).getByText(/^simulasi$/i)).toBeInTheDocument();
    expect(within(s1).queryByTestId("inject-hint")).toBeNull();

    await recordBodies(async (log) => {
      fireEvent.click(button(s1, "+1 tangkapan"));
      await waitFor(() => expect(screen.getAllByTestId("inject-log-row")).toHaveLength(1));
      expect(log.find((l) => l.key === INJECT_PATH)!.body).toEqual({ monitoring_point_id: point("S1").id, kind: "catch", count: 1 });
    });
    expect(screen.getAllByTestId("inject-log-row")[0]).toHaveTextContent(/WIB\s*S1\s*1 tangkapan\s*TRP-SIM-01 #42/);
    await waitFor(() => expect(within(s1).getByTestId("demo-value")).toHaveTextContent("14 ekor minggu ini"));

    fireEvent.click(button(s1, "+5 tangkapan"));
    await waitFor(() => expect(screen.getAllByTestId("inject-log-row")).toHaveLength(2));
    expect(screen.getAllByTestId("inject-log-row")[0]).toHaveTextContent("5 tangkapan");
    await waitFor(() => expect(within(s1).getByTestId("demo-value")).toHaveTextContent("19 ekor minggu ini"));

    await recordBodies(async (log) => {
      fireEvent.click(button(s1, "Kembali ke papan"));
      await waitFor(() => expect(within(card("S1")).getByTestId("demo-source")).toHaveTextContent("Papan TRP-D01"));
      expect(log.find((l) => l.key === SOURCE_PATH("S1"))!.body).toEqual({ device_id: device("TRP-D01").id, sensor_key: "ir1" });
    });
    expect(button(card("S1"), "+1 tangkapan")).toBeDisabled();
  });

  it("H1 rain pulse and G1 depth (36, then 37) send their own kinds", async () => {
    await openPanel(1280);
    await toSimulation("H1");
    await toSimulation("G1");
    await recordBodies(async (log) => {
      fireEvent.click(button(card("H1"), "+1 pulsa hujan"));
      await waitFor(() => expect(screen.getAllByTestId("inject-log-row")).toHaveLength(1));
      const depth = within(card("G1")).getByLabelText("Kedalaman air (cm di bawah permukaan)");
      fireEvent.change(depth, { target: { value: "36" } });
      fireEvent.click(button(card("G1"), "Kirim"));
      await waitFor(() => expect(screen.getAllByTestId("inject-log-row")).toHaveLength(2));
      fireEvent.change(depth, { target: { value: "37" } });
      fireEvent.click(button(card("G1"), "Kirim"));
      await waitFor(() => expect(screen.getAllByTestId("inject-log-row")).toHaveLength(3));
      expect(log.filter((l) => l.key === INJECT_PATH).map((l) => l.body)).toEqual([
        { monitoring_point_id: point("H1").id, kind: "rain_tip", count: 1 },
        { monitoring_point_id: point("G1").id, kind: "water_depth", depth_cm: 36 },
        { monitoring_point_id: point("G1").id, kind: "water_depth", depth_cm: 37 },
      ]);
    });
    const rows = screen.getAllByTestId("inject-log-row");
    expect(rows[0]).toHaveTextContent("G1air 37 cm di bawah permukaan");
    expect(rows[1]).toHaveTextContent("air 36 cm");
    expect(rows[2]).toHaveTextContent("H10,2 mm hujan");
    await waitFor(() => expect(within(card("G1")).getByTestId("demo-value")).toHaveTextContent("Air 37 cm"));

    // a depth that is not a number is caught before sending
    fireEvent.change(within(card("G1")).getByLabelText(/Kedalaman air/), { target: { value: "dalam" } });
    fireEvent.click(button(card("G1"), "Kirim"));
    expect(card("G1")).toHaveTextContent("Isi kedalaman air dalam cm, mis. 36.");
  });

  it("10 results at most in the log", async () => {
    await openPanel();
    await toSimulation("S1");
    for (let i = 1; i <= 11; i++) {
      fireEvent.click(button(card("S1"), "+1 tangkapan"));
      await waitFor(() => expect(button(card("S1"), "+1 tangkapan")).toBeEnabled());
    }
    await waitFor(() => expect(screen.getAllByTestId("inject-log-row")).toHaveLength(10));
    expect(screen.getAllByTestId("inject-log-row")[0]).toHaveTextContent("#52");
  });

  it("409 point_not_simulated from the API is a plain sentence", async () => {
    await openPanel();
    await toSimulation("S1");
    server.use(
      http.post(path("injectDemoReading"), () =>
        HttpResponse.json(
          { type: "about:blank", title: "Conflict", status: 409, code: "point_not_simulated", detail: "Sumber titik ini perangkat fisik." },
          { status: 409, headers: { "Content-Type": "application/problem+json" } },
        ),
      ),
    );
    fireEvent.click(button(card("S1"), "+1 tangkapan"));
    await waitFor(() =>
      expect(within(card("S1")).getByTestId("demo-message")).toHaveTextContent("Titik ini sedang memakai papan. Pindahkan ke simulasi dulu."),
    );
    expect(card("S1")).not.toHaveTextContent("point_not_simulated");
  });

  it("409 sensor_in_use and 422 are plain sentences, never codes", async () => {
    await openPanel();
    server.use(
      http.put(path("setMonitoringPointSource"), () =>
        HttpResponse.json(
          { type: "about:blank", title: "Conflict", status: 409, code: "sensor_in_use", detail: "Sensor ir1 di TRP-SIM-01 sedang dipakai titik lain." },
          { status: 409, headers: { "Content-Type": "application/problem+json" } },
        ),
      ),
    );
    fireEvent.click(button(card("S1"), "Pindah ke simulasi"));
    await waitFor(() =>
      expect(within(card("S1")).getByTestId("demo-message")).toHaveTextContent(
        "Sensor ir1 di TRP-SIM-01 sedang dipakai titik lain. Kembalikan titik itu dulu, lalu coba lagi.",
      ),
    );
    expect(within(card("S1")).getByTestId("demo-source")).toHaveTextContent("Papan TRP-D01");

    server.use(
      http.put(path("setMonitoringPointSource"), () =>
        HttpResponse.json(
          {
            type: "about:blank",
            title: "Unprocessable Content",
            status: 422,
            code: "validation_error",
            detail: "Ada isian yang tidak sah.",
            errors: [{ field: "device_id", message: "Perangkat dinonaktifkan." }],
          },
          { status: 422, headers: { "Content-Type": "application/problem+json" } },
        ),
      ),
    );
    fireEvent.click(button(card("H1"), "Pindah ke simulasi"));
    await waitFor(() => expect(within(card("H1")).getByTestId("demo-message")).toHaveTextContent(/^Perangkat dinonaktifkan\.$/));
    expect(document.body.textContent).not.toMatch(/sensor_in_use|validation_error/);
  });

  it("the real mock answers sensor_in_use when the simulator's sensor is taken", async () => {
    // S2 already uses ir1 of TRP-SIM-02: moving S1 there is refused by the API rule.
    mockSession.set("tarupala_admin");
    const res = await fetch(`http://localhost/api/v1/cooperatives/${COOP}/monitoring-points/${point("S1").id}/source`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ device_id: device("TRP-SIM-02").id, sensor_key: "ir1" }),
    });
    expect(res.status).toBe(409);
    expect((await res.json()).code).toBe("sensor_in_use");
  });

  it("Reset peragaan: far below, two steps, then every query is reloaded and the log is emptied", async () => {
    await openPanel();
    await toSimulation("S1");
    fireEvent.click(button(card("S1"), "+1 tangkapan"));
    await waitFor(() => expect(screen.getAllByTestId("inject-log-row")).toHaveLength(1));

    const reset = screen.getByTestId("demo-reset");
    expect(reset.className).toMatch(/\bmt-16\b/);
    // it is the last block of the panel
    expect(reset.parentElement!.lastElementChild).toBe(reset);
    await recordBodies(async (log) => {
      fireEvent.click(button(reset, "Reset peragaan…"));
      expect(within(reset).getByTestId("reset-confirm")).toHaveTextContent("Yakin?");
      fireEvent.click(button(reset, "Batal"));
      expect(within(reset).queryByTestId("reset-confirm")).toBeNull();
      expect(log.some((l) => l.key.endsWith("/demo/reset"))).toBe(false);

      fireEvent.click(button(reset, "Reset peragaan…"));
      fireEvent.click(button(reset, "Ya, reset sekarang"));
      await waitFor(() => expect(within(reset).getByRole("status")).toHaveTextContent(/Peragaan sudah direset pukul \d\d\.\d\d\.\d\d WIB\./));
      expect(log.filter((l) => l.key.endsWith("/demo/reset"))).toHaveLength(1);
      // invalidated: the source and the overview come again from the API
      await waitFor(() => expect(within(card("S1")).getByTestId("demo-source")).toHaveTextContent("Papan TRP-D01"));
      expect(log.some((l) => l.key.endsWith("/monitoring-points"))).toBe(true);
      expect(log.some((l) => l.key.endsWith("/overview"))).toBe(true);
    });
    expect(screen.queryByTestId("inject-log-row")).toBeNull();
    await waitFor(() => expect(within(card("S1")).getByTestId("demo-value")).toHaveTextContent("13 ekor"));
  });

  it("demo_mode false: every button is off, with the reason", async () => {
    setMockDemoMode(false);
    await openPanel();
    expect(await screen.findByTestId("demo-off")).toHaveTextContent("Mode peragaan sedang mati");
    const panel = screen.getByTestId("demo-point-S1").closest("main")!;
    const buttons = within(panel).getAllByRole("button");
    expect(buttons.length).toBeGreaterThanOrEqual(7);
    for (const b of buttons) expect(b).toBeDisabled();
    expect(within(card("G1")).getByLabelText(/Kedalaman air/)).toBeDisabled();
  });

  it.each<Role>(["manager", "ics_officer", "field_officer"])("%s cannot open the panel", async (role) => {
    setViewport(360);
    mockSession.set(role);
    renderApp("/dasbor/peragaan");
    await waitFor(() => expect(location.pathname).not.toBe("/dasbor/peragaan"));
    expect(screen.queryByTestId("demo-point-S1")).toBeNull();
  });

  it.each([360, 1280])("no yellow or red anywhere on the panel (%i px)", async (width) => {
    await openPanel(width);
    await toSimulation("S1");
    expect(document.querySelector("main [class*='alert-yellow'], main [class*='alert-red']")).toBeNull();
    expect(document.querySelector("main")!.textContent).not.toMatch(/kuning|merah/i);
  });
});

describe("Perangkat (L-D2)", () => {
  it("phone: one card per device, online in words, last data with seconds, seq, interval, sensors → points", async () => {
    setViewport(360);
    await openAs("tarupala_admin", "/dasbor/perangkat");
    const d01 = await screen.findByTestId("device-TRP-D01");
    expect(screen.getAllByTestId(/^device-TRP-/).map((e) => e.dataset.testid)).toEqual(
      ["TRP-D01", "TRP-SIM-01", "TRP-SIM-02", "TRP-SIM-03", "TRP-SIM-04"].map((u) => `device-${u}`),
    );
    expect(d01).toHaveTextContent("Fisik · ESP32 DevKit");
    expect(within(d01).getByTestId("device-online")).toHaveTextContent(/^Online$/);
    expect(d01).toHaveTextContent("Data terakhir09.12.31 WIB");
    expect(d01).toHaveTextContent("seq terakhir1532");
    expect(d01).toHaveTextContent("Intervaltiap 5 detik");
    expect(d01).toHaveTextContent(/ir1 → S1\s*btn1 → H1\s*us1 → G1/);
    expect(within(d01).queryByText(/^simulasi$/i)).toBeNull();

    const sim1 = screen.getByTestId("device-TRP-SIM-01");
    expect(within(sim1).getByText(/^simulasi$/i)).toBeInTheDocument();
    expect(sim1).toHaveTextContent("Dipakai server (riwayat dan input tiruan)");
    expect(sim1).toHaveTextContent("Tidak memetakan titik mana pun");
    expect(screen.getByTestId("device-TRP-SIM-02")).toHaveTextContent("ir1 → S2");
  });

  it("offline is a neutral word; desktop is a table", async () => {
    const items = contract.demoMaster.devices.map((d) => (d.device_uid === "TRP-SIM-03" ? { ...d, is_offline: true } : d));
    server.use(http.get(path("listDevices"), () => HttpResponse.json({ items })));
    setViewport(1280);
    await openAs("tarupala_admin", "/dasbor/perangkat");
    const row = await screen.findByTestId("device-TRP-SIM-03");
    expect(row.tagName).toBe("TR");
    expect(within(row).getByTestId("device-online")).toHaveTextContent(/^Offline$/);
    expect(within(screen.getByTestId("device-TRP-SIM-02")).getByTestId("device-online")).toHaveTextContent(/^Online$/);
    expect(document.querySelector("main [class*='alert-yellow'], main [class*='alert-red']")).toBeNull();
    expect(document.querySelector("main")!.textContent).not.toMatch(/kuning|merah/i);
  });

  it("reloads every 5 s only while the screen is open", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const devicesKey = `GET /api/v1/cooperatives/${COOP}/devices`;
    let count = 0;
    const on = ({ request }: { request: Request }) => {
      if (`${request.method} ${new URL(request.url).pathname}` === devicesKey) count++;
    };
    server.events.on("request:start", on);
    try {
      setViewport(1280);
      await openAs("tarupala_admin", "/dasbor/perangkat");
      await screen.findByTestId("device-TRP-D01");
      const first = count;
      expect(first).toBeGreaterThanOrEqual(1);
      await act(() => vi.advanceTimersByTimeAsync(5100));
      await waitFor(() => expect(count).toBe(first + 1));
      await act(() => vi.advanceTimersByTimeAsync(5100));
      await waitFor(() => expect(count).toBe(first + 2));

      act(() => location.go("/dasbor/peringatan"));
      await screen.findByRole("heading", { level: 1, name: "Peringatan" });
      const left = count;
      await act(() => vi.advanceTimersByTimeAsync(16_000));
      expect(count).toBe(left);
    } finally {
      server.events.removeListener("request:start", on);
    }
  });
});
