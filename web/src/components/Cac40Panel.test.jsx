import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import Cac40Panel from "./Cac40Panel";

const row = (symbol, name, decision_type, confidence, pattern_type = "Breakout") => ({
  symbol,
  name,
  sector: "S",
  close: 10,
  week_change_pct: 1,
  decision_type,
  confidence,
  pattern_type,
});

const query = {
  data: {
    created_at: "2026-11-28T10:00:00Z",
    data: {
      cac40: [row("A", "Alpha", "Achat", 60), row("B", "Beta", "Alléger", 90, "Double Top"), row("C", "Gamma", "Achat", 80)],
    },
  },
};

const names = () => screen.getAllByRole("row").map((r) => r.textContent).filter((t) => /Alpha|Beta|Gamma/.test(t));

describe("Cac40Panel", () => {
  it("groups by decision and sorts by confidence descending by default", () => {
    render(<Cac40Panel query={query} />);
    expect(screen.getByRole("button", { name: /Achat \(2\)/ })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Alléger \(1\)/ })).toBeInTheDocument();
    expect(names()[0]).toContain("Gamma");
  });

  it("sorts by name when the header is clicked", () => {
    render(<Cac40Panel query={query} />);
    fireEvent.click(screen.getByRole("button", { name: /^Valeur/ }));
    expect(names()[0]).toContain("Alpha");
  });

  it("filters by minimum confidence and collapses a group", () => {
    render(<Cac40Panel query={query} />);
    fireEvent.change(screen.getByLabelText(/Confiance min/), { target: { value: "75" } });
    expect(screen.queryByText("Alpha")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Achat \(1\)/ }));
    expect(screen.queryByText("Gamma")).not.toBeInTheDocument();
    expect(within(screen.getByRole("table")).getByText("Beta")).toBeInTheDocument();
  });
});

describe("Cac40Panel 3D toggle", () => {
  it("switches to the 3D view and back to the table", () => {
    HTMLCanvasElement.prototype.getContext = () => null;
    render(<Cac40Panel query={query} />);
    fireEvent.click(screen.getByRole("button", { name: "3D" }));
    expect(screen.getByRole("img", { name: /Barres 3D/ })).toBeInTheDocument();
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Tableau" }));
    expect(screen.getByRole("table")).toBeInTheDocument();
  });
});

describe("Cac40Panel display modes", () => {
  it("shows the decision summary, confidence legend and a sector dot", () => {
    render(<Cac40Panel query={query} />);
    const summary = screen.getByRole("group", { name: /Synthèse/ });
    expect(within(summary).getByText(/Achat/)).toBeInTheDocument();
    expect(screen.getByLabelText("Légende de la confiance")).toHaveTextContent("≥ 75 %");
  });

  it("switches to the sector heatmap", () => {
    render(<Cac40Panel query={query} />);
    fireEvent.click(screen.getByRole("button", { name: "Carte" }));
    expect(screen.getByRole("region", { name: "S" })).toHaveTextContent("Alpha");
    expect(screen.getByText(/Tuiles de taille égale/)).toBeInTheDocument();
  });
});
