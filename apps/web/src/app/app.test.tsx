import { QueryClientProvider } from "@tanstack/react-query";
import { act, fireEvent, renderHook, screen, waitFor, within } from "@testing-library/react";
import { http, HttpResponse } from "msw/http";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import { makeQueryClient } from "@/components/providers";
import { useOverview } from "@/lib/api/queries";
import { ROLE_LABEL, ROLES, sideNavFor, tabsFor, type Role } from "@/lib/nav";
import { SessionContext } from "@/lib/session/context";
import { contract, demoMe, mockSession, toMswPath } from "@/mocks/handlers";
import { server } from "@/mocks/node";
import { location } from "@/test/navigation-mock";
import { renderApp } from "@/test/render-app";
import { setViewport } from "@/test/viewport";

vi.mock("next/navigation", async () => (await import("@/test/navigation-mock")).navigationMock);

const overviewDemo = contract.examples.OverviewDemo as {
  cooperative: { id: string };
  latest_notifications: { rendered_text: string }[];
};
const MESSAGE_TEXT = overviewDemo.latest_notifications[0].rendered_text;
const OVERVIEW_PATH = toMswPath(contract.operations.find((o) => o.operationId === "getOverview")!.path);

const account = (role: Role) => contract.demoAccounts.find((a) => a.role === role)!;

async function signIn(role: Role) {
  const { phone_e164, password } = account(role);
  renderApp("/masuk");
  // A local number as typed on a phone ("0812…") is sent as E.164.
  fireEvent.change(screen.getByLabelText("Nomor HP"), { target: { value: "0" + phone_e164.slice(3) } });
  fireEvent.change(screen.getByLabelText("Kata sandi"), { target: { value: password } });
  fireEvent.click(screen.getByRole("button", { name: "Masuk" }));
  await screen.findByTestId("app-header", {}, { timeout: 3000 });
}

/** Signed-in render at a URL without going through the form. */
async function openAs(role: Role, url: string) {
  mockSession.set(role);
  renderApp(url);
  await screen.findByTestId("app-header");
}

const navLabels = (el: HTMLElement) => within(el).getAllByRole("link").map((a) => a.textContent?.trim());

describe("sign in → landing screen per role (U1, W02 langkah 1)", () => {
  it.each<[Role, string]>([
    ["manager", "/dasbor"],
    ["ics_officer", "/dasbor/rekap"],
    ["field_officer", "/sensus"],
    ["tarupala_admin", "/dasbor/peragaan"],
  ])("%s lands on %s", async (role, home) => {
    setViewport(360);
    await signIn(role);
    await waitFor(() => expect(location.pathname).toBe(home));
    expect(await screen.findByRole("heading", { level: 1 })).toBeInTheDocument();
  });

  it("wrong password: neutral message, stays on /masuk", async () => {
    renderApp("/masuk");
    fireEvent.change(screen.getByLabelText("Nomor HP"), { target: { value: "+6281200000002" } });
    fireEvent.change(screen.getByLabelText("Kata sandi"), { target: { value: "salah" } });
    fireEvent.click(screen.getByRole("button", { name: "Masuk" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Nomor HP atau kata sandi salah.");
    expect(location.pathname).toBe("/masuk");
  });
});

describe("layout: 360 = bottom tabs, 1280 = side navigation (D04 5a)", () => {
  for (const role of ROLES) {
    it(`${role} at 360 px`, async () => {
      setViewport(360);
      await openAs(role, demoHome(role));
      const tabs = await screen.findByTestId("bottom-tabs");
      expect(navLabels(tabs)).toEqual(tabsFor(role).map((d) => d.label));
      expect(screen.queryByTestId("side-nav")).toBeNull();
      expect(screen.getByRole("button", { name: /Akun/ })).toBeInTheDocument();
    });

    it(`${role} at 1280 px`, async () => {
      setViewport(1280);
      await openAs(role, demoHome(role));
      const side = await screen.findByTestId("side-nav");
      const nav = within(side).getByRole("navigation", { name: "Navigasi utama" });
      expect(navLabels(nav)).toEqual(sideNavFor(role).map((d) => d.label));
      expect(screen.queryByTestId("bottom-tabs")).toBeNull();
      // name + role under the navigation (L-U2)
      expect(within(side).getByTestId("account-summary")).toHaveTextContent(demoMe[role].user.name + ROLE_LABEL[role]);
    });
  }
});

function demoHome(role: Role) {
  return { manager: "/dasbor", ics_officer: "/dasbor/rekap", field_officer: "/sensus", tarupala_admin: "/dasbor/peragaan" }[role];
}

describe("shared states (D04 4.0)", () => {
  it("header: cooperative, Diperbarui from server_time, PERAGAAN chip, never a status badge", async () => {
    setViewport(1280);
    await openAs("manager", "/dasbor");
    const header = screen.getByTestId("app-header");
    expect(await within(header).findByTestId("updated-at")).toHaveTextContent("Diperbarui 09.20");
    expect(header).toHaveTextContent("KUD Percontohan Tarupala");
    expect(within(header).getByTestId("demo-chip")).toHaveTextContent(/peragaan/i);
    // Beranda shows 1 red + 2 yellow open alerts; none of that reaches the header.
    expect(header.textContent).not.toMatch(/kuning|merah/i);
  });

  it("offline: neutral band with the last time, old data stays on screen", async () => {
    setViewport(360);
    await openAs("manager", "/dasbor");
    expect(await screen.findByTestId("avg-per-trap")).toHaveTextContent("10,3");
    server.use(http.get(OVERVIEW_PATH, () => HttpResponse.error()));
    const band = await screen.findByTestId("offline-band", {}, { timeout: 5000 });
    expect(band).toHaveTextContent("Tidak tersambung. Data terakhir 09.20.");
    expect(screen.getByTestId("avg-per-trap")).toHaveTextContent("10,3");
  });

  it("401 from any API → /masuk with a neutral 'session ended' line", async () => {
    setViewport(360);
    await openAs("manager", "/dasbor");
    await screen.findByTestId("avg-per-trap");
    act(() => mockSession.set(null)); // server forgot the session
    await waitFor(() => expect(location.pathname).toBe("/masuk"), { timeout: 5000 });
    expect(await screen.findByText("Sesi berakhir. Silakan masuk lagi.")).toBeInTheDocument();
  });

  it("first visit without a session goes to /masuk without that line", async () => {
    renderApp("/dasbor");
    await waitFor(() => expect(location.pathname).toBe("/masuk"));
    expect(location.search).toBe("");
  });
});

describe("K46: a field officer never sees message text", () => {
  it.each(["/sensus", "/dasbor/peringatan", "/dasbor/peringatan/a0000000-0000-4000-8000-000000000001", "/sensus/isi"])(
    "%s",
    async (url) => {
      setViewport(1280);
      await openAs("field_officer", url);
      await screen.findByRole("heading", { level: 1 });
      await waitFor(() => expect(screen.getByTestId("app-header")).toHaveTextContent("Diperbarui"));
      expect(document.body.textContent).not.toContain(MESSAGE_TEXT.slice(0, 40));
    },
  );

  it("useOverview drops message text for field officers even if the API sent it", async () => {
    mockSession.set("field_officer");
    server.use(http.get(OVERVIEW_PATH, () => HttpResponse.json(overviewDemo)));
    const client = makeQueryClient();
    const me = demoMe.field_officer;
    const wrapper = ({ children }: { children: ReactNode }) => (
      <QueryClientProvider client={client}>
        <SessionContext.Provider value={{ me, cooperative: me.cooperatives[0] }}>{children}</SessionContext.Provider>
      </QueryClientProvider>
    );
    const { result } = renderHook(() => useOverview(me.cooperatives[0].id), { wrapper });
    await waitFor(() => expect(result.current.data).toBeDefined());
    expect(result.current.data!.latest_notifications).toEqual([]);
  });
});

describe("access per role", () => {
  it("a field officer sent to /dasbor/rekap lands on /sensus", async () => {
    await openAs("field_officer", "/dasbor/rekap");
    await waitFor(() => expect(location.pathname).toBe("/sensus"));
  });

  it("office roles opening /sensus get the census form", async () => {
    await openAs("tarupala_admin", "/sensus");
    await waitFor(() => expect(location.pathname).toBe("/sensus/isi"));
  });

  it("pages not built yet say so plainly", async () => {
    await openAs("tarupala_admin", "/dasbor/kesehatan");
    expect(await screen.findByRole("heading", { name: "Kesehatan sistem" })).toBeInTheDocument();
    expect(screen.getByText(/Belum tersedia/)).toBeInTheDocument();
  });

  it("sign out → logout → /masuk", async () => {
    setViewport(1280);
    await openAs("ics_officer", "/dasbor/rekap");
    fireEvent.click(within(screen.getByTestId("side-nav")).getByRole("button", { name: "Keluar" }));
    await waitFor(() => expect(location.pathname).toBe("/masuk"));
    expect(mockSession.get()).toBeNull();
  });
});

describe("polling (K34, K43)", () => {
  it("only getOverview repeats; every other request happens once", async () => {
    const counts = new Map<string, number>();
    const onRequest = ({ request }: { request: Request }) => {
      const key = `${request.method} ${new URL(request.url).pathname}`;
      counts.set(key, (counts.get(key) ?? 0) + 1);
    };
    server.events.on("request:start", onRequest);
    try {
      setViewport(1280);
      await openAs("ics_officer", "/dasbor/rekap"); // overview poll + monthly report + me
      const overviewKey = `GET /api/v1/cooperatives/${overviewDemo.cooperative.id}/overview`;
      await waitFor(() => expect(counts.get(overviewKey)).toBeGreaterThanOrEqual(2), { timeout: 5000 });
      const repeated = [...counts].filter(([k, n]) => k !== overviewKey && n > 1);
      expect(repeated).toEqual([]);
    } finally {
      server.events.removeListener("request:start", onRequest);
    }
  });
});

describe("Mode panggung (K43, P1 as a CSS mode)", () => {
  it("the side-nav switch sets data-stage on <html>, kept in localStorage; Esc turns it off", async () => {
    setViewport(1366);
    await openAs("manager", "/dasbor");
    const toggle = within(screen.getByTestId("side-nav")).getByRole("switch", { name: "Mode panggung" });
    fireEvent.click(toggle);
    expect(document.documentElement.hasAttribute("data-stage")).toBe(true);
    expect(localStorage.getItem("tarupala:stage")).toBe("1");
    fireEvent.keyDown(window, { key: "Escape" });
    await waitFor(() => expect(document.documentElement.hasAttribute("data-stage")).toBe(false));
    expect(localStorage.getItem("tarupala:stage")).toBeNull();
  });

  it("is not offered to field officers", async () => {
    setViewport(1280);
    await openAs("field_officer", "/sensus");
    expect(within(screen.getByTestId("side-nav")).queryByRole("switch")).toBeNull();
  });
});
