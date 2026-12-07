import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import Ajv2020 from "ajv/dist/2020";
import { renderToStaticMarkup } from "react-dom/server";
import { createElement } from "react";
import { GpuInspector, TimingChart } from "./GpuProfiler";
import { validateResearchFrame } from "./research-api";
import schema from "./generated/BenchmarkLibrary.schema.json";
const folder =
  "../data/research-runs/p6-p5-urban-multi-adapt-cuda-r0-20261206T195654Z";
const run = JSON.parse(readFileSync(folder + "/run.json", "utf8"));
const frame = () =>
  JSON.parse(readFileSync(folder + "/frames/00003.json", "utf8"));
describe("recorded custom CUDA evidence", () => {
  it("validates actual hybrid provenance and rejects false backend identity", () => {
    expect(validateResearchFrame(frame(), run).execution?.actual).toBe(
      "CUDA_HYBRID",
    );
    const bad = frame();
    bad.execution.requested = "CPU";
    expect(() => validateResearchFrame(bad, run)).toThrow(/backend identity/);
  });
  it("renders genuine launch and timer diagnostics without invented sensors", () => {
    const html = renderToStaticMarkup(
      createElement(GpuInspector, {
        execution: frame().execution,
        full: false,
      }),
    );
    expect(html).toContain("visibility_pairs");
    expect(html).toContain("128 threads");
    expect(html).toContain("Nested timings");
    const old = renderToStaticMarkup(
      createElement(GpuInspector, { execution: null, full: false }),
    );
    expect(old).toContain("not recorded");
  });
  it("validates recorded benchmark data and charts zero mismatches on a linear axis", () => {
    const report = JSON.parse(
      readFileSync(
        "../docs/phase6/kernels-20261206T195849Z/dashboard.json",
        "utf8",
      ),
    );
    const valid = new Ajv2020({ strict: false }).compile(schema);
    expect(valid({ reports: [report] })).toBe(true);
    const html = renderToStaticMarkup(
      createElement(TimingChart, { points: report.points, kind: "total" }),
    );
    expect(html).toContain("linear axis");
    expect(html).toContain("mismatches 0");
    report.points[0].cuda_ms = -1;
    expect(valid({ reports: [report] })).toBe(false);
  });
});
