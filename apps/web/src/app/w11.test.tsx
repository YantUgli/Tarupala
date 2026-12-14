/**
 * W11: Kesehatan sistem (L-D4) and "Jalankan evaluasi sekarang" in the demo panel, rendered as
 * the real app against MSW (contract examples getSystemHealth / evaluateNow).
 */
import { QueryClient } from "@tanstack/react-query";
import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { http, HttpResponse } from "msw/http";
import { describe, expect, it, vi } from "vitest";
import type { Role } from "@/lib/nav";
import { clockSkewText, evaluateText, jobLabel, relativeAgo, type SystemHealth } from "@/lib/health";
import { contract, mockSession, setMockDemoMode, toMswPath } from "@/mocks/handlers";
import { server } from "@/mocks/node";
import { location } from "@/test/navigation-mock";
import { renderApp } from "@/test/render-app";
import { setViewport } from "@/test/viewport";

vi.mock("next/navigation", async () => (await import("@/test/navigation-mock")).navigationMock);

const healthOp = contract.operations.find((o) => o.operationId === "getSystemHealth")!;
const evalOp = contract.operations.find((o) => o.operationId === "evaluateNow")!;
const example = healthOp.body as SystemHealth;

function serveHealth(patch: (h: SystemHealth) => SystemHealth) {
  server.use(http.get(toMswPath(healthOp.path), () => HttpResponse.json(patch(structuredClone(example)))));
}

async function openAs(role: Role, url: string, width = 360) {
  setViewport(width);
  mockSession.set(role);
  renderApp(url);
  await screen.findByTestId("app-header");
}

describe("helpers", () => {
  it("job names in Indonesian, unknown name as is", () => {
    expect(jobLabel("message_queue")).toBe("Kirim pesan");
    expect(jobLabel("device_offline")).toBe("Cek perangkat offline");
    expect(jobLabel("monthly_report")).toBe("Rekap bulanan");
    expect(jobLabel("daily_evaluation")).toBe("Evaluasi harian 06.00");
    expect(jobLabel("weekly_evaluation")).toBe("Evaluasi mingguan Senin 00.05");
    expect(jobLabel("cleanup_tokens")).toBe("cleanup_tokens");
  });
  it("relative time, clock skew and result sentence", () => {
    const t = Date.parse("2026-12-16T02:30:00Z");
    expect(relativeAgo("2026-12-16T02:29:58Z", t)).toBe("2 detik lalu");
    expect(relativeAgo("2026-12-16T02:21:40Z", t)).toBe("8 menit lalu");
    expect(clockSkewText("2026-12-16T02:30:00Z", t + 30_000)).toBeNull();
    expect(clockSkewText("2026-12-16T02:30:00Z", t + 5 * 60_000)).toBe("Jam HP ini lebih cepat 5 menit dari server.");
    expect(clockSkewText("2026-12-16T02:30:00Z", t - 3 * 3600_000)).toBe("Jam HP ini lebih lambat 3 jam dari server.");
    expect(evaluateText({ evaluated_at: "", scope: "all", alerts_created: 1, alerts_updated: 0, alerts_resolved: 0 })).toBe(
      "Evaluasi keduanya: 1 baru, 0 diperbarui, 0 ditutup",
    );
  });
});

describe("Kesehatan sistem (L-D4)", () => {
  it.each([360, 1280])("shows devices, queue and jobs from the contract example (%i px)", async (width) => {
    await openAs("tarupala_admin", "/dasbor/kesehatan", width);
    expect(await screen.findByRole("heading", { level: 1, name: "Kesehatan sistem" })).toBeInTheDocument();
    await screen.findByTestId("health-devices");
    expect(screen.getByTestId("health-server-time")).toHaveTextContent("Waktu server 09.30.00 WIB");
    const board = screen.getByTestId("health-device-TRP-D01");
    expect(within(board).getByTestId("health-device-state")).toHaveTextContent("Offline");
    expect(within(board).queryByText(/simulasi/i)).toBeNull();
    const sim = screen.getByTestId("health-device-TRP-SIM-02");
    expect(within(sim).getByTestId("health-device-state")).toHaveTextContent("Online");
    expect(within(sim).getByText(/simulasi/i)).toBeInTheDocument();
    expect(sim).toHaveTextContent("Terakhir terlihat");
    expect(screen.getByTestId("health-queued")).toHaveTextContent("0");
    expect(screen.getByTestId("health-failed")).toHaveTextContent("1");
    for (const j of example.jobs) expect(screen.getByTestId(`health-job-${j.name}`)).toBeInTheDocument();
    expect(screen.getByTestId("health-job-daily_evaluation")).toHaveTextContent("Evaluasi harian 06.00");
  });

  it("never-seen device, unknown job, null run, and error without yellow or red", async () => {
    serveHealth((h) => ({
      ...h,
      devices: [...h.devices, { device_uid: "TRP-SIM-09", is_simulated: true, is_offline: false, last_seen_at: null }],
      jobs: [
        { name: "daily_evaluation", last_run_at: null, last_status: null },
        { name: "message_queue", last_run_at: "2026-12-16T02:29:00Z", last_status: "error" },
        { name: "cleanup_tokens", last_run_at: "2026-12-16T02:00:00Z", last_status: "ok" },
      ],
    }));
    await openAs("tarupala_admin", "/dasbor/kesehatan");
    await screen.findByTestId("health-jobs");
    expect(within(screen.getByTestId("health-device-TRP-SIM-09")).getByTestId("health-device-state")).toHaveTextContent("Belum pernah mengirim");
    expect(within(screen.getByTestId("health-job-daily_evaluation")).getByTestId("health-job-state")).toHaveTextContent("Belum pernah berjalan");
    const failed = screen.getByTestId("health-job-message_queue");
    expect(within(failed).getByTestId("health-job-state")).toHaveTextContent("Gagal");
    expect(screen.getByTestId("health-job-cleanup_tokens")).toHaveTextContent("cleanup_tokens");
    expect(document.querySelector("main [class*='alert-yellow'], main [class*='alert-red'], main [class*='destructive']")).toBeNull();
  });

  it("link to Pesan only when failed > 0", async () => {
    serveHealth((h) => ({ ...h, notifications: { queued: 2, failed: 3 } }));
    await openAs("tarupala_admin", "/dasbor/kesehatan");
    await screen.findByTestId("health-queue");
    expect(screen.getByTestId("health-queued")).toHaveTextContent("2");
    expect(screen.getByTestId("health-failed")).toHaveTextContent("3");
    expect(screen.getByTestId("health-messages-link")).toHaveAttribute("href", "/dasbor/pesan");
  });

  it("no link when nothing failed", async () => {
    serveHealth((h) => ({ ...h, notifications: { queued: 0, failed: 0 } }));
    await openAs("tarupala_admin", "/dasbor/kesehatan");
    await screen.findByTestId("health-queue");
    expect(screen.queryByTestId("health-messages-link")).toBeNull();
  });

  it("clock difference shown only when the phone is off by more than a minute", async () => {
    serveHealth((h) => ({ ...h, server_time: new Date(Date.now() - 10 * 60_000).toISOString() }));
    await openAs("tarupala_admin", "/dasbor/kesehatan");
    expect(await screen.findByTestId("health-skew")).toHaveTextContent("Jam HP ini lebih cepat 10 menit dari server.");
  });

  it("loads once and again only by 'Muat ulang' (no polling)", async () => {
    let calls = 0;
    server.use(
      http.get(toMswPath(healthOp.path), () => {
        calls += 1;
        return HttpResponse.json(example);
      }),
    );
    await openAs("tarupala_admin", "/dasbor/kesehatan");
    await screen.findByTestId("health-devices");
    expect(calls).toBe(1);
    expect(screen.getByTestId("health-updated")).toHaveTextContent(/^Diperbarui \d\d\.\d\d\.\d\d WIB$/);
    fireEvent.click(screen.getByRole("button", { name: /Muat ulang/ }));
    await waitFor(() => expect(calls).toBe(2));
    const src = (await import("node:fs")).readFileSync("src/components/health/health-screen.tsx", "utf8") + (await import("node:fs")).readFileSync("src/lib/api/queries.ts", "utf8").split("useSystemHealth")[1];
    expect(src).not.toMatch(/refetchInterval/);
  });

  it("a server error gives a neutral sentence and a retry", async () => {
    server.use(http.get(toMswPath(healthOp.path), () => HttpResponse.json({ code: "boom" }, { status: 500 })));
    await openAs("tarupala_admin", "/dasbor/kesehatan");
    expect(await screen.findByTestId("health-error")).toHaveTextContent("Kesehatan sistem belum bisa diambil");
  });

  it("menu: Kesehatan under 'Lainnya' on the phone and in the side nav on desktop, admin only", async () => {
    await openAs("tarupala_admin", "/dasbor/lainnya");
    expect(await screen.findByRole("link", { name: /Kesehatan/ })).toHaveAttribute("href", "/dasbor/kesehatan");
  });

  it("desktop side nav lists Kesehatan for the admin", async () => {
    await openAs("tarupala_admin", "/dasbor/peragaan", 1280);
    expect(await screen.findByRole("link", { name: /Kesehatan/ })).toBeInTheDocument();
  });

  it.each<Role>(["manager", "ics_officer", "field_officer"])("%s sees no menu entry and cannot open the screen", async (role) => {
    await openAs(role, "/dasbor/kesehatan", 1280);
    await waitFor(() => expect(location.pathname).not.toBe("/dasbor/kesehatan"));
    expect(screen.queryByRole("link", { name: /Kesehatan/ })).toBeNull();
    expect(screen.queryByTestId("health-devices")).toBeNull();
  });
});

describe("Jalankan evaluasi sekarang (panel peragaan)", () => {
  const run = () => fireEvent.click(screen.getByRole("button", { name: "Jalankan evaluasi sekarang" }));

  async function openPanel() {
    await openAs("tarupala_admin", "/dasbor/peragaan");
    await screen.findByTestId("demo-evaluate");
  }

  it("sits above 'Reset peragaan', default scope Keduanya, sends the chosen scope and writes the log", async () => {
    const bodies: unknown[] = [];
    server.events.on("request:start", async ({ request }) => {
      if (request.method === "POST" && new URL(request.url).pathname.endsWith("/demo/evaluate")) bodies.push(await request.clone().json());
    });
    await openPanel();
    const evalSection = screen.getByTestId("demo-evaluate");
    expect(evalSection.compareDocumentPosition(screen.getByTestId("demo-reset")) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(screen.getByRole("radio", { name: "Keduanya" })).toHaveAttribute("aria-checked", "true");
    run();
    await screen.findByTestId("evaluate-log-row");
    expect(screen.getByTestId("evaluate-log-row")).toHaveTextContent("Evaluasi keduanya: 1 baru, 0 diperbarui, 0 ditutup");
    fireEvent.click(screen.getByRole("radio", { name: "Harian" }));
    run();
    await waitFor(() => expect(screen.getAllByTestId("evaluate-log-row")).toHaveLength(2));
    expect(screen.getAllByTestId("evaluate-log-row")[0]).toHaveTextContent("Evaluasi harian: 0 baru");
    expect(bodies).toEqual([{ scope: "all" }, { scope: "daily" }]);
  });

  it("a successful run invalidates overview, alerts and system health", async () => {
    await openPanel();
    const spy = vi.spyOn(QueryClient.prototype, "invalidateQueries");
    run();
    await screen.findByTestId("evaluate-log-row");
    const keys = spy.mock.calls.map((c) => (c[0] as { queryKey?: unknown[] })?.queryKey?.[0]);
    expect(keys).toEqual(expect.arrayContaining(["overview", "alerts", "system-health"]));
  });

  it("403 demo_mode_off shows a neutral message", async () => {
    await openPanel();
    setMockDemoMode(false);
    // The panel disables its buttons when demo mode is off; force the server answer with the button still enabled.
    server.use(
      http.post(toMswPath(evalOp.path), () =>
        HttpResponse.json({ code: "demo_mode_off", title: "Forbidden", status: 403, detail: "x" }, { status: 403, headers: { "content-type": "application/problem+json" } }),
      ),
    );
    setMockDemoMode(true);
    run();
    expect(await screen.findByTestId("evaluate-note")).toHaveTextContent("Mode peragaan sedang mati");
    expect(screen.queryByTestId("evaluate-log-row")).toBeNull();
  });

  it.each<Role>(["manager", "ics_officer", "field_officer"])("%s has no button (cannot open the panel)", async (role) => {
    await openAs(role, "/dasbor/peragaan");
    await waitFor(() => expect(location.pathname).not.toBe("/dasbor/peragaan"));
    expect(screen.queryByRole("button", { name: "Jalankan evaluasi sekarang" })).toBeNull();
  });
});
