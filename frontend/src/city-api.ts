import Ajv2020 from "ajv/dist/2020";
import type { UrbanScene } from "./generated/UrbanScene";
import type { StaticResult } from "./generated/StaticResult";
import type { StaticConfig } from "./generated/StaticConfig";
import type { JobStatus } from "./generated/JobStatus";
import type { SceneList } from "./generated/SceneList";
import type { RunList } from "./generated/RunList";
import sceneSchema from "./generated/UrbanScene.schema.json";
import resultSchema from "./generated/StaticResult.schema.json";
import jobSchema from "./generated/JobStatus.schema.json";
import sceneListSchema from "./generated/SceneList.schema.json";
import runListSchema from "./generated/RunList.schema.json";

const ajv = new Ajv2020({ strict: false, strictNumbers: true, allErrors: true });
const sceneValidator = ajv.compile<UrbanScene>(sceneSchema);
const resultValidator = ajv.compile<StaticResult>(resultSchema);
const jobValidator = ajv.compile<JobStatus>(jobSchema);
const scenesValidator = ajv.compile<SceneList>(sceneListSchema);
const runsValidator = ajv.compile<RunList>(runListSchema);

async function read(
  url: string,
  signal?: AbortSignal,
  body?: unknown,
): Promise<unknown> {
  const response = await fetch(url, {
    signal,
    ...(body !== undefined
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : {}),
  });
  const data: unknown = await response.json();
  if (!response.ok) {
    const detail =
      data && typeof data === "object" && "detail" in data ? data.detail : null;
    throw new Error(
      typeof detail === "string"
        ? detail
        : `Local API error (${response.status}): ${JSON.stringify(detail)}`,
    );
  }
  return data;
}

export function validateScene(data: unknown): UrbanScene {
  if (!sceneValidator(data))
    throw new Error("Urban scene violates contract v1.0");
  return data;
}

export function validateResult(data: unknown, scene: UrbanScene): StaticResult {
  if (!resultValidator(data))
    throw new Error("Static result violates contract v1.0");
  if (
    data.frame.scene_sha256 !== scene.scene_sha256 ||
    data.frame.scene_id !== scene.scene.id
  )
    throw new Error("Result belongs to different scene geometry");
  if (data.frame.purpose !== "research")
    throw new Error(
      "A test fixture cannot be displayed as an urban research result",
    );
  const entities = new Map(data.frame.entities.map((e) => [e.id, e]));
  const meshes = new Set(
    scene.scene.meshes
      .filter((m) => m.role === "electromagnetic")
      .map((m) => m.id),
  );
  for (const path of data.frame.paths) {
    if (
      JSON.stringify(path.vertices_m[0]) !==
        JSON.stringify(entities.get(path.transmitter_id)?.position_m) ||
      JSON.stringify(path.vertices_m.at(-1)) !==
        JSON.stringify(entities.get(path.receiver_id)?.position_m) ||
      path.interaction_object_ids.length !== path.vertices_m.length - 2 ||
      path.interaction_object_ids.some((id) => !meshes.has(id))
    )
      throw new Error("Invalid authoritative path geometry");
  }
  return data;
}

export async function fetchScenes(signal?: AbortSignal) {
  const data = await read("/api/scenes", signal);
  if (!scenesValidator(data))
    throw new Error("Scene library violates contract");
  return data.scenes;
}
export async function fetchScene(id: string, signal?: AbortSignal) {
  return validateScene(
    await read("/api/scenes/" + encodeURIComponent(id), signal),
  );
}
export async function fetchRuns(signal?: AbortSignal) {
  const data = await read("/api/jobs", signal);
  if (!runsValidator(data)) throw new Error("Run library violates contract");
  return data.runs;
}
export async function fetchResult(
  id: string,
  scene: UrbanScene,
  signal?: AbortSignal,
) {
  return validateResult(
    await read(`/api/jobs/${encodeURIComponent(id)}/result`, signal),
    scene,
  );
}
export async function jobRequest(
  id: string,
  cancel = false,
  signal?: AbortSignal,
) {
  const data = await read(
    `/api/jobs/${encodeURIComponent(id)}${cancel ? "/cancel" : ""}`,
    signal,
    cancel ? {} : undefined,
  );
  if (!jobValidator(data)) throw new Error("Job status violates contract");
  return data;
}
export async function submit(config: StaticConfig) {
  const data = await read("/api/jobs", undefined, config);
  if (!jobValidator(data)) throw new Error("Job status violates contract");
  return data;
}
