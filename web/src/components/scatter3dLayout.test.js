import { describe, expect, it } from "vitest";
import { buildPoints, pickPoint, project } from "./scatter3dLayout";

const row = (symbol, sector, confidence, week_change_pct) => ({ symbol, sector, confidence, week_change_pct });

describe("scatter3dLayout", () => {
  it("normalises axes to [-1, 1] and skips rows lacking data", () => {
    const { points, skipped, families } = buildPoints([row("A", "Santé / X", 100, 4), row("B", "Énergie", 0, -4), row("C", "Énergie", null, 1), row("D", "Énergie", 50, undefined)]);
    expect(skipped).toBe(2);
    expect(families).toEqual(["Énergie", "Santé"]);
    const a = points.find((p) => p.row.symbol === "A");
    const b = points.find((p) => p.row.symbol === "B");
    expect([a.x, a.y, a.z]).toEqual([1, 1, 1]);
    expect([b.x, b.y, b.z]).toEqual([-1, -1, -1]);
  });

  it("projects the origin to the canvas centre and picks the nearest point", () => {
    const view = { yaw: 0, pitch: 0 };
    const c = project({ x: 0, y: 0, z: 0 }, view, 900, 520);
    expect(c.sx).toBeCloseTo(450);
    expect(c.sy).toBeCloseTo(260);
    const { points } = buildPoints([row("A", "S", 50, 0), row("B", "S", 100, 4)]);
    expect(pickPoint(points, view, 900, 520, 450, 260)?.row.symbol).toBe("A");
    expect(pickPoint(points, view, 900, 520, 5, 5)).toBeNull();
  });
});
