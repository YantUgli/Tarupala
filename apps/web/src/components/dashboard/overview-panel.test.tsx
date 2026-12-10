import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { makeQueryClient } from "@/components/providers";
import { contract, mockSession } from "@/mocks/handlers";
import { OverviewPanel } from "./overview-panel";

// OverviewDemo comes from the contract through the MSW node server (vitest.setup.ts).
const demo = contract.examples.OverviewDemo as { cooperative: { id: string } };

describe("OverviewPanel with OverviewDemo via MSW", () => {
  it("shows 10,3 and labels S2–S4 (not S1) as simulated", async () => {
    mockSession.set("manager");
    render(
      <QueryClientProvider client={makeQueryClient()}>
        <OverviewPanel cooperativeId={demo.cooperative.id} />
      </QueryClientProvider>,
    );

    expect(await screen.findByTestId("avg-per-trap")).toHaveTextContent("10,3");
    expect(screen.getByText(/batas 10$/)).toBeInTheDocument();
    expect(screen.getByText(/14–20 Des 2026/)).toBeInTheDocument();

    for (const code of ["S2", "S3", "S4"]) {
      expect(within(screen.getByTestId(`point-${code}`)).getByText("simulasi")).toBeInTheDocument();
    }
    expect(within(screen.getByTestId("point-S1")).queryByText("simulasi")).toBeNull();
    expect(within(screen.getByTestId("point-S1")).getByText("13 ekor")).toBeInTheDocument();
    expect(within(screen.getByTestId("point-S2")).getByText("9 ekor")).toBeInTheDocument();
    expect(within(screen.getByTestId("point-S3")).getByText("10 ekor")).toBeInTheDocument();
  });
});
