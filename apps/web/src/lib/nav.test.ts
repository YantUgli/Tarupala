import { describe, expect, it } from "vitest";
import { contract, demoMe } from "@/mocks/handlers";
import {
  activeHref,
  canOpen,
  DESTINATIONS,
  homeFor,
  moreDestinations,
  ROLES,
  sideNavFor,
  tabsFor,
  type Destination,
  type Me,
  type Role,
} from "./nav";

const labels = (ds: Destination[]) => ds.map((d) => d.label);

/** x-roles of a contract operation (copied from openapi.yaml by gen-mocks). */
function xRoles(operationId: string): string[] {
  const roles = contract.operationRoles[operationId];
  if (!roles) throw new Error(`${operationId} is not a contract operation`);
  return roles;
}

describe("role navigation follows D04 Bagian 3", () => {
  it("bottom tabs per role", () => {
    expect(labels(tabsFor("manager"))).toEqual(["Beranda", "Peringatan", "Grafik", "Rekap"]);
    expect(labels(tabsFor("ics_officer"))).toEqual(["Rekap", "Peringatan", "Grafik"]);
    expect(labels(tabsFor("field_officer"))).toEqual(["Beranda", "Sensus", "Peringatan"]);
    expect(labels(tabsFor("tarupala_admin"))).toEqual(["Peragaan", "Perangkat", "Peringatan", "Lainnya"]);
  });

  it("desktop side navigation: same order as the tabs, plus extras", () => {
    expect(labels(sideNavFor("manager"))).toEqual(["Beranda", "Peringatan", "Grafik", "Rekap", "Pesan", "Pengaturan"]);
    expect(labels(sideNavFor("ics_officer"))).toEqual(["Rekap", "Peringatan", "Grafik", "Pesan", "Riwayat sensus"]);
    expect(labels(sideNavFor("field_officer"))).toEqual(["Beranda", "Sensus", "Peringatan"]);
    expect(labels(sideNavFor("tarupala_admin"))).toEqual([
      "Peragaan", "Beranda", "Peringatan", "Grafik", "Rekap", "Pesan", "Perangkat", "Blok & titik", "Kesehatan", "Pengaturan",
    ]);
  });

  it("admin Lainnya lists every admin screen that is not a tab", () => {
    const more = moreDestinations().map((d) => d.id);
    expect(more).toEqual(["home", "charts", "report", "messages", "blocks", "health", "settings", "census"]);
  });
});

describe("every destination a role gets is allowed for that role by x-roles (K33)", () => {
  for (const role of ROLES) {
    it(role, () => {
      const offered = [...tabsFor(role), ...sideNavFor(role), ...(role === "tarupala_admin" ? moreDestinations() : [])];
      for (const d of offered) {
        expect(d.roles, `${d.label} not in the matrix for ${role}`).toContain(role);
        if (d.operation) expect(xRoles(d.operation), `${d.operation} refuses ${role}`).toContain(role);
      }
    });
  }

  it("the matrix never grants a screen whose operation refuses the role", () => {
    for (const d of Object.values(DESTINATIONS)) {
      if (!d.operation) continue;
      for (const role of d.roles) expect(xRoles(d.operation), `${d.id} → ${d.operation} / ${role}`).toContain(role);
    }
  });

  it("field officers get no message or report screens (K46, x-roles)", () => {
    const ids = sideNavFor("field_officer").map((d) => d.id);
    expect(ids).not.toContain("messages");
    expect(ids).not.toContain("report");
    expect(canOpen("field_officer", "/dasbor/pesan")).toBe(false);
    expect(canOpen("field_officer", "/dasbor/rekap")).toBe(false);
  });
});

describe("landing screen per role (W02 langkah 1)", () => {
  it.each<[Role, string]>([
    ["manager", "/dasbor"],
    ["ics_officer", "/dasbor/rekap"],
    ["field_officer", "/sensus"],
    ["tarupala_admin", "/dasbor/peragaan"],
  ])("%s → %s", (role, href) => {
    expect(homeFor(demoMe[role])).toBe(href);
    expect(canOpen(role, href)).toBe(true);
  });

  it("admin outside demo mode lands on Perangkat", () => {
    const me: Me = { ...demoMe.tarupala_admin, cooperatives: demoMe.tarupala_admin.cooperatives.map((c) => ({ ...c, demo_mode: false })) };
    expect(homeFor(me)).toBe("/dasbor/perangkat");
  });
});

describe("route access", () => {
  it("allows alert detail for everyone and refuses unknown paths", () => {
    for (const role of ROLES) expect(canOpen(role, "/dasbor/peringatan/a0000000-0000-4000-8000-000000000001")).toBe(true);
    expect(canOpen("manager", "/dasbor/tidak-ada")).toBe(false);
    expect(canOpen("manager", "/beranda")).toBe(false);
  });

  it("/sensus is the field officer's Beranda only", () => {
    expect(canOpen("field_officer", "/sensus")).toBe(true);
    expect(canOpen("manager", "/sensus")).toBe(false);
    expect(canOpen("manager", "/sensus/isi")).toBe(true);
  });

  it("marks the longest matching nav item as current", () => {
    const items = sideNavFor("manager");
    expect(activeHref(items, "/dasbor")).toBe("/dasbor");
    expect(activeHref(items, "/dasbor/peringatan/x")).toBe("/dasbor/peringatan");
  });
});

describe("W09 routes", () => {
  it("close screen: office roles only; Catat hasil cek: every role", () => {
    for (const role of ROLES) {
      expect(canOpen(role, "/dasbor/peringatan/abc/tutup")).toBe(role !== "field_officer");
      expect(canOpen(role, "/dasbor/catat")).toBe(true);
    }
  });
});
