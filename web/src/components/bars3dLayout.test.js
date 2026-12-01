import { describe, expect, it } from "vitest";
import { buildBars, pickBar, project, visibleFaces } from "./bars3dLayout";

const row = (symbol, sector, confidence) => ({ symbol, sector, confidence });

describe("bars3dLayout", () => {
  it("makes one zone per sector family, one bar per row, height proportional to confidence", () => {
    const { bars, zones, skipped } = buildBars([row("A", "Santé / X", 100), row("B", "Santé / Y", 50), row("C", "Énergie", 0), row("D", "Énergie", null)]);
    expect(skipped).toBe(1);
    expect(zones.map((z) => z.family)).toEqual(["Énergie", "Santé"]);
    expect(bars).toHaveLength(3);
    const h = (s) => {
      const b = bars.find((x) => x.row.symbol === s);
      return b.y1 - b.y0;
    };
    expect(h("A")).toBeCloseTo(2);
    expect(h("B")).toBeCloseTo(1);
    expect(h("C")).toBeGreaterThan(0);
    for (const b of bars) {
      const z = zones.find((zone) => zone.family === b.family);
      expect(b.cx).toBeGreaterThan(z.x0);
      expect(b.cx).toBeLessThan(z.x1);
    }
  });

  it("shows at most 3 faces of a column and picks the bar under the cursor", () => {
    const view = { yaw: -0.7, pitch: 0.55 };
    const { bars } = buildBars([row("A", "S", 80), row("B", "T", 20)]);
    for (const b of bars) {
      const n = visibleFaces(b, view, 900, 520).length;
      expect(n).toBeGreaterThanOrEqual(2);
      expect(n).toBeLessThanOrEqual(3);
    }
    const top = project({ x: bars[0].cx, y: bars[0].y1, z: bars[0].cz }, view, 900, 520);
    expect(pickBar(bars, view, 900, 520, top.sx, top.sy)?.row.symbol).toBe(bars[0].row.symbol);
    expect(pickBar(bars, view, 900, 520, 2, 2)).toBeNull();
  });
});
