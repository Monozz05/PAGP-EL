import { describe, expect, it } from "vitest";
import { DEFAULTS, pixelRatioFor, sanitize } from "./preferences";
import type { LibraryItem } from "./shell/app-api";
import { claimTone, pairing } from "./shell/evidence";
import { fmt, stateTone } from "./shell/format";
import { href, parseWorkspace } from "./shell/router";

describe("shell routing", () => {
  it("keeps legacy workspace URLs valid and defaults to the overview", () => {
    expect(parseWorkspace("")).toBe("overview");
    expect(parseWorkspace("?workspace=static")).toBe("scene");
    expect(parseWorkspace("?workspace=dynamic")).toBe("dynamic");
    expect(parseWorkspace("?workspace=analytics")).toBe("results");
    expect(parseWorkspace("?workspace=validation")).toBe("validation");
    expect(parseWorkspace("?workspace=../../etc")).toBe("overview");
  });
  it("builds deep links without empty parameters", () => {
    expect(href("overview")).toBe("/");
    expect(href("research", { run: "r1", reference: null, frame: 0 })).toBe("/?workspace=research&run=r1&frame=0");
    expect(href("coverage", { map: "" })).toBe("/?workspace=coverage");
  });
});

describe("preferences", () => {
  it("rejects unknown or malformed stored values", () => {
    expect(sanitize(null)).toEqual(DEFAULTS);
    const p = sanitize({ quality: "Insane", playbackSpeed: 3, pixelRatioCap: "1.25", shadows: "yes", entityLabels: false });
    expect(p.quality).toBe("Balanced");
    expect(p.playbackSpeed).toBe(1);
    expect(p.pixelRatioCap).toBe("1.25");
    expect(p.shadows).toBe(true);
    expect(p.entityLabels).toBe(false);
  });
  it("caps the device-pixel ratio without raising a preset", () => {
    expect(pixelRatioFor("Ultra", { ...DEFAULTS, pixelRatioCap: "preset" })).toBe(2);
    expect(pixelRatioFor("Ultra", { ...DEFAULTS, pixelRatioCap: "1.25" })).toBe(1.25);
    expect(pixelRatioFor("Performance", { ...DEFAULTS, pixelRatioCap: "1.5" })).toBe(1);
  });
});

describe("evidence semantics", () => {
  it("maps claim statuses to tones by their leading verdict", () => {
    expect(claimTone("Supported (tested population)")).toBe("ok");
    expect(claimTone("Supported (microbenchmark only)")).toBe("warn");
    expect(claimTone("Supported in the tested controlled families; conditional in urban")).toBe("warn");
    expect(claimTone("Not supported")).toBe("bad");
    expect(claimTone("Contradicted (by design)")).toBe("bad");
    expect(claimTone("Not evaluated")).toBe("neutral");
  });
  const run = (id: string, method: string, extra: Partial<LibraryItem> = {}): LibraryItem => ({
    id, kind: "research", state: "completed", stage: null, created_at: null, updated_at: null, name: null, scenario_id: null,
    scene_id: null, scene_label: null, method, backend: "CPU", frames: 5, expected_frames: 5, receivers: 1, source_kind: null,
    error: null, scenario_sha256: "s", ...extra,
  });
  it("defaults to strict FULL pairing and labels incomplete-method references", () => {
    expect(pairing(run("a", "REFIT"), run("b", "FULL"))).toMatchObject({ ok: true, kind: "Strict FULL pairing" });
    expect(pairing(run("a", "DISCOVER"), run("b", "REFIT"))).toMatchObject({ ok: true, kind: "Labelled difference" });
    expect(pairing(run("a", "ADAPT"), run("b", "ROUND_ROBIN"))).toMatchObject({ ok: true, kind: "Labelled difference" });
    expect(pairing(run("a", "REFIT"), run("b", "DISCOVER")).ok).toBe(false);
    expect(pairing(run("a", "REFIT"), run("b", "FULL", { scenario_sha256: "other" })).ok).toBe(false);
    expect(pairing(run("a", "REFIT"), run("b", "FULL", { state: "cancelled" })).ok).toBe(false);
    expect(pairing(run("a", "REFIT"), run("b", "REFIT", { backend: "CUDA" }))).toMatchObject({ ok: false, kind: "Backend pair" });
  });
  it("never formats missing values as numbers", () => {
    expect(fmt.num(null)).toBe("Unavailable");
    expect(fmt.num(Number.NaN)).toBe("Unavailable");
    expect(fmt.num(1.234, 1)).toBe("1.2");
    expect(stateTone("invalid-artifact")).toBe("bad");
    expect(stateTone("stopped-on-failure")).toBe("warn");
  });
});
