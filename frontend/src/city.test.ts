import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { validateScene, validateResult } from "./city-api";
import {
  batches,
  meshGeometry,
  nearestRoad,
  pathColor,
  visiblePaths,
  windowGeometry,
} from "./city-geometry";
import { enuToRender } from "./coordinates";

const scene = validateScene(
  JSON.parse(
    readFileSync("../data/scenes/bengaluru-indiranagar-300/scene.json", "utf8"),
  ),
);
const result = validateResult(
  JSON.parse(readFileSync("../docs/phase1/urban-baseline-01.json", "utf8")),
  scene,
);

describe("canonical city and genuine recorded path data", () => {
  it("road picking resolves the nearest acquired centreline", () => {
    const roads = scene.objects.filter((o) => o.category === "road");
    const picked = nearestRoad(scene, roads[5].center_m);
    expect(roads.some((o) => o.id === picked)).toBe(true);
    expect(picked).not.toBe(roads[0].id);
  });
  it("validates source identities and rejects nonfinite, missing and unexpected properties", () => {
    expect(scene.statistics.buildings).toBe(197);
    const bad = structuredClone(scene);
    bad.scene.meshes[0].vertices_m[0][0] = Infinity;
    expect(() => validateScene(bad)).toThrow();
    expect(() => validateScene({ ...scene, unrecognized: 1 })).toThrow();
  });
  it("rejects stale result scene hashes, endpoints and synthetic purpose", () => {
    const bad = structuredClone(result);
    bad.frame.scene_sha256 = "a".repeat(64);
    expect(() => validateResult(bad, scene)).toThrow(/different scene/);
    const endpoint = structuredClone(result);
    endpoint.frame.paths[0].vertices_m[0][0] += 1;
    expect(() => validateResult(endpoint, scene)).toThrow(/geometry/);
    const fixture = structuredClone(result);
    fixture.frame.purpose = "compatibility_fixture";
    expect(() => validateResult(fixture, scene)).toThrow(/test fixture/);
  });
  it("batches exact ENU-derived triangles and retains per-face picking IDs", () => {
    const groups = batches(scene, "Architectural");
    expect(groups.length).toBeLessThan(8);
    expect(groups.reduce((n, g) => n + g.ids.length, 0)).toBe(
      scene.statistics.electromagnetic_triangles +
        scene.statistics.visual_triangles,
    );
    const building = scene.scene.meshes[0],
      batch = groups.find((g) => g.ids.includes(building.id))!;
    const offset = batch.ids.indexOf(building.id) * 9;
    const position = batch.geometry.getAttribute("position");
    building.triangles[0].forEach((index, vertex) => {
      enuToRender(building.vertices_m[index]).forEach((value, axis) =>
        expect(position.array[offset + vertex * 3 + axis]).toBeCloseTo(
          value,
          4,
        ),
      );
    });
    groups.forEach((g) => g.geometry.dispose());
  });
  it("all visual modes use identical geometry and decoration cannot alter the scene", () => {
    const before = JSON.stringify(scene),
      a = batches(scene, "Architectural"),
      b = batches(scene, "Materials");
    expect(
      a.map((g) => Array.from(g.geometry.getAttribute("position").array)),
    ).toEqual(
      b.map((g) => Array.from(g.geometry.getAttribute("position").array)),
    );
    const windows = windowGeometry(scene);
    expect(windows.getAttribute("position").count).toBeGreaterThan(0);
    expect(JSON.stringify(scene)).toBe(before);
    [...a, ...b].forEach((g) => g.geometry.dispose());
    windows.dispose();
  });
  it("individual inspection geometry preserves primitive indices", () => {
    const source = scene.scene.meshes[0],
      mesh = meshGeometry(source);
    expect(Array.from(mesh.index!.array)).toEqual(source.triangles.flat());
    mesh.dispose();
  });
  it("receiver and path-kind filters respect the stored solution", () => {
    expect(visiblePaths(result, "rx-01", "LOS")).toHaveLength(1);
    expect(visiblePaths(result, "rx-02", "LOS")).toHaveLength(0);
    expect(visiblePaths(result, "rx-02", "Reflected")).toHaveLength(1);
    expect(visiblePaths(null, "all", "All")).toHaveLength(0);
    expect(visiblePaths(result, "all", "All")).toHaveLength(
      result.frame.paths.length,
    );
  });
  it("path colors derive only from stored kind, complex gain or delay", () => {
    const paths = result.frame.paths;
    expect(
      pathColor(
        paths.find((p) => p.kind === "los")!,
        "Kind",
        paths,
      ),
    ).toBe("#5ff0d0");
    expect(
      pathColor(
        paths.find((p) => p.kind === "specular")!,
        "Kind",
        paths,
      ),
    ).toBe("#ffbd70");
    const sorted = [...paths].sort((a, b) => a.delay_s - b.delay_s);
    expect(pathColor(sorted[0], "Delay", paths)).not.toBe(
      pathColor(sorted.at(-1)!, "Delay", paths),
    );
  });
});
