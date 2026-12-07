import { describe, it, expect } from "vitest";
import { readFileSync } from "node:fs";
import path from "node:path";
import { riskColor, riskLabel } from "./adaptive";
import { validateResearchFrame } from "./research-api";
const root = path.resolve(
  "../data/research-runs/p5-p5-urban-multi-adapt-b6-r0-20261206T190810Z",
);
const run = JSON.parse(readFileSync(path.join(root, "run.json"), "utf8"));
const data = () =>
  JSON.parse(readFileSync(path.join(root, "frames/00001.json"), "utf8"));
describe("genuine adaptive recording", () => {
  it("retains measured risk, allocations and independent coefficient provenance", () => {
    const f = validateResearchFrame(data(), run);
    expect(f.scheduler?.used_budget).toBe(6);
    expect(f.scheduler?.receivers).toHaveLength(3);
    expect(
      f.path_audits.every((a) => a.coefficient_source === "numpy_physics"),
    ).toBe(true);
  });
  it("rejects false accounting and missing scheduler metadata", () => {
    const f = data();
    f.scheduler.used_budget = 7;
    expect(() => validateResearchFrame(f, run)).toThrow(/accounting/);
    const g = data();
    g.scheduler = null;
    expect(() => validateResearchFrame(g, run)).toThrow(/metadata/);
  });
  it("rejects nonfinite risk and allocations assigned to an unknown receiver", () => {
    const f = data();
    f.scheduler.receivers[0].score = NaN;
    expect(() => validateResearchFrame(f, run)).toThrow(/contract/);
    const g = data();
    g.scheduler.receivers[0].receiver_id = "unknown";
    expect(() => validateResearchFrame(g, run)).toThrow(/receiver/);
  });
  it("keeps unavailable, low, moderate and high risk visually and textually distinct", () => {
    expect(new Set([null, 0, 0.3, 0.8].map(riskColor)).size).toBe(4);
    expect(riskLabel(null)).toContain("Unavailable");
    expect(riskLabel(0.8)).toBe("High heuristic risk");
  });
});
