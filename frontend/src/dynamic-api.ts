import Ajv2020 from "ajv/dist/2020";
import type { DynamicFrame } from "./generated/DynamicFrame";
import type { DynamicRun } from "./generated/DynamicRun";
import type { DynamicScene } from "./generated/DynamicScene";
import type { Scenario } from "./generated/Scenario";
import type { ScenarioList } from "./generated/ScenarioList";
import type { DynamicRunList } from "./generated/DynamicRunList";
import frameSchema from "./generated/DynamicFrame.schema.json";
import runSchema from "./generated/DynamicRun.schema.json";
import sceneSchema from "./generated/DynamicScene.schema.json";
import scenariosSchema from "./generated/ScenarioList.schema.json";
import runsSchema from "./generated/DynamicRunList.schema.json";
import type { DynamicPreview } from "./generated/DynamicPreview";
import previewSchema from "./generated/DynamicPreview.schema.json";

const ajv = new Ajv2020({ strict: false, strictNumbers: true });
const frameValid = ajv.compile<DynamicFrame>(frameSchema);
const runValid = ajv.compile<DynamicRun>(runSchema);
const sceneValid = ajv.compile<DynamicScene>(sceneSchema);
const scenariosValid = ajv.compile<ScenarioList>(scenariosSchema);
const runsValid = ajv.compile<DynamicRunList>(runsSchema);
const previewValid = ajv.compile<DynamicPreview>(previewSchema);
export async function previewScenario(
  scenario: Scenario,
  signal?: AbortSignal,
) {
  const data = await request("/scenarios/preview", scenario, signal);
  if (!previewValid(data)) throw new Error("Invalid configuration preview");
  return data;
}

export async function request(
  path: string,
  body?: unknown,
  signal?: AbortSignal,
): Promise<unknown> {
  const response = await fetch("/api/dynamic" + path, {
    signal,
    ...(body === undefined
      ? {}
      : {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }),
  });
  const data = (await response.json()) as unknown;
  if (!response.ok)
    throw new Error(
      data && typeof data === "object" && "detail" in data
        ? JSON.stringify(data.detail)
        : `API ${response.status}`,
    );
  return data;
}
export function validateDynamicFrame(
  data: unknown,
  run: DynamicRun,
): DynamicFrame {
  if (!frameValid(data)) throw new Error("Dynamic frame violates contract 2.0");
  const f = data.frame,
    s = run.scenario;
  if (
    f.run_id !== run.id ||
    f.scene_sha256 !== s.scene_sha256 ||
    data.scenario_sha256 !== run.scenario_sha256 ||
    f.purpose !== s.purpose ||
    f.simulation_time_s !== f.frame_index * s.clock.step_s
  )
    throw new Error("Frame/scenario identity or clock mismatch");
  const entities = new Map(f.entities.map((e) => [e.id, e]));
  for (const p of f.paths) {
    if (
      p.state !== "computed" ||
      JSON.stringify(p.vertices_m[0]) !==
        JSON.stringify(entities.get(p.transmitter_id)?.position_m) ||
      JSON.stringify(p.vertices_m.at(-1)) !==
        JSON.stringify(entities.get(p.receiver_id)?.position_m) ||
      p.interaction_object_ids.length !== p.vertices_m.length - 2
    )
      throw new Error(
        "Dynamic path is not aligned with its authoritative endpoints",
      );
  }
  return data;
}
export async function getScenarios(signal?: AbortSignal) {
  const data = await request("/scenarios", undefined, signal);
  if (!scenariosValid(data)) throw new Error("Invalid scenario library");
  return data.scenarios;
}
export async function getRuns(offset = 0) {
  const data = await request("/runs?offset=" + offset);
  if (!runsValid(data)) throw new Error("Invalid recording library");
  return data;
}
export async function getScene(id: string, signal?: AbortSignal) {
  const data = await request(
    "/scenes/" + encodeURIComponent(id),
    undefined,
    signal,
  );
  if (!sceneValid(data)) throw new Error("Invalid dynamic scene");
  return data;
}
export async function getRun(id: string, action?: string) {
  const data = await request(
    `/runs/${encodeURIComponent(id)}${action ? "/" + action : ""}`,
    action ? {} : undefined,
  );
  if (!runValid(data)) throw new Error("Invalid dynamic run");
  return data;
}
export async function submitScenario(scenario: Scenario) {
  const data = await request("/runs", scenario);
  if (!runValid(data)) throw new Error("Invalid submitted run");
  return data;
}

// At most three frames and 12 MiB, with one in-flight fetch. Seeks invalidate pending generations.
export class FrameCache {
  private frames = new Map<number, DynamicFrame>();
  private bytes = new Map<number, number>();
  private pending: Promise<DynamicFrame> | null = null;
  private controller = new AbortController();
  disposed = false;
  constructor(public run: DynamicRun) {}
  get size() {
    return this.frames.size;
  }
  get byteSize() {
    return [...this.bytes.values()].reduce((a, b) => a + b, 0);
  }
  async get(index: number): Promise<DynamicFrame> {
    if (this.disposed) throw new Error("Recording closed");
    if (this.frames.has(index)) return this.frames.get(index)!;
    if (this.pending) {
      await this.pending;
      return this.get(index);
    }
    this.pending = (async () => {
      const data = validateDynamicFrame(
        await request(
          `/runs/${encodeURIComponent(this.run.id)}/frames/${index}`,
          undefined,
          this.controller.signal,
        ),
        this.run,
      );
      const bytes = new TextEncoder().encode(JSON.stringify(data)).byteLength;
      if (bytes > 4 * 1024 * 1024)
        throw new Error("Frame exceeds browser budget");
      this.frames.set(index, data);
      this.bytes.set(index, bytes);
      while (this.frames.size > 3 || this.byteSize > 12 * 1024 * 1024) {
        const first = this.frames.keys().next().value!;
        this.frames.delete(first);
        this.bytes.delete(first);
      }
      return data;
    })();
    const task = this.pending;
    try {
      return await task;
    } finally {
      if (this.pending === task) this.pending = null;
    }
  }
  interrupt() {
    this.controller.abort();
    this.controller = new AbortController();
    this.pending = null;
  }
  close() {
    this.disposed = true;
    this.controller.abort();
    this.frames.clear();
    this.bytes.clear();
  }
}
