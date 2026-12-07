import { workloadName } from "./workloads";
import { useEffect, useMemo, useRef, useState } from "react";
import { Line } from "@react-three/drei";
import { BufferGeometry, Float32BufferAttribute, DoubleSide } from "three";
import CityViewport, { type CameraCommand, type Quality } from "./CityViewport";
import { ShellToolbar, useBreadcrumb, useImmersivePanels, useShell } from "./shell/context";
import { param, setParams } from "./shell/router";
import { getPreferences } from "./preferences";
import DynamicObjects from "./DynamicObjects";
import { defaultLayers, type PathColor } from "./city-geometry";
import { enuToRender } from "./coordinates";
import { getScene } from "./dynamic-api";
import {
  FrameCache,
  getRuns,
  getScenarios,
  getRun,
  submit,
  compare,
  auditColor,
  getCatalogue,
} from "./research-api";
import type { ResearchFrame } from "./generated/ResearchFrame";
import type { ResearchRun } from "./generated/ResearchRun";
import type { Scenario } from "./generated/Scenario";
import type { DynamicScene } from "./generated/DynamicScene";
import type { FrameComparison, Quantity } from "./generated/FrameComparison";
import type { SurfaceCatalogueData } from "./generated/SurfaceCatalogueData";
import type { DisplayClock } from "./playback";
import "./city.css";
import "./research.css";
import {
  PolicyControls,
  RiskMarkers,
  SchedulerInspector,
  AdaptiveCharts,
} from "./AdaptiveWorkspace";
import { GpuInspector, GpuProfiler } from "./GpuProfiler";
import { getPolicy } from "./adaptive";
import type { RiskPolicy } from "./generated/RiskPolicy";
const message = (e: unknown) => (e instanceof Error ? e.message : String(e));
const number = (v: number | null | undefined) =>
  v == null ? "Unavailable" : v.toExponential(3);
const quantity = (q: Quantity | undefined) =>
  q?.value == null
    ? `Unavailable: ${q?.unavailable_reason ?? "no paired frame"}`
    : number(q.value);
function Surface({
  scene,
  frame,
  selected,
  candidateSurface,
}: {
  scene: DynamicScene;
  frame: ResearchFrame;
  selected: string | null;
  candidateSurface?: SurfaceCatalogueData["surfaces"][number];
}) {
  const geometry = useMemo(() => {
    const a = frame.path_audits.find((a) => a.path_id === selected);
    const points: number[] = [];
    a?.object_ids.forEach((id, i) => {
      const m = scene.scene.meshes.find((m) => m.id === id);
      if (m)
        for (const t of a.face_primitives[i] ?? [])
          for (const v of m.triangles[t] ?? [])
            points.push(...enuToRender(m.vertices_m[v]));
    });
    if (candidateSurface) {
      const m = scene.scene.meshes.find(
        (m) => m.id === candidateSurface.object_id,
      );
      if (m)
        for (const t of candidateSurface.primitives)
          for (const v of m.triangles[t] ?? [])
            points.push(...enuToRender(m.vertices_m[v]));
    }
    const g = new BufferGeometry();
    g.setAttribute("position", new Float32BufferAttribute(points, 3));
    return g;
  }, [scene, frame, selected, candidateSurface]);
  useEffect(() => () => geometry.dispose(), [geometry]);
  return (
    <mesh geometry={geometry}>
      <meshBasicMaterial
        color="#ac8df5"
        side={DoubleSide}
        transparent
        opacity={0.45}
        depthWrite={false}
        polygonOffset
        polygonOffsetFactor={-2}
      />
    </mesh>
  );
}
export default function ResearchWorkspace() {
  const prefs = getPreferences();
  const { readOnly, immersive } = useShell();
  const [scenarios, setScenarios] = useState<Scenario[]>([]),
    [runs, setRuns] = useState<ResearchRun[]>([]);
  const [scenario, setScenario] = useState<Scenario | null>(null),
    [scene, setScene] = useState<DynamicScene | null>(null);
  const [run, setRun] = useState<ResearchRun | null>(null),
    [storedFrame, setFrame] = useState<ResearchFrame | null>(null);
  const [method, setMethod] = useState<
      "FULL" | "REFIT" | "DISTANCE" | "DISCOVER" | "ADAPT" | "ROUND_ROBIN"
    >("REFIT"),
    [interval, setIntervalValue] = useState(4),
    [safeguard, setSafeguard] = useState(false);
  const [searchMode, setSearchMode] = useState<
      "exhaustive" | "filtered" | "bounded"
    >("filtered"),
    [budget, setBudget] = useState(64);
  const [backend, setBackend] = useState<"REFERENCE" | "CPU" | "CUDA">("CPU");
  const [profiler, setProfiler] = useState(false);
  const [schedulerExpanded, setSchedulerExpanded] = useState(false);
  const [policy, setPolicy] = useState<RiskPolicy | null>(null);
  const [frozenPolicy, setFrozenPolicy] = useState<RiskPolicy | null>(null);
  const scheduled = method === "ADAPT" || method === "ROUND_ROBIN";
  const [searchDiagnostics, setSearchDiagnostics] = useState(false),
    [candidateSelection, setCandidateSelection] = useState(0);
  const [catalogue, setCatalogue] = useState<SurfaceCatalogueData | null>(null);
  const [index, setIndex] = useState(0),
    [playing, setPlaying] = useState(false),
    [speed, setSpeed] = useState<number>(prefs.playbackSpeed);
  const [selected, setSelected] = useState<string | null>(null),
    [color, setColor] = useState("Provenance"),
    [diagnostics, setDiagnostics] = useState(false);
  const [reference, setReferenceState] = useState(() => param("reference") ?? ""),
    [storedReferenceFrame, setReferenceFrame] = useState<ResearchFrame | null>(
      null,
    ),
    [storedComparison, setComparison] = useState<FrameComparison | null>(null);
  const [error, setError] = useState(""),
    [quality, setQuality] = useState<Quality>(prefs.quality),
    [collapsed, setCollapsed] = useState(false);
  useEffect(() => {
    let live = true;
    getPolicy()
      .then((p) => {
        if (live) {
          setPolicy(p);
          setFrozenPolicy(p);
        }
      })
      .catch((e) => setError(message(e)));
    return () => {
      live = false;
    };
  }, []);
  const [camera, setCamera] = useState<CameraCommand>({
    mode: prefs.defaultCamera,
    revision: 0,
    target: null,
    focus: false,
  });
  const [follow, setFollow] = useState<string | null>(null),
    [adapter, setAdapter] = useState("Opening renderer");
  const cache = useRef<FrameCache | null>(null);
  const openRef = useRef<(r: ResearchRun) => void>(() => {});
  const clock = useRef<DisplayClock>({
    alpha: 0,
    started: 0,
    durationMs: 250,
    playing: false,
    interpolate: false,
  });
  const frame =
    storedFrame?.frame.run_id === run?.id &&
    storedFrame?.frame.frame_index === index
      ? storedFrame
      : null;
  const comparison =
    storedComparison?.method_run_id === run?.id &&
    storedComparison?.reference_run_id === reference &&
    storedComparison?.frame_index === index &&
    frame
      ? storedComparison
      : null;
  const referenceFrame =
    comparison &&
    storedReferenceFrame?.frame.run_id === reference &&
    storedReferenceFrame?.frame.frame_index === index
      ? storedReferenceFrame
      : null;
  useEffect(() => {
    let live = true;
    Promise.all([getScenarios(), getRuns()])
      .then(async ([s, r]) => {
        if (!live) return;
        setScenarios(s);
        setScenario(s[0]);
        setRuns(r.runs);
        if (r.unavailable_runs.length)
          setError(r.unavailable_runs.join("; "));
        const wanted = param("run");
        if (wanted) {
          // Deep link to an exact recording, which may be older than the first page.
          const target =
            r.runs.find((x) => x.id === wanted) ??
            (await getRun(wanted).catch(() => null));
          if (!live) return;
          if (!target) {
            setError(`Research recording "${wanted}" is not available in data/research-runs.`);
            return;
          }
          const frameParam = Number(param("frame") ?? 0);
          const keepReference = param("reference") ?? "";
          openRef.current(target);
          if (keepReference) setReference(keepReference);
          if (Number.isFinite(frameParam) && frameParam > 0)
            setIndex(Math.min(frameParam, Math.max(0, target.frames.length - 1)));
        }
      })
      .catch((e) => setError(message(e)));
    return () => {
      live = false;
    };
  }, []);
  useEffect(() => {
    if (!scenario || !searchDiagnostics) return;
    const controller = new AbortController();
    getCatalogue(scenario.scene_id, controller.signal)
      .then(setCatalogue)
      .catch((e) => {
        if (!controller.signal.aborted) setError(message(e));
      });
    return () => controller.abort();
  }, [scenario, searchDiagnostics]);
  useEffect(() => {
    if (!scenario) return;
    const controller = new AbortController();
    getScene(scenario.scene_id, controller.signal)
      .then(setScene)
      .catch((e) => {
        if (!controller.signal.aborted) setError(message(e));
      });
    return () => controller.abort();
  }, [scenario]);
  useEffect(() => {
    if (!run) return;
    if (cache.current?.run.id !== run.id) {
      cache.current?.close();
      cache.current = new FrameCache(run);
    } else cache.current.run = run;
  }, [run]);
  useEffect(() => () => cache.current?.close(), []);
  useEffect(() => {
    if (!run || !cache.current || index >= run.frames.length) {
      return;
    }
    cache.current.run = run;
    let live = true;
    cache.current
      .get(index)
      .then((f) => {
        if (live) setFrame(f);
      })
      .catch((e) => {
        if (live) setError(message(e));
      });
    return () => {
      live = false;
      cache.current?.interrupt();
    };
  }, [run, index]);
  useEffect(() => {
    if (!run || ["completed", "cancelled", "failed"].includes(run.state))
      return;
    const id = window.setInterval(
      () =>
        getRun(run.id)
          .then(setRun)
          .catch((e) => setError(message(e))),
      700,
    );
    return () => clearInterval(id);
  }, [run]);
  useEffect(() => {
    if (!playing || !frame || !run) return;
    const timer = setTimeout(
      () => {
        if (index + 1 < run.frames.length) setIndex(index + 1);
        else setPlaying(false);
      },
      (run.scenario.clock.step_s * 1000) / speed,
    );
    return () => clearTimeout(timer);
  }, [playing, frame, run, index, speed]);
  useEffect(() => {
    // Paired comparison is a POST endpoint: never attempted on the GET-only evidence server.
    if (!run || !reference || !frame || readOnly) return;
    const controller = new AbortController();
    let other: FrameCache | undefined;
    Promise.all([
      compare(
        reference,
        run.id,
        index,
        controller.signal,
        (runs.find((r) => r.id === reference)?.method.id ?? "FULL") as
          "FULL" | "REFIT" | "DISCOVER" | "ROUND_ROBIN",
      ),
      getRun(reference),
    ])
      .then(async ([c, r]) => {
        other = new FrameCache(r);
        const f = await other.get(index);
        if (!controller.signal.aborted) {
          setComparison(c);
          setReferenceFrame(f);
        }
      })
      .catch((e) => {
        if (!controller.signal.aborted) setError(message(e));
      });
    return () => {
      controller.abort();
      other?.close();
    };
  }, [run, reference, index, frame, runs, readOnly]);
  function setReference(value: string) {
    setReferenceState(value);
    setParams({ reference: value || null });
  }
  const open = (r: ResearchRun) => {
    setPlaying(false);
    setRun(r);
    setParams({ run: r.id, reference: null, frame: null });
    setMethod(r.method.id);
    setBackend(r.execution?.backend ?? "REFERENCE");
    if (
      r.method.id === "DISCOVER" ||
      r.method.id === "ADAPT" ||
      r.method.id === "ROUND_ROBIN"
    ) {
      setSearchMode(r.method.search_mode);
      setBudget(r.method.candidate_budget);
    }
    if (r.method.id === "ADAPT" || r.method.id === "ROUND_ROBIN")
      setPolicy(r.method.policy);
    setIntervalValue(r.method.refresh_interval ?? 0);
    setSafeguard(r.method.refresh_on_invalidation);
    setCamera((c) => ({
      ...c,
      revision: c.revision + 1,
      focus: r.scenario.purpose === "compatibility_fixture",
      entityFocus: false,
      target: null,
    }));
    setScenario(r.scenario);
    setIndex(0);
    setSelected(null);
    setReference("");
    setError("");
  };
  useEffect(() => {
    openRef.current = open;
  });
  const start = async () => {
    if (!scenario || (scheduled && !policy)) return;
    try {
      const r = await submit({
        scenario,
        execution: {
          backend,
          strict: true,
          block_size: 128,
          max_pairs: 2000000,
          memory_limit_mb: 256,
        },
        method: {
          ...(scheduled && policy
            ? {
                id: method as "ADAPT" | "ROUND_ROBIN",
                search_mode: "bounded" as const,
                candidate_budget: budget,
                inactive_history_frames: 240,
                policy,
              }
            : method === "DISCOVER"
              ? {
                  id: "DISCOVER" as const,
                  search_mode: searchMode,
                  candidate_budget: budget,
                  inactive_history_frames: 240,
                }
              : { id: method as "FULL" | "REFIT" | "DISTANCE" }),
          refresh_interval: interval || null,
          refresh_on_invalidation: safeguard,
          explicit_refresh_frames: [],
          max_cache_entries: 5000,
        },
      });
      open(r);
      setRuns((old) => [r, ...old]);
    } catch (e) {
      setError(message(e));
    }
  };
  const colors = useMemo(
    () =>
      Object.fromEntries(
        (frame?.path_audits ?? []).map((a) => [
          a.path_id,
          auditColor(a, color),
        ]),
      ),
    [frame, color],
  );
  const audit = frame?.path_audits.find((a) => a.path_id === selected),
    path = frame?.frame.paths.find((p) => p.id === selected),
    detail = frame?.path_details.find((p) => p.path_id === selected);
  const compatible = runs.filter(
    (r) =>
      (r.method.id === "FULL" ||
        (run?.method.id === "DISCOVER" && r.method.id === "REFIT") ||
        (run?.method.id === "ADAPT" &&
          ["REFIT", "DISCOVER", "ROUND_ROBIN"].includes(r.method.id))) &&
      r.scenario_sha256 === run?.scenario_sha256 &&
      r.id !== run?.id,
  );
  const selectReceiver = (id: string) => {
    setSelected(id);
    const e = frame?.frame.entities.find((e) => e.id === id);
    if (e)
      setCamera((c) => ({
        ...c,
        revision: c.revision + 1,
        target: e.position_m,
        focus: true,
        entityFocus: true,
        mode: "Perspective",
      }));
  };
  const candidate = searchDiagnostics
    ? frame?.discovery?.diagnostics[candidateSelection]
    : undefined;
  const candidateSurface =
    catalogue?.scene_sha256 === scenario?.scene_sha256
      ? catalogue?.surfaces.find((s) => s.id === candidate?.surface_id)
      : undefined;
  const active =
    run && !["completed", "cancelled", "failed"].includes(run.state);
  useBreadcrumb(
    run ? `${run.scenario.name} · ${run.method.id} · ${run.id}` : scenario?.name,
  );
  useImmersivePanels([{ open: !collapsed, set: (v) => setCollapsed(!v) }]);
  return (
    <div className="research-shell">
      <ShellToolbar>
        <span className="wt-badge" title="Carrier frequency of the selected scenario">
          {scenario?.solver.frequency_hz
            ? `${scenario.solver.frequency_hz / 1e9} GHz · local ENU`
            : "local ENU"}
        </span>
        <button
          className="wt-btn"
          onClick={() => setProfiler(true)}
          title="Device sensors and the selected frame's execution record"
        >
          Frame execution profile
        </button>
      </ShellToolbar>
      {error && (
        <div role="alert" className="research-error">
          {error}
          <button onClick={() => setError("")}>Dismiss</button>
        </div>
      )}
      {profiler && (
        <GpuProfiler
          onClose={() => setProfiler(false)}
          execution={frame?.execution}
        />
      )}
      <main className={`research-layout ${collapsed ? "compact" : ""} ${immersive ? "immersive" : ""}`}>
        <aside className="research-config">
          <button onClick={() => setCollapsed(!collapsed)}>
            {collapsed ? "Expand controls" : "Collapse controls"}
          </button>
          {!collapsed && (
            <>
              <h2>Simulation method</h2>
              <label>
                Execution backend
                <select
                  aria-label="Execution backend"
                  value={backend}
                  onChange={(e) => setBackend(e.target.value as typeof backend)}
                >
                  <option value="CPU">CPU / optimized visibility</option>
                  <option value="CUDA">CUDA / custom visibility</option>
                  <option value="REFERENCE">CPU / original reference</option>
                </select>
              </label>
              <small>Strict execution. FULL always uses Sionna CUDA.</small>
              <label>
                Scenario
                <select
                  aria-label="Research scenario"
                  value={scenario?.id ?? ""}
                  onChange={(e) => {
                    setPlaying(false);
                    setRun(null);
                    setFrame(null);
                    setScenario(
                      scenarios.find((s) => s.id === e.target.value)!,
                    );
                    setReference("");
                  }}
                >
                  {scenarios.map((s) => (
                    <option key={s.id} value={s.id}>
                      {workloadName(s)}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Method
                <select
                  aria-label="Research method"
                  value={method}
                  onChange={(e) => {
                    setMethod(e.target.value as typeof method);
                    if (["ADAPT", "ROUND_ROBIN"].includes(e.target.value)) {
                      setBudget(6);
                      setIntervalValue(0);
                    }
                  }}
                >
                  <option value="ADAPT">ADAPT / risk-guided allocation</option>
                  <option value="ROUND_ROBIN">
                    ROUND_ROBIN / fixed fair allocation
                  </option>
                  <option value="FULL">FULL / Sionna every frame</option>
                  <option value="REFIT">REFIT / independent physics</option>
                  <option value="DISCOVER">
                    DISCOVER / validated candidate search
                  </option>
                  <option value="DISTANCE">DISTANCE / approximate</option>
                </select>
              </label>
              {scheduled && (
                <section>
                  <label>
                    Reflection candidate budget
                    <input
                      aria-label="Candidate budget"
                      type="number"
                      min={0}
                      max={20000}
                      value={budget}
                      onChange={(e) => setBudget(Number(e.target.value))}
                    />
                  </label>
                  {policy && frozenPolicy && (
                    <PolicyControls
                      policy={policy}
                      frozen={frozenPolicy}
                      onChange={setPolicy}
                    />
                  )}
                  <p className="research-note">
                    Global reflection-attempt budget. Current path validation,
                    LOS and mandatory FULL remain independent.
                  </p>
                </section>
              )}
              {method === "DISCOVER" && (
                <section className="search-config">
                  <label>
                    Search mode
                    <select
                      aria-label="Search mode"
                      value={searchMode}
                      onChange={(e) =>
                        setSearchMode(e.target.value as typeof searchMode)
                      }
                    >
                      <option value="exhaustive">
                        Exhaustive CPU reference
                      </option>
                      <option value="filtered">
                        Conservative geometric filtering
                      </option>
                      <option value="bounded">
                        Bounded deterministic ranking
                      </option>
                    </select>
                  </label>
                  {searchMode === "bounded" && (
                    <label>
                      Reflection candidate budget
                      <input
                        aria-label="Candidate budget"
                        type="number"
                        min={0}
                        max={20000}
                        value={budget}
                        onChange={(e) => setBudget(Number(e.target.value))}
                      />
                    </label>
                  )}
                  <p className="research-note">
                    LOS checked independently. Budget limits reflection
                    attempts, not wall time. Static planar surfaces only;
                    unsupported cases retain FULL fallback.
                  </p>
                </section>
              )}
              <label>
                Refresh every N frames (0 disables)
                <input
                  aria-label="Refresh interval"
                  type="number"
                  min={0}
                  max={240}
                  value={interval}
                  onChange={(e) => setIntervalValue(Number(e.target.value))}
                />
              </label>
              <label>
                <input
                  type="checkbox"
                  checked={safeguard}
                  onChange={(e) => setSafeguard(e.target.checked)}
                />{" "}
                Refresh on invalidation
              </label>
              <p className="research-note">
                LOS and one static planar reflection. Between full solves, newly
                available paths may be missing.
              </p>
              <button
                className="research-primary"
                onClick={() => void start()}
                disabled={!!active || readOnly}
                title={
                  readOnly
                    ? "Read-only evidence server: start the normal API to compute recordings"
                    : "Computes every frame in a leased worker; FULL frames use Sionna CUDA"
                }
              >
                Compute recording
              </button>
              {readOnly && (
                <p className="research-note">
                  Read-only evidence server: computation and frame comparison
                  need the normal API. Recordings remain replayable.
                </p>
              )}
              {active && (
                <div className="research-buttons">
                  {["pause", "resume", "cancel"].map((action) => (
                    <button
                      key={action}
                      disabled={readOnly}
                      onClick={() =>
                        getRun(run.id, action)
                          .then(setRun)
                          .catch((e) => setError(message(e)))
                      }
                    >
                      {action}
                    </button>
                  ))}
                </div>
              )}
              <h2>Recorded runs</h2>
              <button
                disabled={runs.length === 0}
                onClick={() =>
                  void getRuns(runs.length)
                    .then((batch) => {
                      setRuns((old) => [
                        ...new Map(
                          [...old, ...batch.runs].map((r) => [r.id, r]),
                        ).values(),
                      ]);
                      if (batch.unavailable_runs.length)
                        setError(batch.unavailable_runs.join("; "));
                    })
                    .catch((e) => setError(message(e)))
                }
              >
                Load older recordings
              </button>
              <select
                aria-label="Research recording"
                value={run?.id ?? ""}
                onChange={(e) => {
                  const r = runs.find((r) => r.id === e.target.value);
                  if (r) open(r);
                }}
              >
                <option value="">Choose a recording</option>
                {runs.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.scenario.id} / {r.method.id} /{" "}
                    {r.method.refresh_interval ?? "off"} / {r.id.slice(-7)}
                  </option>
                ))}
              </select>
              <p>
                {run
                  ? `${run.state} / ${run.frames.length} of ${run.expected_frames} frames`
                  : "No recording loaded"}
              </p>
              <small>{run?.stage}</small>
              {run?.error && <p role="alert">{run.error}</p>}
              <h2>Rendering</h2>
              <label>
                Quality
                <select
                  value={quality}
                  onChange={(e) => setQuality(e.target.value as Quality)}
                >
                  {["Performance", "Balanced", "Ultra"].map((q) => (
                    <option key={q}>{q}</option>
                  ))}
                </select>
              </label>
              <label>
                Path colour
                <select
                  aria-label="Path colour"
                  value={color}
                  onChange={(e) => setColor(e.target.value)}
                >
                  {[
                    "Kind",
                    "Gain",
                    "Delay",
                    "Provenance",
                    "Validation",
                    "Receiver risk",
                  ].map((c) => (
                    <option key={c}>{c}</option>
                  ))}
                </select>
              </label>
              <label>
                <input
                  type="checkbox"
                  checked={diagnostics}
                  onChange={(e) => setDiagnostics(e.target.checked)}
                />{" "}
                Rejected candidate diagnostics
              </label>
              <label>
                <input
                  type="checkbox"
                  checked={searchDiagnostics}
                  onChange={(e) => setSearchDiagnostics(e.target.checked)}
                />
                Candidate search diagnostics
              </label>
              <label>
                Follow entity
                <select
                  aria-label="Follow entity"
                  value={follow ?? ""}
                  onChange={(e) => setFollow(e.target.value || null)}
                >
                  <option value="">Free camera</option>
                  {[
                    ...(frame?.frame.entities ?? []),
                    ...(frame?.vehicle_poses ?? []),
                  ].map((e) => (
                    <option key={e.id}>{e.id}</option>
                  ))}
                </select>
              </label>
              <p className="research-note">
                {scenario?.purpose === "research"
                  ? "OpenStreetMap urban geometry"
                  : "Controlled numerical fixture"}
                <br />
                {adapter}
              </p>
            </>
          )}
        </aside>
        <section className="research-stage">
          <div className="research-toolbar">
            <strong>{scenario?.name}</strong>
            <div>
              {(["Perspective", "Top-down", "Street"] as const).map((mode) => (
                <button
                  key={mode}
                  onClick={() =>
                    setCamera({
                      mode,
                      revision: camera.revision + 1,
                      target: null,
                      entityFocus: false,
                      focus: false,
                    })
                  }
                >
                  {mode}
                </button>
              ))}
            </div>
          </div>
          <div className="research-viewport">
            {!run && (
              <div className="research-empty" role="note">
                <strong>No recording loaded</strong>
                <span>
                  Choose a recorded run in the left panel, open one from the
                  Project Library, or compute a new recording.
                </span>
              </div>
            )}
            {scene &&
              scenario &&
              scene.scene_sha256 === scenario.scene_sha256 && (
                <CityViewport
                  scene={scene}
                  entities={scenario.solver.entities}
                  result={frame}
                  mode="Architectural"
                  quality={quality}
                  shadows={quality !== "Performance"}
                  layers={defaultLayers}
                  camera={camera}
                  selected={selected}
                  receiver="all"
                  pathKind="All"
                  pathColorMode={
                    (["Kind", "Gain", "Delay"].includes(color)
                      ? color
                      : "Kind") as PathColor
                  }
                  pathColors={
                    color === "Receiver risk"
                      ? Object.fromEntries(
                          (frame?.frame.paths ?? []).map((p) => [
                            p.id,
                            "#9aaeb9",
                          ]),
                        )
                      : ["Provenance", "Validation"].includes(color)
                        ? colors
                        : undefined
                  }
                  onSelect={setSelected}
                  onReady={(g) => setAdapter(g.renderer)}
                  hideRadioModels
                  measuring={playing}
                >
                  <DynamicObjects
                    scenario={scenario}
                    frame={frame}
                    next={null}
                    preview={scenario.solver.entities}
                    clock={clock}
                    selected={selected}
                    follow={follow}
                    scientific={false}
                    routes={true}
                    labels={prefs.entityLabels}
                    radiosVisible={true}
                    onSelect={setSelected}
                    adaptive={true}
                    quality={quality}
                  />
                  {frame && color === "Receiver risk" && (
                    <RiskMarkers
                      frame={frame}
                      selected={selected}
                      onSelect={selectReceiver}
                    />
                  )}
                  {frame && (
                    <Surface
                      scene={scene}
                      frame={frame}
                      selected={selected}
                      candidateSurface={candidateSurface}
                    />
                  )}
                  {referenceFrame?.frame.paths.map((p) => (
                    <Line
                      key={"reference-" + p.id}
                      points={p.vertices_m.map(enuToRender)}
                      color="#b59aff"
                      dashed
                      dashSize={1}
                      gapSize={1}
                      lineWidth={4}
                      transparent
                      opacity={0.6}
                    />
                  ))}
                  {candidate && candidate.vertices_m.length > 1 && (
                    <Line
                      points={candidate.vertices_m.map(enuToRender)}
                      color={
                        candidate.outcome === "accepted" ||
                        candidate.outcome === "duplicate"
                          ? "#82aaff"
                          : "#ff767c"
                      }
                      dashed
                      dashSize={0.5}
                      gapSize={0.5}
                      lineWidth={3}
                    />
                  )}
                  {candidate?.vertices_m.length === 3 && (
                    <mesh position={enuToRender(candidate.vertices_m[1])}>
                      <sphereGeometry args={[0.18, 10, 10]} />
                      <meshBasicMaterial color="#82aaff" />
                    </mesh>
                  )}
                  {diagnostics &&
                    frame?.diagnostics
                      .filter((d) => d.vertices_m.length > 1)
                      .map((d, i) => (
                        <Line
                          key={i}
                          points={d.vertices_m.map(enuToRender)}
                          color="#ff767c"
                          dashed
                          lineWidth={3}
                          dashSize={0.5}
                          gapSize={0.5}
                        />
                      ))}
                </CityViewport>
              )}
          </div>
          <div className="research-legend" aria-label="Active path legend">
            {color === "Receiver risk" ? (
              <>
                <span>
                  Heuristic scheduling risk / not RF power or confidence
                </span>
                <span style={{ color: "#8fc7ff" }}>Low &lt;0.2</span>
                <span style={{ color: "#e5c86a" }}>Moderate 0.2-0.4</span>
                <span style={{ color: "#d799f0" }}>High &ge;0.4</span>
                <span>Grey: unavailable. Paths neutral.</span>
              </>
            ) : color === "Provenance" ? (
              <>
                <span style={{ color: "#66cfea" }}>Fresh FULL</span>
                <span style={{ color: "#70efb5" }}>Continuing REFIT</span>
                <span style={{ color: "#82aaff" }}>New discovery</span>
                <span style={{ color: "#e9a4ed" }}>Restored</span>
                <span style={{ color: "#f3c96c" }}>Approximate</span>
                <span style={{ color: "#f48d63" }}>Unsupported</span>
              </>
            ) : color === "Validation" ? (
              <>
                <span style={{ color: "#70efb5" }}>Validated</span>
                <span style={{ color: "#66cfea" }}>Solver only</span>
                <span style={{ color: "#f48d63" }}>Unsupported topology</span>
              </>
            ) : color === "Kind" ? (
              <>
                <span style={{ color: "#5ff0d0" }}>LOS</span>
                <span style={{ color: "#ffbd70" }}>Specular reflection</span>
              </>
            ) : (
              <>
                <span style={{ color: "#407ee8" }}>
                  Low {color.toLowerCase()}
                </span>
                <span style={{ color: "#ffc273" }}>
                  High {color.toLowerCase()} (current paths)
                </span>
              </>
            )}
            {referenceFrame && (
              <span>
                Violet dashed: {comparison?.reference_method} comparison
              </span>
            )}
            {(diagnostics || searchDiagnostics) && (
              <span>Red dashed: rejected, inactive</span>
            )}
          </div>
          <div className="research-timeline">
            <button onClick={() => setPlaying(!playing)} disabled={!frame}>
              {playing ? "Pause replay" : "Play replay"}
            </button>
            <button
              onClick={() => {
                setPlaying(false);
                setIndex(0);
              }}
            >
              Reset
            </button>
            <input
              aria-label="Research frame"
              type="range"
              min={0}
              max={Math.max(0, (run?.frames.length ?? 1) - 1)}
              value={index}
              onChange={(e) => {
                setPlaying(false);
                setIndex(Number(e.target.value));
              }}
            />
            <output>
              Frame {index} /{" "}
              {frame?.frame.simulation_time_s.toFixed(2) ?? "--"} s
            </output>
            <select
              aria-label="Playback speed"
              value={speed}
              onChange={(e) => setSpeed(Number(e.target.value))}
            >
              {[0.25, 0.5, 1, 2, 4].map((v) => (
                <option key={v} value={v}>
                  {v}x
                </option>
              ))}
            </select>
          </div>
          <div className="research-accounting">
            {frame && frame.method !== "FULL" && frame.accounting.full_solver_calls > 0 && (
              <strong className="research-fallback" role="note">
                FULL fallback frame — paths freshly recomputed by Sionna, not reused
              </strong>
            )}
            {frame
              ? `${frame.method}: ${frame.accounting.validated_reused_paths} reused / ${frame.accounting.freshly_solved_paths} fresh / ${frame.accounting.invalidated_paths} invalidated / ${frame.accounting.full_solver_calls} FULL calls${frame.discovery ? ` / ${frame.accounting.independently_discovered_paths ?? 0} discovered / ${frame.discovery?.restored_paths ?? 0} restored` : ""}`
              : "Select or compute a recording"}
            <span>
              {frame?.accounting.refresh_reasons.join(", ") ||
                (frame?.discovery
                  ? frame.discovery?.budget_truncated
                    ? "Search truncated: supported births may be missed"
                    : "Supported static candidate search; not physical completeness"
                  : "Cached topologies only; births may be missing")}
            </span>
          </div>
        </section>
        <aside className="research-inspector">
          <GpuInspector
            execution={frame?.execution}
            full={!!frame?.accounting.full_solver_calls}
            frameTimings={run?.frames[index]?.timings_s}
          />
          {frame?.scheduler && (
            <SchedulerInspector
              frame={frame}
              selected={selected}
              onSelect={selectReceiver}
              expanded={schedulerExpanded}
              onExpanded={setSchedulerExpanded}
            />
          )}
          {run && (
            <AdaptiveCharts
              key={run.id + "|" + reference}
              run={run}
              reference={reference}
            />
          )}
          <h2>Path topology</h2>
          <select
            aria-label="Inspect path"
            value={path?.id ?? ""}
            onChange={(e) => setSelected(e.target.value)}
          >
            <option value="">Select a current path</option>
            {frame?.frame.paths.map((p) => (
              <option key={p.id} value={p.id}>
                {p.kind} / {p.receiver_id} / {p.id}
              </option>
            ))}
          </select>
          {audit && path && (
            <dl>
              {audit.discovery && (
                <>
                  <dt>Discovery / last active</dt>
                  <dd>
                    {audit.discovery.discovery_type} at frame{" "}
                    {audit.discovery.discovery_frame}; last active{" "}
                    {audit.discovery.last_active_frame}; first observed{" "}
                    {audit.discovery.first_observed_frame}
                  </dd>
                  <dt>Candidate rank</dt>
                  <dd>
                    {audit.discovery.candidate_rank ??
                      (path.kind === "los"
                        ? "Not applicable to LOS"
                        : "Not recorded for continuing or FULL path")}
                  </dd>
                </>
              )}
              <dt>Stable topology</dt>
              <dd>{audit.topology_id}</dd>
              <dt>Endpoints</dt>
              <dd>
                {audit.transmitter_id} → {audit.receiver_id}
              </dd>
              <dt>Interactions / surfaces</dt>
              <dd>
                {audit.interaction_types.join(" / ") || "LOS"}
                <br />
                {audit.surface_ids.join(" / ") || "None"}
              </dd>
              <dt>Material / primitive groups</dt>
              <dd>
                {audit.material_ids.join(", ")}{" "}
                {JSON.stringify(audit.face_primitives)}
              </dd>
              <dt>Coefficient provenance</dt>
              <dd>{audit.coefficient_source}</dd>
              <dt>Validation</dt>
              <dd>
                {audit.validation_status}: {audit.validation_reason}
              </dd>
              <dt>Source / refresh / age</dt>
              <dd>
                {audit.source_run_id} / frame {audit.last_full_refresh_frame} /{" "}
                {audit.age_frames} frames
              </dd>
              <dt>Length / delay / gain</dt>
              <dd>
                {detail?.length_m.toFixed(6)} m / {number(path.delay_s)} s /{" "}
                {detail?.gain_db?.toFixed(3)} dB
              </dd>
              <dt>Complex b</dt>
              <dd>
                {number(path.coefficient_real)} + j(
                {number(path.coefficient_imag)})
              </dd>
              <dt>Current vertices (ENU m)</dt>
              <dd>
                {path.vertices_m.map((v, i) => (
                  <div key={i}>{v.map((x) => x.toFixed(5)).join(", ")}</div>
                ))}
              </dd>
            </dl>
          )}
          {diagnostics &&
            frame?.diagnostics.map((d, i) => (
              <p className="research-rejection" key={i}>
                {d.status}: {d.reason}
                <br />
                {d.blocker_object_id}
              </p>
            ))}
          {frame?.discovery && (
            <section data-testid="discovery-statistics">
              <h2>Discovery search</h2>
              <p>
                {frame.discovery.mode} /{" "}
                {frame.discovery.search_performed
                  ? "executed"
                  : frame.discovery.search_skipped_reason}
              </p>
              <dl>
                <dt>Surfaces considered / safely filtered</dt>
                <dd>
                  {frame.discovery.surfaces_considered} /{" "}
                  {frame.discovery.safely_filtered}
                </dd>
                <dt>Reflection attempts / visibility checks</dt>
                <dd>
                  {frame.discovery.reconstruction_attempts} /{" "}
                  {frame.discovery.visibility_checks}
                </dd>
                <dt>Accepted / duplicate / rejected</dt>
                <dd>
                  {frame.discovery.accepted_candidates} /{" "}
                  {frame.discovery.duplicate_candidates} /{" "}
                  {frame.discovery.rejected_candidates}
                </dd>
                <dt>Budget</dt>
                <dd>
                  {frame.discovery.budget_truncated
                    ? `TRUNCATED: ${frame.discovery.truncated_candidates} candidates not searched`
                    : "Not truncated"}
                  ; configured {frame.discovery.candidate_budget} reflection
                  attempts in bounded mode
                </dd>
              </dl>
              {frame.discovery.output_discarded_for_full && (
                <p>Search output discarded for FULL fallback.</p>
              )}
            </section>
          )}
          {searchDiagnostics && frame?.discovery && (
            <section data-testid="candidate-inspector">
              <h2>Candidate inspection</h2>
              <label>
                Selected candidate
                <select
                  aria-label="Selected candidate"
                  value={candidateSelection}
                  onChange={(e) =>
                    setCandidateSelection(Number(e.target.value))
                  }
                >
                  {frame.discovery.diagnostics.map((d, i) => (
                    <option key={i} value={i}>
                      {d.rank ?? "LOS"} / {d.surface_id ?? d.receiver_id} /{" "}
                      {d.outcome}
                    </option>
                  ))}
                </select>
              </label>
              <p className="research-note">
                One diagnostic candidate rendered. Recorded subset:{" "}
                {frame.discovery.diagnostics.length}; omitted:{" "}
                {frame.discovery.diagnostics_omitted}. Intermediate attempts may
                be discarded on FULL fallback.
              </p>
              {candidate && (
                <dl>
                  <dt>Topology / surface</dt>
                  <dd>
                    {candidate.topology_id}
                    <br />
                    {candidate.surface_id ?? "Direct LOS"}
                  </dd>
                  <dt>Outcome / reason</dt>
                  <dd>
                    {candidate.outcome}: {candidate.reason}
                  </dd>
                  <dt>Blocker</dt>
                  <dd>{candidate.blocker_object_id ?? "None reported"}</dd>
                </dl>
              )}
            </section>
          )}
          <h2>Paired comparison</h2>
          <label>
            Matching comparison recording
            <select
              aria-label="Reference recording"
              value={reference}
              disabled={readOnly}
              title={
                readOnly
                  ? "Frame comparison is computed by a POST request; unavailable on the read-only server"
                  : undefined
              }
              onChange={(e) => setReference(e.target.value)}
            >
              <option value="">No overlay</option>
              {compatible.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.method.id} / {r.id}
                </option>
              ))}
            </select>
          </label>
          <p className="research-note">
            Identical physical configuration, clock and seed required. Numerical
            reference, not field validation.
          </p>
          {comparison && (
            <div data-testid="research-comparison">
              <p className="research-note">{comparison.interpretation}</p>
              <dl>
                <dt>
                  Paths: {comparison.reference_method} / {comparison.method} /
                  matched
                </dt>
                <dd>
                  {comparison.reference_paths} / {comparison.method_paths} /{" "}
                  {comparison.matched_paths.length}
                </dd>
                <dt>Missing / additional / ambiguous</dt>
                <dd>
                  {comparison.missing_reference_path_ids.length} /{" "}
                  {comparison.additional_method_path_ids.length} /{" "}
                  {comparison.ambiguous_method_path_ids.length +
                    comparison.ambiguous_reference_path_ids.length}
                </dd>
                <dt>Precision / recall</dt>
                <dd>
                  {quantity(comparison.path_precision)} /{" "}
                  {quantity(comparison.path_recall)}
                </dd>
                {frame?.discovery && (
                  <>
                    <dt>Apparent reference births / missed</dt>
                    <dd>
                      {comparison.reference_apparent_births.length} /{" "}
                      {comparison.missed_reference_births.length}
                    </dd>
                    <dt>Discovered / restored / attempts</dt>
                    <dd>
                      {comparison.discovered_paths} /{" "}
                      {comparison.restored_paths} /{" "}
                      {comparison.search_reconstruction_attempts}
                    </dd>
                    <dt>Discovery precision / birth recall</dt>
                    <dd>
                      {quantity(comparison.discovery_precision)} /{" "}
                      {quantity(comparison.discovery_recall)}
                    </dd>
                    <dt>Search wall time</dt>
                    <dd>
                      {number(comparison.search_time_s)} s /{" "}
                      {comparison.search_truncated
                        ? "TRUNCATED"
                        : "not truncated"}
                    </dd>
                  </>
                )}
                <dt>Matched coefficient NMSE</dt>
                <dd>{quantity(comparison.matched_coefficient_nmse)}</dd>
                <dt>Aggregate channel NMSE</dt>
                <dd>{quantity(comparison.aggregate_channel_nmse)}</dd>
                <dt>
                  Frame wall time: {comparison.reference_method} /{" "}
                  {comparison.method} (s)
                </dt>
                <dd>
                  {quantity(comparison.reference_frame_time_s)} /{" "}
                  {quantity(comparison.method_frame_time_s)}
                </dd>
              </dl>
              {comparison.links.map((l) => (
                <p key={l.receiver_id}>
                  {l.receiver_id}: incoherent error{" "}
                  {quantity(l.incoherent_power_error_db)} dB; coherent error{" "}
                  {quantity(l.coherent_power_error_db)} dB
                </p>
              ))}
            </div>
          )}
          <details>
            <summary>Measured component timings</summary>
            {Object.entries(run?.frames[index]?.timings_s ?? {}).map(
              ([k, v]) => (
                <p key={k}>
                  {k}: {(v * 1000).toFixed(3)} ms
                </p>
              ),
            )}
          </details>
        </aside>
      </main>
    </div>
  );
}
