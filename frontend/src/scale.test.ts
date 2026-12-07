import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { batches, facadeChunks } from "./city-geometry";
import { validateScene } from "./city-api";
import { enuToRender } from "./coordinates";

const scene = validateScene(
  JSON.parse(
    readFileSync(
      "../data/scenes/bengaluru-indiranagar-1200/scene.json",
      "utf8",
    ),
  ),
);

describe("actual B2 spatial rendering", () => {
  it("batches all physical faces without losing stable selection identities", () => {
    const groups = batches(scene, "Architectural");
    expect(groups.length).toBeGreaterThan(20);
    expect(groups.length).toBeLessThan(200);
    expect(groups.reduce((n, g) => n + g.ids.length, 0)).toBe(41406 + 13676);
    for (const mesh of scene.scene.meshes.filter((m) =>
      m.id.startsWith("osm-"),
    )) {
      const group = groups.find((g) => g.ids.includes(mesh.id))!;
      expect(group).toBeDefined();
      const offset = group.ids.indexOf(mesh.id) * 9;
      const expected = enuToRender(mesh.vertices_m[mesh.triangles[0][0]]);
      expected.forEach((v, i) =>
        expect(group.geometry.getAttribute("position").array[offset + i]).toBe(
          Math.fround(v),
        ),
      );
    }
    groups.forEach((g) => g.geometry.dispose());
  });
  it("visual modes preserve exact triangles and physical geometry", () => {
    const before = JSON.stringify(scene.scene);
    const a = batches(scene, "Scientific"),
      b = batches(scene, "Materials");
    expect(a.map((g) => g.ids)).toEqual(b.map((g) => g.ids));
    a.forEach((g, i) =>
      expect(g.geometry.getAttribute("position").array).toEqual(
        b[i].geometry.getAttribute("position").array,
      ),
    );
    expect(JSON.stringify(scene.scene)).toBe(before);
    [...a, ...b].forEach((g) => g.geometry.dispose());
  });
  it("facade LOD has finite bounded chunks and is purely decorative", () => {
    const before = JSON.stringify(scene.scene);
    const chunks = facadeChunks(scene);
    expect(chunks.length).toBeGreaterThan(20);
    expect(chunks.length).toBeLessThan(100);
    expect(chunks.every((c) => c.center.every(Number.isFinite))).toBe(true);
    expect(JSON.stringify(scene.scene)).toBe(before);
    chunks.forEach((c) => c.geometry.dispose());
  });
});
