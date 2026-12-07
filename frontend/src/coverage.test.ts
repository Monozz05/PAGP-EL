import { describe, it, expect } from "vitest";
import { cellAt, palette, values, type Config, type Loaded } from "./coverage";
describe("coverage scientific display", () => {
  it("maps asymmetric ENU cells without mirroring", () => {
    const c = { size_m: [21, 13], cell_size_m: 2, center_m: [7, -3] } as Config;
    expect(cellAt(c, -3, -9)).toBe(0);
    expect(cellAt(c, 17, 3)).toBe(76);
    expect(cellAt(c, 18, 4)).toBeNull();
  });
  it("aggregates linear power and preserves undefined logs", () => {
    const m = {
      mask: new Uint8Array([3, 3]),
      gain: new Float32Array([1e-6, 0, 2e-6, 0]),
      result: {
        shape: [2, 1, 2],
        config: { transmitters: [{ power_dbm: 30 }, { power_dbm: 30 }] },
      },
    } as Loaded;
    expect(values(m, "total", 0)[0]).toBeCloseTo(10 * Math.log10(0.003));
    expect(values(m, "assignment", 0)[0]).toBe(1);
    expect(Number.isFinite(values(m, "rss", 0)[1])).toBe(false);
  });
  it("uses bounded sequential endpoints", () => {
    expect(palette(-5)).toEqual(palette(0));
    expect(palette(5)).toEqual(palette(1));
    expect(palette(0)).not.toEqual(palette(1));
    expect(palette(NaN)).toEqual(palette(0));
  });
});
