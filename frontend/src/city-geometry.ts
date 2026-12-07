import { BufferGeometry, Color, Float32BufferAttribute } from "three";
import type { UrbanScene, Mesh } from "./generated/UrbanScene";
import type { StaticResult } from "./generated/StaticResult";
import { enuToRender } from "./coordinates";

export type ViewScene = Pick<
  UrbanScene,
  "scene" | "objects" | "extent_m" | "statistics"
>;
export type PathFrame = Pick<StaticResult, "frame">;

export type VisualMode = "Architectural" | "Scientific" | "Materials";
export type PathColor = "Kind" | "Gain" | "Delay";
export type PathKind = "All" | "LOS" | "Reflected";
export type Path = StaticResult["frame"]["paths"][number];
export type Layers = {
  buildings: boolean;
  roads: boolean;
  entities: boolean;
  paths: boolean;
  reflections: boolean;
  labels: boolean;
  solver: boolean;
  decoration: boolean;
};
export const defaultLayers: Layers = {
  buildings: true,
  roads: true,
  entities: true,
  paths: true,
  reflections: true,
  labels: true,
  solver: false,
  decoration: true,
};
export const layerNames: Record<keyof Layers, string> = {
  buildings: "Buildings",
  roads: "Roads & ground",
  entities: "Transmitters & receivers",
  paths: "Propagation paths",
  reflections: "Reflection points",
  labels: "Selected labels",
  solver: "Solver mesh edges",
  decoration: "Visual details & pavements",
};

export function meshGeometry(mesh: Mesh) {
  const geometry = new BufferGeometry();
  geometry.setAttribute(
    "position",
    new Float32BufferAttribute(mesh.vertices_m.flatMap(enuToRender), 3),
  );
  geometry.setIndex(mesh.triangles.flat());
  geometry.computeVertexNormals();
  geometry.computeBoundingSphere();
  return geometry;
}

// Unioned junction faces can belong to several source ways. Inspect the nearest
// original centreline at the picked point instead of attributing every road to the first way.
export function nearestRoad(scene: ViewScene, point: readonly number[]) {
  let best: string | null = null,
    distance = Infinity;
  for (const road of scene.objects.filter((o) => o.category === "road")) {
    const line = road.rings_m[0];
    for (let i = 1; i < line.length; i++) {
      const a = line[i - 1],
        b = line[i],
        dx = b[0] - a[0],
        dy = b[1] - a[1];
      const t = Math.max(
        0,
        Math.min(
          1,
          ((point[0] - a[0]) * dx + (point[1] - a[1]) * dy) /
            (dx * dx + dy * dy || 1),
        ),
      );
      const d = Math.hypot(point[0] - a[0] - t * dx, point[1] - a[1] - t * dy);
      if (d < distance) {
        distance = d;
        best = road.id;
      }
    }
  }
  return best;
}

export function batches(scene: ViewScene, mode: VisualMode) {
  const groups = new Map<
    string,
    { positions: number[]; colors: number[]; ids: string[]; category: string }
  >();
  for (const mesh of scene.scene.meshes) {
    const category = mesh.id.startsWith("osm-")
      ? "building"
      : mesh.id.startsWith("roads-")
        ? "road"
        : mesh.id.startsWith("pavements-")
          ? "pavement"
          : "ground";
    const origin = mesh.vertices_m[0];
    const chunk =
      scene.statistics.dimensions_m[0] > 600 && category === "building"
        ? `:${Math.floor(origin[0] / 160)}:${Math.floor(origin[1] / 160)}`
        : "";
    const key = category + ":" + mesh.material_id + chunk;
    if (!groups.has(key))
      groups.set(key, { positions: [], colors: [], ids: [], category });
    const group = groups.get(key)!;
    const material = scene.scene.materials.find(
      (m) => m.id === mesh.material_id,
    )!;
    const color = new Color(
      mode === "Materials"
        ? ({ concrete: "#63c9ce", brick: "#e29b74", ground: "#708957" }[
            material.id
          ] ?? material.color)
        : mode === "Scientific" && category === "building"
          ? "#88b5c4"
          : material.color,
    );
    const variation =
      category === "building"
        ? 0.88 + (Number(mesh.id.split("-")[2]) % 13) / 65
        : 1;
    for (const face of mesh.triangles) {
      const vs = face.map((i) => mesh.vertices_m[i]);
      const roof =
        vs.every((v) => Math.abs(v[2] - vs[0][2]) < 1e-5) && vs[0][2] > 1;
      const faceColor = color
        .clone()
        .multiplyScalar(variation * (roof ? 1.15 : 1));
      for (const v of vs) {
        group.positions.push(...enuToRender(v));
        group.colors.push(faceColor.r, faceColor.g, faceColor.b);
      }
      group.ids.push(mesh.id);
    }
  }
  return [...groups.entries()].map(([id, group]) => {
    const geometry = new BufferGeometry();
    geometry.setAttribute(
      "position",
      new Float32BufferAttribute(group.positions, 3),
    );
    geometry.setAttribute("color", new Float32BufferAttribute(group.colors, 3));
    geometry.computeVertexNormals();
    geometry.computeBoundingSphere();
    return { id, geometry, ids: group.ids, category: group.category };
  });
}

export function windowGeometry(scene: ViewScene) {
  const positions: number[] = [];
  for (const b of scene.objects.filter((o) => o.category === "building")) {
    for (const [ringIndex, ring] of b.rings_m.entries()) {
      const area = ring
        .slice(1)
        .reduce((sum, p, i) => sum + ring[i][0] * p[1] - p[0] * ring[i][1], 0);
      const outward = (area >= 0 ? 1 : -1) * (ringIndex === 0 ? 1 : -1);
      for (let i = 1; i < ring.length; i++) {
        const [ax, ay, base] = ring[i - 1],
          [bx, by] = ring[i];
        const length = Math.hypot(bx - ax, by - ay);
        if (length < 3) continue;
        const dx = (bx - ax) / length,
          dy = (by - ay) / length;
        const normal = [0.035 * dy * outward, -0.035 * dx * outward];
        for (let h = base + 2; h < (b.height_m ?? 0) - 0.7; h += 3.2) {
          for (let along = 2; along < length - 1.3; along += 4) {
            const points = [
              [along - 0.65, h - 0.65],
              [along + 0.65, h - 0.65],
              [along + 0.65, h + 0.65],
              [along - 0.65, h + 0.65],
            ].map(([t, z]) =>
              enuToRender([
                ax + dx * t + normal[0],
                ay + dy * t + normal[1],
                z,
              ]),
            );
            for (const v of [0, 1, 2, 0, 2, 3]) positions.push(...points[v]);
          }
        }
      }
    }
  }
  const geometry = new BufferGeometry();
  geometry.setAttribute("position", new Float32BufferAttribute(positions, 3));
  geometry.computeVertexNormals();
  geometry.computeBoundingSphere();
  return geometry;
}

export function facadeChunks(scene: ViewScene, size = 160) {
  const groups = new Map<string, ViewScene["objects"]>();
  for (const object of scene.objects.filter((o) => o.category === "building")) {
    const key = `${Math.floor(object.center_m[0] / size)}:${Math.floor(object.center_m[1] / size)}`;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key)!.push(object);
  }
  return [...groups].map(([id, objects]) => ({
    id,
    geometry: windowGeometry({ ...scene, objects }),
    center: enuToRender([
      (Number(id.split(":")[0]) + 0.5) * size,
      (Number(id.split(":")[1]) + 0.5) * size,
      0,
    ]),
  }));
}

export function roadMarkings(scene: ViewScene) {
  const points: number[] = [];
  for (const road of scene.objects.filter(
    (o) => o.category === "road" && (o.width_m ?? 0) >= 5,
  )) {
    const line = road.rings_m[0];
    for (let i = 1; i < line.length; i++) {
      const a = line[i - 1],
        b = line[i],
        length = Math.hypot(b[0] - a[0], b[1] - a[1]);
      for (let d = 1; d < length - 1; d += 6)
        for (const t of [d, Math.min(d + 2.5, length - 1)])
          points.push(
            ...enuToRender([
              a[0] + ((b[0] - a[0]) * t) / length,
              a[1] + ((b[1] - a[1]) * t) / length,
              0.045,
            ]),
          );
    }
  }
  const geometry = new BufferGeometry();
  geometry.setAttribute("position", new Float32BufferAttribute(points, 3));
  geometry.computeBoundingSphere();
  return geometry;
}

export function visiblePaths(
  result: PathFrame | null,
  receiver: string,
  kind: PathKind,
) {
  return (
    result?.frame.paths.filter(
      (p) =>
        (receiver === "all" || p.receiver_id === receiver) &&
        (kind === "All" || p.kind === (kind === "LOS" ? "los" : "specular")),
    ) ?? []
  );
}

export function pathColor(path: Path, mode: PathColor, paths: Path[]) {
  if (mode === "Kind") return path.kind === "los" ? "#5ff0d0" : "#ffbd70";
  const value = (p: Path) =>
    mode === "Delay"
      ? p.delay_s
      : 20 *
        Math.log10(
          Math.max(1e-30, Math.hypot(p.coefficient_real, p.coefficient_imag)),
        );
  const values = paths.map(value),
    min = Math.min(...values),
    max = Math.max(...values);
  const t = max > min ? (value(path) - min) / (max - min) : 0.5;
  return new Color("#407ee8").lerp(new Color("#ffc273"), t).getStyle();
}
