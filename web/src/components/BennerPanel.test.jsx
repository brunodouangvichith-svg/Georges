import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import BennerPanel from "./BennerPanel";

const cycle = {
  year: 2026,
  phase: "vente",
  phase_label: "Années fastes, prix hauts : année de vente",
  is_panic_year: false,
  next_buy_year: 2032,
  next_sell_year: 2034,
  next_panic_year: 2035,
  panic_years: [2019, 2035],
  sell_years: [2016, 2026, 2034],
  buy_years: [2012, 2023, 2032],
  disclaimer: "Repère historique.",
};

describe("BennerPanel", () => {
  it("shows the current phase, the next pivot years and the chart", () => {
    render(<BennerPanel query={{ data: cycle }} />);
    expect(screen.getByText(/2026 — Années fastes/)).toBeInTheDocument();
    expect(screen.getByText(/achat : 2032 · vente : 2034 · panique : 2035/)).toBeInTheDocument();
    expect(screen.getByLabelText(/Cycle de Benner de 2012 à 2032/)).toBeInTheDocument();
    expect(screen.getByText(/Repère historique\./)).toBeInTheDocument();
  });

  it("shows an error message when the cycle cannot be loaded", () => {
    render(<BennerPanel query={{ isError: true }} />);
    expect(screen.getByText(/impossible de charger le cycle/i)).toBeInTheDocument();
  });
});
