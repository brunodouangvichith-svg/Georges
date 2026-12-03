import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { LevelsGauge, Sparkline } from "./TradeMiniCharts";

describe("TradeMiniCharts", () => {
  it("draws a sparkline and spells out the change for screen readers", () => {
    const { container } = render(<Sparkline values={[10, 11, 12]} />);
    expect(container.querySelector("polyline")).not.toBeNull();
    expect(screen.getByText(/20,0 % sur 3 séances/)).toBeInTheDocument();
  });

  it("shows a dash when there is not enough data", () => {
    render(<Sparkline values={[10]} />);
    expect(screen.getByText("—")).toBeInTheDocument();
  });

  it("describes stop, target, entry and risk/reward", () => {
    render(<LevelsGauge stop={90} entry={100} target={130} close={105} />);
    expect(screen.getByText(/Stop 90,00 €, objectif 130,00 €, entrée 100,00 €, cours 105,00 €/)).toBeInTheDocument();
    expect(screen.getByText(/R\/R 3,0/)).toBeInTheDocument();
  });

  it("shows a dash without stop or target", () => {
    render(<LevelsGauge stop={null} target={null} close={5} />);
    expect(screen.getByText("—")).toBeInTheDocument();
  });
});
