import { describe, it, expect } from "vitest";
import { readFileSync, readdirSync } from "node:fs";
import path from "node:path";
import { validateResearchFrame, auditColor } from "./research-api";
import type { ResearchRun } from "./generated/ResearchRun";
const root = path.resolve("../data/research-runs");
const id = readdirSync(root)
  .filter((n) => n.startsWith("p3-stationary-free-refit-k4-"))
  .sort()
  .at(-1)!;
const run = JSON.parse(
  readFileSync(path.join(root, id, "run.json"), "utf8"),
) as ResearchRun;
const data = () =>
  JSON.parse(readFileSync(path.join(root, id, "frames/00001.json"), "utf8"));
describe("genuine recorded research contracts", () => {
  it("accepts independent physics and assigns provenance colours", () => {
    const f = validateResearchFrame(data(), run);
    expect(f.path_audits[0].coefficient_source).toBe("numpy_physics");
    expect(auditColor(f.path_audits[0], "Provenance")).toBe("#70efb5");
  });
  it("rejects mismatched recording identity", () => {
    const f = data();
    f.frame.run_id = "other";
    expect(() => validateResearchFrame(f, run)).toThrow(/identity/);
  });
  it("rejects unvalidated reuse and false accounting", () => {
    const f = data();
    f.path_audits[0].validation_status = "invalid";
    expect(() => validateResearchFrame(f, run)).toThrow(/Unvalidated/);
    const g = data();
    g.accounting.validated_reused_paths = 0;
    expect(() => validateResearchFrame(g, run)).toThrow(/accounting/);
  });
  it("rejects nonfinite coefficients", () => {
    const f = data();
    f.frame.paths[0].coefficient_real = NaN;
    expect(() => validateResearchFrame(f, run)).toThrow(/contract/);
  });
});

describe("genuine discovery contracts", () => {
  const identity =
    "p4-p4-reflection-entry-discover-filtered-r0-20261206T181430Z";
  const recording = JSON.parse(
    readFileSync(path.join(root, identity, "run.json"), "utf8"),
  ) as ResearchRun;
  const discovered = () =>
    JSON.parse(
      readFileSync(path.join(root, identity, "frames/00007.json"), "utf8"),
    );
  it("validates independent discovery and distinguishes its provenance", () => {
    const f = validateResearchFrame(discovered(), recording);
    const audit = f.path_audits.find(
      (a) => a.discovery?.discovery_type === "new_reflection",
    )!;
    expect(auditColor(audit, "Provenance")).toBe("#82aaff");
    expect(f.accounting.full_solver_calls).toBe(0);
    expect(f.discovery?.newly_discovered_reflections).toBe(1);
  });
  it("rejects false discovery accounting and absent version metadata", () => {
    const f = discovered();
    f.accounting.independently_discovered_paths = 0;
    expect(() => validateResearchFrame(f, recording)).toThrow(/accounting/);
    const g = discovered();
    g.discovery = null;
    expect(() => validateResearchFrame(g, recording)).toThrow(/metadata/);
  });
  it("rejects unvalidated discovered paths", () => {
    const f = discovered();
    f.path_audits.find(
      (a: { discovery?: { discovery_type: string } }) =>
        a.discovery?.discovery_type === "new_reflection",
    ).validation_status = "invalid";
    expect(() => validateResearchFrame(f, recording)).toThrow(/Unvalidated/);
  });
  it("distinguishes restored paths from continuing and fresh paths", () => {
    const folder =
      "p4-p3-los-obstruction-discover-filtered-r0-20261206T181430Z";
    const r = JSON.parse(
      readFileSync(path.join(root, folder, "run.json"), "utf8"),
    );
    const f = validateResearchFrame(
      JSON.parse(
        readFileSync(path.join(root, folder, "frames/00011.json"), "utf8"),
      ),
      r,
    );
    expect(auditColor(f.path_audits[0], "Provenance")).toBe("#e9a4ed");
    expect(f.path_audits[0].discovery?.discovery_type).toBe("restored");
  });
});
