import {
  BoxGeometry,
  BufferGeometry,
  CylinderGeometry,
  Matrix4,
  MeshStandardMaterial,
  Float32BufferAttribute,
} from "three";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";

export function vehicleParts(dimensions: readonly number[], model: string) {
  const [l, w, h] = dimensions;
  const parts = new Map<string, BufferGeometry[]>();
  function add(
    kind: string,
    geometry: BufferGeometry,
    x: number,
    y: number,
    z: number,
    rotation = 0,
  ) {
    geometry.applyMatrix4(new Matrix4().makeRotationX(rotation));
    geometry.translate(x, y, z);
    const list = parts.get(kind) ?? [];
    list.push(geometry);
    parts.set(kind, list);
  }
  function box(
    kind: string,
    size: [number, number, number],
    p: [number, number, number],
  ) {
    add(kind, new BoxGeometry(...size), ...p);
  }
  box("body", [l, h * 0.36, w * 0.95], [0, h * 0.37, 0]);
  if (model === "car") {
    // Sloped windshield/rear glass and a narrower roof make a recognizable sedan.
    const points = [
      [-0.32 * l, 0.55 * h, -0.44 * w],
      [0.29 * l, 0.55 * h, -0.44 * w],
      [0.14 * l, 0.96 * h, -0.37 * w],
      [-0.2 * l, 0.96 * h, -0.37 * w],
      [-0.32 * l, 0.55 * h, 0.44 * w],
      [0.29 * l, 0.55 * h, 0.44 * w],
      [0.14 * l, 0.96 * h, 0.37 * w],
      [-0.2 * l, 0.96 * h, 0.37 * w],
    ];
    const glass = new BufferGeometry();
    glass.setAttribute(
      "position",
      new Float32BufferAttribute(points.flat(), 3),
    );
    glass.setIndex([
      0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 1, 2, 6, 1, 6, 5, 0, 4, 7, 0, 7, 3, 3,
      7, 6, 3, 6, 2, 0, 1, 5, 0, 5, 4,
    ]);
    const flat = glass.toNonIndexed();
    glass.dispose();
    flat.computeVertexNormals();
    add("glass", flat, 0, 0, 0);
    box("body", [0.36 * l, 0.06 * h, 0.77 * w], [-0.03 * l, 0.98 * h, 0]);
    box("body", [0.025 * l, 0.38 * h, 0.89 * w], [-0.035 * l, 0.74 * h, 0]);
  } else {
    box(
      "body",
      [l * (model === "bus" ? 0.92 : 0.7), h * 0.49, w * 0.87],
      [-l * 0.05, h * 0.72, 0],
    );
    box(
      "glass",
      [l * (model === "bus" ? 0.86 : 0.64), h * 0.3, w * 0.88],
      [-l * 0.05, h * 0.76, 0],
    );
    box(
      "body",
      [l * (model === "bus" ? 0.94 : 0.72), h * 0.06, w * 0.9],
      [-l * 0.05, h * 0.99, 0],
    );
  }
  // Pillars retain separate window openings, and front/rear lamp colors fix orientation.
  for (const x of model === "car"
    ? []
    : model === "bus"
      ? [-0.35, -0.18, 0, 0.18, 0.35]
      : [-0.27, 0.02, 0.22])
    box("body", [l * 0.025, h * 0.37, w * 0.91], [l * x, h * 0.76, 0]);
  const radius = Math.min(0.43, h * 0.2);
  for (const x of [-l * 0.32, l * 0.32])
    for (const z of [-w * 0.48, w * 0.48]) {
      add(
        "tire",
        new CylinderGeometry(radius, radius, 0.2, 12),
        x,
        radius,
        z,
        Math.PI / 2,
      );
      add(
        "metal",
        new CylinderGeometry(radius * 0.5, radius * 0.5, 0.215, 10),
        x,
        radius,
        z,
        Math.PI / 2,
      );
    }
  for (const z of [-w * 0.32, w * 0.32]) {
    box("lamp", [0.045, h * 0.12, w * 0.2], [l / 2 + 0.01, h * 0.46, z]);
    box("rear", [0.045, h * 0.12, w * 0.18], [-l / 2 - 0.01, h * 0.46, z]);
  }
  box("metal", [0.06, h * 0.12, w * 0.46], [l / 2 + 0.02, h * 0.29, 0]);
  const colors: Record<string, string> = {
    body: "#ffffff",
    glass: "#213e50",
    tire: "#172028",
    metal: "#9babb2",
    lamp: "#fcf1cd",
    rear: "#db6458",
  };
  return [...parts].map(([kind, source]) => {
    const geometry = mergeGeometries(source);
    source.forEach((g) => g.dispose());
    return {
      kind,
      geometry,
      material: new MeshStandardMaterial({
        color: colors[kind],
        roughness: kind === "glass" ? 0.24 : 0.65,
        metalness: kind === "metal" ? 0.65 : 0.08,
      }),
    };
  });
}
