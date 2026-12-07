import Ajv2020 from "ajv/dist/2020";
import configSchema from "./generated/CoverageConfig.schema.json";
const configValid = new Ajv2020({ strict: false, strictNumbers: true }).compile(
  configSchema,
);
import type { ViewScene } from "./city-geometry";
export type Tx = {
  id: string;
  position_m: [number, number, number];
  power_dbm: number;
};
export type Config = {
  schema_version: "7.0";
  scene_id: string;
  source_kind: "static" | "research" | "dynamic";
  source_run: string | null;
  source_frame: number;
  center_m: [number, number];
  size_m: [number, number];
  height_m: number;
  cell_size_m: number;
  samples_per_tx: number;
  seed: number;
  max_depth: number;
  los: boolean;
  specular_reflection: boolean;
  frequency_hz: number;
  transmitters: Tx[];
  antenna: string;
  receiver: string;
};
export type Run = {
  id: string;
  config: Config;
  state: string;
  stage: string;
  error: string | null;
  created_at: string;
  cache_key: string;
};
export type Result = {
  scene_sha256: string;
  schema_version: string;
  id: string;
  cache_key: string;
  config: Config;
  shape: [number, number, number];
  source: null | {
    run: string;
    frame: number;
    kind: string;
    poses: {
      id: string;
      position_m: [number, number, number];
      orientation_rad: [number, number, number];
    }[];
    vehicles: {
      id: string;
      dimensions_m: [number, number, number];
      model: string;
    }[];
  };
  grid: { rows: number; cols: number; effective_size_m: [number, number] };
  statistics: Record<
    string,
    Record<string, Record<string, number | string | null>>
  >;
  timings_s: Record<string, number>;
  assumptions: string[];
  files: Record<string, { bytes: number; sha256: string }>;
  gpu_after: Record<string, unknown>;
};
export type Loaded = {
  result: Result;
  gain: Float32Array;
  status: Uint8Array;
  mask: Uint8Array;
  view: ViewScene;
  transferMs: number;
};
export async function json<T>(url: string, options?: RequestInit): Promise<T> {
  const r = await fetch(url, options);
  if (!r.ok) throw Error(await r.text());
  return r.json() as Promise<T>;
}
const sceneCache = new Map<string, ViewScene>();
export async function loadMap(
  id: string,
  signal: AbortSignal,
): Promise<Loaded> {
  const start = performance.now();
  const r = await json<Result>(`/api/coverage/${id}/result`, { signal });
  if (
    !configValid(r.config) ||
    r.schema_version !== "7.0" ||
    r.shape.length !== 3 ||
    r.shape.some((n) => !Number.isInteger(n) || n < 1) ||
    r.shape.reduce((a, b) => a * b, 1) > 2000000 ||
    r.shape[0] !== r.config.transmitters.length ||
    r.shape[1] !== r.grid.rows ||
    r.shape[2] !== r.grid.cols
  )
    throw Error("Invalid coverage metadata");
  const buffers = await Promise.all(
    ["gain.f32", "status.u8", "mask.u8"].map(async (name) => {
      const response = await fetch(`/api/coverage/${id}/file/${name}`, {
        signal,
      });
      if (!response.ok) throw Error("Binary retrieval failed");
      const b = await response.arrayBuffer();
      if (b.byteLength !== r.files[name].bytes)
        throw Error("Binary size mismatch");
      const hash = Array.from(
        new Uint8Array(await crypto.subtle.digest("SHA-256", b)),
        (n) => n.toString(16).padStart(2, "0"),
      ).join("");
      if (hash !== r.files[name].sha256)
        throw Error("Binary checksum mismatch");
      return b;
    }),
  );
  const n = r.shape.reduce((a, b) => a * b, 1);
  if (
    buffers[0].byteLength !== n * 4 ||
    buffers[1].byteLength !== n ||
    buffers[2].byteLength !== n / r.shape[0]
  )
    throw Error("Binary shape mismatch");
  let view = sceneCache.get(r.scene_sha256);
  if (!view) {
    const scene = await json<{ view: ViewScene }>(`/api/coverage/${id}/scene`, {
      signal,
    });
    view = scene.view;
    sceneCache.set(r.scene_sha256, view);
    if (sceneCache.size > 2) sceneCache.delete(sceneCache.keys().next().value!);
  }
  return {
    result: r,
    gain: new Float32Array(buffers[0]),
    status: new Uint8Array(buffers[1]),
    mask: new Uint8Array(buffers[2]),
    view,
    transferMs: performance.now() - start,
  };
}
export function cellAt(c: Config, e: number, n: number) {
  const cols = Math.ceil(c.size_m[0] / c.cell_size_m),
    rows = Math.ceil(c.size_m[1] / c.cell_size_m);
  const col = Math.floor((e - c.center_m[0]) / c.cell_size_m + cols / 2),
    row = Math.floor((n - c.center_m[1]) / c.cell_size_m + rows / 2);
  return row >= 0 && row < rows && col >= 0 && col < cols
    ? row * cols + col
    : null;
}
export function values(map: Loaded, metric: string, tx: number) {
  const count = map.mask.length,
    out = new Float64Array(count);
  for (let i = 0; i < count; i++) {
    let w = 0,
      best = -1,
      bestIndex = -1,
      valid = true;
    for (let t = 0; t < map.result.shape[0]; t++) {
      const g = map.gain[t * count + i],
        p = g * 10 ** ((map.result.config.transmitters[t].power_dbm - 30) / 10);
      valid = valid && Number.isFinite(p) && p >= 0;
      w += p;
      if (p > best) {
        best = p;
        bestIndex = t;
      }
    }
    const g = map.gain[tx * count + i],
      p = g * 10 ** ((map.result.config.transmitters[tx].power_dbm - 30) / 10);
    out[i] = !valid
      ? NaN
      : metric === "assignment"
        ? best > 0
          ? bestIndex
          : NaN
        : metric === "gain"
          ? g > 0
            ? 10 * Math.log10(g)
            : NaN
          : 10 *
            Math.log10(
              1000 *
                (metric === "total" ? w : metric === "strongest" ? best : p),
            );
  }
  return out;
}
export function palette(t: number, classic = false): [number, number, number] {
  t = Number.isFinite(t) ? Math.max(0, Math.min(1, t)) : 0;
  const stops = classic
    ? [
        [34, 73, 180],
        [34, 183, 160],
        [244, 219, 65],
        [220, 69, 54],
      ]
    : [
        [50, 33, 95],
        [42, 117, 142],
        [61, 181, 123],
        [243, 225, 90],
      ];
  const p = t * 3,
    i = Math.min(2, Math.floor(p)),
    f = p - i;
  return stops[i].map((v, k) => Math.round(v + (stops[i + 1][k] - v) * f)) as [
    number,
    number,
    number,
  ];
}
