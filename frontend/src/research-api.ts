import type { SurfaceCatalogueData } from "./generated/SurfaceCatalogueData";
import catalogueSchema from "./generated/SurfaceCatalogueData.schema.json";
import Ajv2020 from "ajv/dist/2020";
import type { ResearchFrame } from "./generated/ResearchFrame";
import type { ResearchRun } from "./generated/ResearchRun";
import type { ResearchRunList } from "./generated/ResearchRunList";
import type { ResearchRequest } from "./generated/ResearchRequest";
import type { FrameComparison } from "./generated/FrameComparison";
import type { ScenarioList } from "./generated/ScenarioList";
import frameSchema from "./generated/ResearchFrame.schema.json";
import runSchema from "./generated/ResearchRun.schema.json";
import listSchema from "./generated/ResearchRunList.schema.json";
import comparisonSchema from "./generated/FrameComparison.schema.json";
import scenarioSchema from "./generated/ScenarioList.schema.json";
const ajv = new Ajv2020({ strict: false, strictNumbers: true });
const catalogueValid = ajv.compile<SurfaceCatalogueData>(catalogueSchema);
const frameValid = ajv.compile<ResearchFrame>(frameSchema);
const runValid = ajv.compile<ResearchRun>(runSchema);
const listValid = ajv.compile<ResearchRunList>(listSchema);
const comparisonValid = ajv.compile<FrameComparison>(comparisonSchema);
const scenarioValid = ajv.compile<ScenarioList>(scenarioSchema);
export async function request(
  path: string,
  body?: unknown,
  signal?: AbortSignal,
): Promise<unknown> {
  const r = await fetch("/api/research" + path, {
    signal,
    ...(body === undefined
      ? {}
      : {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }),
  });
  const data: unknown = await r.json();
  if (!r.ok) throw new Error(JSON.stringify(data));
  return data;
}
export function validateResearchFrame(
  data: unknown,
  run: ResearchRun,
): ResearchFrame {
  if (!frameValid(data))
    throw new Error("Research frame violates the versioned contract");
  const f = data.frame;
  if (
    f.run_id !== run.id ||
    data.method !== run.method.id ||
    data.method_sha256 !== run.method_sha256 ||
    data.scenario_sha256 !== run.scenario_sha256 ||
    f.scene_sha256 !== run.scenario.scene_sha256 ||
    f.simulation_time_s !== f.frame_index * run.scenario.clock.step_s
  )
    throw new Error("Research frame identity or clock mismatch");
  if (
    data.execution &&
    (!run.execution ||
      data.execution.requested !== run.execution.backend ||
      data.execution.strict !== run.execution.strict)
  )
    throw new Error("Execution backend identity mismatch");
  if (data.execution?.kernels.length && data.execution.actual !== "CUDA_HYBRID")
    throw new Error("Execution kernel provenance mismatch");
  const entities = new Map(f.entities.map((e) => [e.id, e]));
  const audits = new Map(data.path_audits.map((a) => [a.path_id, a]));
  for (const p of f.paths) {
    const a = audits.get(p.id);
    if (
      !a ||
      JSON.stringify(p.vertices_m[0]) !==
        JSON.stringify(entities.get(p.transmitter_id)?.position_m) ||
      JSON.stringify(p.vertices_m.at(-1)) !==
        JSON.stringify(entities.get(p.receiver_id)?.position_m)
    )
      throw new Error("Path endpoints or audit mismatch");
    if (
      ["reused", "discovered"].includes(p.state) &&
      (a.validation_status !== "validated" ||
        a.coefficient_source === "sionna_fresh")
    )
      throw new Error("Unvalidated reuse");
  }
  if (
    data.accounting.validated_reused_paths !==
    f.paths.filter((p) => p.state === "reused").length
  )
    throw new Error("Reuse accounting mismatch");
  if (
    (data.accounting.independently_discovered_paths ?? 0) !==
    f.paths.filter((p) => p.state === "discovered").length
  )
    throw new Error("Discovery accounting mismatch");
  if (
    data.method === "DISCOVER" &&
    (!data.discovery || data.schema_version !== "4.0")
  )
    throw new Error("Missing discovery metadata");
  if (data.method === "ADAPT" || data.method === "ROUND_ROBIN") {
    const s = data.scheduler;
    if (
      !s ||
      !data.discovery ||
      data.schema_version !== "5.0" ||
      s.mode !== data.method
    )
      throw new Error("Missing scheduler metadata");
    if (
      s.used_budget !== s.receivers.reduce((n, r) => n + r.executed, 0) ||
      s.used_budget > s.candidate_budget ||
      s.unused_budget !== s.candidate_budget - s.used_budget ||
      s.full_calls_outside_candidate_budget !==
        data.accounting.full_solver_calls
    )
      throw new Error("Scheduler accounting mismatch");
    if (
      s.receivers.some(
        (r) =>
          !entities.has(r.receiver_id) ||
          r.allocated !== r.executed ||
          r.executed > r.requested,
      )
    )
      throw new Error("Scheduler receiver allocation mismatch");
  }
  return data;
}
export async function getCatalogue(id: string, signal?: AbortSignal) {
  const d = await request(
    "/surface-catalogue/" + encodeURIComponent(id),
    undefined,
    signal,
  );
  if (!catalogueValid(d)) throw new Error("Invalid surface catalogue");
  return d;
}
export async function getRuns(offset = 0) {
  const d = await request("/runs?offset=" + offset);
  if (!listValid(d)) throw new Error("Invalid research library");
  return d;
}
export async function getScenarios() {
  const d = await request(
    "/scenarios?include_discovery=true&include_adaptive=true&include_scaling=true",
  );
  if (!scenarioValid(d)) throw new Error("Invalid research scenarios");
  return d.scenarios;
}
export async function getRun(id: string, action?: string) {
  const d = await request(
    "/runs/" + encodeURIComponent(id) + (action ? "/" + action : ""),
    action ? {} : undefined,
  );
  if (!runValid(d)) throw new Error("Invalid research run");
  return d;
}
export async function submit(body: ResearchRequest) {
  const d = await request("/runs", body);
  if (!runValid(d)) throw new Error("Invalid submitted run");
  return d;
}
export async function compare(
  reference: string,
  method: string,
  index: number,
  signal?: AbortSignal,
  referenceKind: "FULL" | "REFIT" | "DISCOVER" | "ROUND_ROBIN" = "FULL",
) {
  const d = await request(
    "/compare",
    {
      reference_run_id: reference,
      method_run_id: method,
      frame_index: index,
      reference_kind: referenceKind,
    },
    signal,
  );
  if (!comparisonValid(d)) throw new Error("Invalid paired comparison");
  return d;
}
export function auditColor(
  a: ResearchFrame["path_audits"][number],
  mode: string,
) {
  return a.topology_support !== "supported"
    ? "#f48d63"
    : mode === "Validation"
      ? a.validation_status === "validated"
        ? "#70efb5"
        : "#66cfea"
      : a.discovery?.discovery_type === "restored"
        ? "#e9a4ed"
        : a.discovery?.discovery_type === "new_los" ||
            a.discovery?.discovery_type === "new_reflection"
          ? "#82aaff"
          : a.coefficient_source === "numpy_physics"
            ? "#70efb5"
            : a.coefficient_source === "distance_approximation"
              ? "#f3c96c"
              : "#66cfea";
}
// At most three frames and 12 MiB, with one in-flight fetch. Seeks invalidate pending generations.
export class FrameCache {
  private frames = new Map<number, ResearchFrame>();
  private bytes = new Map<number, number>();
  private pending: Promise<ResearchFrame> | null = null;
  private controller = new AbortController();
  disposed = false;
  constructor(public run: ResearchRun) {}
  get size() {
    return this.frames.size;
  }
  get byteSize() {
    return [...this.bytes.values()].reduce((a, b) => a + b, 0);
  }
  async get(index: number): Promise<ResearchFrame> {
    if (this.disposed) throw new Error("Recording closed");
    if (this.frames.has(index)) return this.frames.get(index)!;
    if (this.pending) {
      await this.pending;
      return this.get(index);
    }
    this.pending = (async () => {
      const data = validateResearchFrame(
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
