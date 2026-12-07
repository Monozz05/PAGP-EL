/** Typed clients for read-only application metadata (`/api/app/*`) and shared evidence APIs. */

export type Limits = Record<string, string | number>;
export type ActiveRun = { id: string; state: string; stage: string | null };
export type AppStatus = {
  application: string;
  version: string;
  mode: "read-only" | "simulation";
  mode_detail: string;
  active_runs: Record<string, ActiveRun[] | null>;
  gpu_initialized_in_api: false;
  limits: Limits;
};
export type Overview = {
  counts: Record<"dynamic" | "research" | "coverage" | "static", number>;
  publication: null | {
    plan_id: string;
    analysis_sha256: string;
    created_at: string;
    figures: number;
    tables: number;
    manifest_sha256: string;
  };
  environment: { python: string; platform: string; processor: string | null; packages: Record<string, string> };
  limits: Limits;
};
export type Claim = { id: string; claim: string; status: string; evidence: string };
export type Claims = { source: string; sha256: string; claims: Claim[] };
export type KernelRow = {
  scene: string;
  triangles: number;
  segments: number;
  pairs: number;
  block: number;
  grid: number;
  dtype: string;
  repetitions: number;
  warmups: number;
  cuda_call_median_s: number;
  optimized_cpu_median_s: number;
  ratio: number | null;
  ratio_unavailable_reason: string | null;
  categorical_mismatches: number;
  geometry_bytes: number;
  pool_bytes: number;
};
export type KernelAttempt = { attempt: string; exit_code: number | null; process_wall_s: number | null; configuration_sha256: string | null };
export type Kernels =
  | { available: false; reason: string; attempts: KernelAttempt[] }
  | {
      available: true;
      source: string;
      sha256: string;
      status: string;
      device: string;
      cuda_runtime: number;
      driver: number;
      initialization_s: Record<string, number>;
      fixture_note: string;
      rows: KernelRow[];
      attempts: KernelAttempt[];
      note: string;
    };
export type LibraryKind = "dynamic" | "research" | "coverage" | "static";
export type LibraryItem = {
  id: string;
  kind: LibraryKind;
  state: string | null;
  stage: string | null;
  created_at: string | null;
  updated_at: string | null;
  name: string | null;
  scenario_id: string | null;
  scene_id: string | null;
  scene_label: string | null;
  method: string | null;
  backend: string | null;
  frames: number | null;
  expected_frames: number | null;
  receivers: number | null;
  source_kind: string | null;
  error: string | null;
  scenario_sha256?: string | null;
  method_sha256?: string | null;
  worker_wall_s?: number | null;
};
export type ComparisonGroup = {
  scenario_sha256: string;
  name: string | null;
  scenario_id: string | null;
  scene_id: string | null;
  scene_label: string | null;
  methods: string[];
  has_full: boolean;
  latest: string;
  runs: LibraryItem[];
};
export type ComparisonGroups = { total: number; offset: number; limit: number; groups: ComparisonGroup[]; singletons: number };
export type LibraryPage = { kind: LibraryKind; total: number; offset: number; limit: number; items: LibraryItem[] };
export type Study = {
  id: string;
  role: string;
  note: string;
  available: boolean;
  state?: string;
  runs?: number;
  succeeded?: number;
  plan_sha256?: string | null;
  process_wall_s?: (number | null)[];
  run_ids?: string[];
};
export type PublishedTable = { name: string; title: string; note: string; header: string[]; rows: string[][]; sha256: string };
export type Publication =
  | { available: false; reason: string }
  | {
      available: true;
      status: string;
      analysis_sha256: string;
      created_at: string;
      note: string;
      figures: { name: string; title: string; category: string; sha256: string }[];
      tables: { name: string; title: string; note: string; sha256: string }[];
    };
export type ExperimentSummary = {
  id: string;
  description: string;
  state: string;
  planned: number;
  completed: number;
  frames: number;
  split: string[];
  role: string;
  role_note: string;
};

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number | null,
  ) {
    super(message);
  }
}

export async function getJson<T>(url: string, signal?: AbortSignal): Promise<T> {
  let response: Response;
  try {
    response = await fetch(url, { signal });
  } catch (e) {
    if (signal?.aborted) throw e;
    throw new ApiError("Local API unreachable. Start the WAVE TWIN API (see Settings → Launch).", null);
  }
  if (!response.ok) {
    let detail = "";
    try {
      const body = await response.json();
      detail = typeof body?.detail === "string" ? body.detail : "";
    } catch {
      /* not JSON */
    }
    throw new ApiError(`${url.split("?")[0]} returned HTTP ${response.status}${detail ? ": " + detail : ""}`, response.status);
  }
  return response.json() as Promise<T>;
}

export const api = {
  status: (s?: AbortSignal) => getJson<AppStatus>("/api/app/status", s),
  overview: (s?: AbortSignal) => getJson<Overview>("/api/app/overview", s),
  claims: (s?: AbortSignal) => getJson<Claims>("/api/app/claims", s),
  kernels: (s?: AbortSignal) => getJson<Kernels>("/api/app/kernels", s),
  auxiliary: (s?: AbortSignal) => getJson<{ studies: Study[]; kernel: KernelAttempt[] }>("/api/app/auxiliary", s),
  library: (kind: LibraryKind, offset: number, q: string, state: string, s?: AbortSignal) =>
    getJson<LibraryPage>(
      `/api/app/library?kind=${kind}&offset=${offset}&limit=25&q=${encodeURIComponent(q)}&state=${encodeURIComponent(state)}`,
      s,
    ),
  groups: (offset: number, q: string, s?: AbortSignal) =>
    getJson<ComparisonGroups>(`/api/app/comparison-groups?offset=${offset}&limit=20&q=${encodeURIComponent(q)}`, s),
  experiments: (s?: AbortSignal) => getJson<{ experiments: ExperimentSummary[] }>("/api/experiments", s),
  publication: (id: string, s?: AbortSignal) => getJson<Publication>(`/api/experiments/${id}/publication`, s),
  table: (id: string, name: string, s?: AbortSignal) =>
    getJson<PublishedTable>(`/api/experiments/${id}/publication/tables/${encodeURIComponent(name)}`, s),
  scenes: (s?: AbortSignal) =>
    getJson<{ scenes: { id: string; name: string; scene_sha256: string; statistics: Record<string, unknown>; acquired_at?: string }[] }>(
      "/api/scenes",
      s,
    ),
};

export const PRIMARY_PLAN = "p9-final-v2";
export const figureUrl = (name: string) => `/api/experiments/${PRIMARY_PLAN}/publication/figures/${encodeURIComponent(name)}`;
