import {
  lazy,
  Suspense,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import {
  fetchResult,
  fetchRuns,
  fetchScene,
  fetchScenes,
  jobRequest,
  submit,
} from "./city-api";
import {
  defaultLayers,
  layerNames,
  visiblePaths,
  type Layers,
  type PathColor,
  type PathKind,
  type VisualMode,
} from "./city-geometry";
import type {
  CameraCommand,
  CameraView,
  Graphics,
  Quality,
} from "./CityViewport";
import type { UrbanScene } from "./generated/UrbanScene";
import type { StaticConfig } from "./generated/StaticConfig";
import type { StaticResult } from "./generated/StaticResult";
import type { JobStatus } from "./generated/JobStatus";
import "./city.css";
import { ShellToolbar, useBreadcrumb, useImmersivePanels, useShell } from "./shell/context";
import { param, setParams } from "./shell/router";
import { getPreferences } from "./preferences";

const Viewport = lazy(() => import("./CityViewport"));
type Module = "Scene Studio" | "Simulation Lab" | "Run Library" | "Renderer";
const message = (error: unknown) =>
  error instanceof Error ? error.message : String(error);
const number = (v: number | null | undefined, digits = 2) =>
  v == null ? "Unavailable" : v.toFixed(digits);

function Icon({ name, size = 20 }: { name: string; size?: number }) {
  const paths: Record<string, string> = {
    city: "M3 21V8l6-3v16M9 21V3l7 3v15M16 21V11l5-2v12M1 21h22M5 10v2m0 3v2m7-10v2m0 3v2m0 3v2m7-5v3",
    radio:
      "M12 21V9m-3 12h6M8 6a6 6 0 0 0 0 8m8-8a6 6 0 0 1 0 8M4 3a11 11 0 0 0 0 14m16-14a11 11 0 0 1 0 14M11 9h2",
    library: "M3 5h18v16H3zM6 2h12M3 10h18M8 14h8",
    chip: "M6 6h12v12H6zM9 9h6v6H9zM9 2v4m6-4v4M9 18v4m6-4v4M2 9h4m-4 6h4m12-6h4m-4 6h4",
    check: "m5 12 4 4L19 6",
    search: "M15 15l6 6M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0",
    fit: "M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6M8 8h8v8H8z",
    play: "m8 4 12 8-12 8z",
    layers: "m2 8 10-6 10 6-10 6zM2 12l10 6 10-6M2 16l10 6 10-6",
    panel: "M3 4h18v16H3zM9 4v16",
    focus: "M3 8V3h5m8 0h5v5M3 16v5h5m8 0h5v-5M8 12h8m-4-4v8",
    download: "M12 2v13m-5-5 5 5 5-5M4 16v5h16v-5",
  };
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={paths[name] ?? paths.city} />
    </svg>
  );
}
function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="property">
      <dt>{label}</dt>
      <dd>{children}</dd>
    </div>
  );
}
function Numeric({
  label,
  value,
  change,
  min,
  max,
  step = 1,
}: {
  label: string;
  value: number;
  change: (v: number) => void;
  min?: number;
  max?: number;
  step?: number;
}) {
  return (
    <label className="numeric-field">
      <span>{label}</span>
      <input
        type="number"
        aria-label={label}
        value={value}
        min={min}
        max={max}
        step={step}
        onChange={(e) => {
          if (Number.isFinite(e.target.valueAsNumber))
            change(e.target.valueAsNumber);
        }}
      />
    </label>
  );
}

const SCENE_LABEL: Record<string, string> = {
  "bengaluru-indiranagar-300": "B1 Indiranagar",
  "bengaluru-indiranagar-1200": "B2 Indiranagar",
};
const initialCamera = (): CameraView => {
  const v = param("camera");
  if (v === "top") return "Top-down";
  if (v === "street") return "Street";
  return getPreferences().defaultCamera;
};

export default function CityWorkspace() {
  const prefs = getPreferences();
  const { readOnly } = useShell();
  const [sceneChoice, setSceneChoice] = useState(
    () => param("scene") ?? "bengaluru-indiranagar-300",
  );
  const [sceneChoices, setSceneChoices] = useState<
    { id: string; name: string }[]
  >([]);
  const [scene, setScene] = useState<UrbanScene | null>(null);
  const [config, setConfig] = useState<StaticConfig | null>(null);
  const [result, setResult] = useState<StaticResult | null>(null);
  const [runs, setRuns] = useState<JobStatus[]>([]);
  const [job, setJob] = useState<JobStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [revision, setRevision] = useState(0);
  const [module, setModule] = useState<Module>("Scene Studio");
  const [leftOpen, setLeftOpen] = useState(true),
    [rightOpen, setRightOpen] = useState(true);
  const [explorerTab, setExplorerTab] = useState<"Explorer" | "Layers">(
    "Explorer",
  );
  const [search, setSearch] = useState("");
  const [allBuildings, setAllBuildings] = useState(false);
  const [layers, setLayers] = useState<Layers>(defaultLayers);
  const [visualMode, setVisualMode] = useState<VisualMode>("Architectural");
  const [quality, setQuality] = useState<Quality>(prefs.quality);
  const [shadows, setShadows] = useState(prefs.shadows);
  const [camera, setCamera] = useState<CameraCommand>({
    mode: initialCamera(),
    revision: 0,
    target: null,
    focus: false,
  });
  const [selected, setSelected] = useState<string | null>(null);
  const [receiver, setReceiver] = useState("rx-01");
  const [pathKind, setPathKind] = useState<PathKind>("All");
  const [colorMode, setColorMode] = useState<PathColor>("Kind");
  const [dock, setDock] = useState(true);
  const [graphics, setGraphics] = useState<Graphics | null>(null);
  const [loadMs, setLoadMs] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const started = useRef(0);

  useEffect(() => {
    const controller = new AbortController();
    started.current = performance.now();
    (async () => {
      const [scenes, history] = await Promise.all([
        fetchScenes(controller.signal),
        fetchRuns(controller.signal),
      ]);
      if (!scenes.length)
        throw new Error(
          "No local scene is installed. Run wave-twin import-scene.",
        );
      setSceneChoices(scenes);
      if (!scenes.some((s) => s.id === sceneChoice))
        throw new Error(
          `Scene "${sceneChoice}" is not installed. Available: ${scenes.map((s) => s.id).join(", ")}.`,
        );
      const urban = await fetchScene(sceneChoice, controller.signal);
      setScene(urban);
      setConfig(urban.defaults);
      setRuns(history);
      setJob(
        history.find(
          (r) =>
            r.scene_id === urban.scene.id &&
            ["pending", "running"].includes(r.state),
        ) ?? null,
      );
      setError(null);
      const wanted = param("run");
      const latest = wanted
        ? history.find((r) => r.id === wanted)
        : history.find(
            (r) => r.scene_id === urban.scene.id && r.state === "completed",
          );
      if (wanted && (!latest || latest.scene_id !== urban.scene.id))
        throw new Error(
          `Static run "${wanted}" is not available for this scene (missing, or recorded on another scene).`,
        );
      if (latest) {
        const saved = await fetchResult(latest.id, urban, controller.signal);
        setResult(saved);
        setConfig(saved.config);
      }
    })().catch((reason) => {
      if (!controller.signal.aborted) setError(message(reason));
    });
    return () => controller.abort();
  }, [revision, sceneChoice]);
  useEffect(() => {
    if (!job || !["pending", "running"].includes(job.state) || !scene) return;
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const next = await jobRequest(job.id, false, controller.signal);
        if (next.state === "completed") {
          const saved = await fetchResult(next.id, scene, controller.signal);
          setResult(saved);
          setConfig(saved.config);
          setRuns(await fetchRuns(controller.signal));
        }
        setJob(next);
        if (next.state === "failed")
          setError(next.error ?? "Solver failed without a result");
      } catch (reason) {
        if (!controller.signal.aborted) {
          setError(message(reason));
          setJob({ ...job, stage: "Connection interrupted; retrying status" });
        }
      }
    }, 900);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [job, scene]);

  useBreadcrumb(
    (SCENE_LABEL[sceneChoice] ?? sceneChoice) +
      (result ? ` · ${result.id}` : ""),
  );
  useImmersivePanels([
    { open: leftOpen, set: setLeftOpen },
    { open: rightOpen, set: setRightOpen },
  ]);
  const dirty =
    result && JSON.stringify(config) !== JSON.stringify(result.config);
  const shownResult = dirty ? null : result;
  const paths = visiblePaths(shownResult, receiver, pathKind);
  const colorValues = paths.map((p) =>
    colorMode === "Delay"
      ? p.delay_s * 1e9
      : 20 *
        Math.log10(
          Math.max(1e-30, Math.hypot(p.coefficient_real, p.coefficient_imag)),
        ),
  );
  const colorRange = colorValues.length
    ? `${Math.min(...colorValues).toFixed(1)} → ${Math.max(...colorValues).toFixed(1)} ${colorMode === "Delay" ? "ns" : "dB"}`
    : "No paths";
  const entity = config?.entities.find((e) => e.id === selected);
  const object = scene?.objects.find(
    (o) =>
      o.id === selected ||
      (o.category !== "building" && o.mesh_ids.includes(selected ?? "")),
  );
  const material = scene?.scene.materials.find((m) => m.id === selected);
  const path = shownResult?.frame.paths.find((p) => p.id === selected);
  const detail = shownResult?.path_details.find((p) => p.path_id === selected);
  const active = job && ["pending", "running"].includes(job.state);
  const selectedCenter =
    entity?.position_m ??
    object?.center_m ??
    path?.vertices_m[Math.floor(path.vertices_m.length / 2)] ??
    null;
  const buildings =
    scene?.objects.filter(
      (o) =>
        o.category === "building" &&
        `${o.id} ${o.name} ${o.osm_id}`
          .toLowerCase()
          .includes(search.toLowerCase()),
    ) ?? [];
  const roads =
    scene?.objects.filter(
      (o) =>
        o.category === "road" &&
        `${o.name} ${o.osm_id}`.toLowerCase().includes(search.toLowerCase()),
    ) ?? [];

  function select(id: string | null) {
    setSelected(id);
    if (id) {
      setRightOpen(true);
      setModule("Scene Studio");
    }
    if (config?.entities.find((e) => e.id === id)?.kind === "receiver")
      setReceiver(id!);
  }
  function view(mode: CameraView, focus = false) {
    setCamera((c) => ({
      mode,
      revision: c.revision + 1,
      target: focus ? selectedCenter : null,
      focus,
      entityFocus: focus && !!entity,
    }));
  }
  function updateConfig(update: Partial<StaticConfig>) {
    if (config) setConfig({ ...config, ...update });
  }
  function updateEntity(index: number, value: number) {
    if (!config || !entity) return;
    setConfig({
      ...config,
      entities: config.entities.map((e) =>
        e.id === entity.id
          ? {
              ...e,
              position_m: e.position_m.map((v, i) =>
                i === index ? value : v,
              ) as [number, number, number],
            }
          : e,
      ) as StaticConfig["entities"],
    });
  }
  async function start() {
    if (!config) return;
    setBusy(true);
    setError(null);
    try {
      setJob(await submit(config));
    } catch (reason) {
      setError(message(reason));
    } finally {
      setBusy(false);
    }
  }
  async function openRun(id: string) {
    if (!scene) return;
    try {
      const saved = await fetchResult(id, scene);
      setResult(saved);
      setConfig(saved.config);
      setError(null);
      setSelected(null);
      setParams({ run: id });
    } catch (reason) {
      setError(message(reason));
    }
  }

  return (
    <div className="city">
      <ShellToolbar>
        <select
          aria-label="Urban scene"
          value={sceneChoice}
          title="Switch between the B1 demonstration scene and the expanded B2 city"
          onChange={(e) => {
            setScene(null);
            setGraphics(null);
            setConfig(null);
            setResult(null);
            setJob(null);
            setSelected(null);
            setError(null);
            setCamera({
              mode: getPreferences().defaultCamera,
              revision: 0,
              target: null,
              focus: false,
            });
            setSceneChoice(e.target.value);
            setParams({ scene: e.target.value, camera: null });
          }}
          disabled={busy}
        >
          {(sceneChoices.length
            ? sceneChoices
            : [{ id: sceneChoice, name: SCENE_LABEL[sceneChoice] ?? sceneChoice }]
          ).map((s) => (
            <option key={s.id} value={s.id}>
              {(SCENE_LABEL[s.id] ?? s.name) +
                (s.id.endsWith("1200") ? " · 1.28 km" : s.id.endsWith("300") ? " · 0.33 km" : "")}
            </option>
          ))}
        </select>
      </ShellToolbar>
      <div className="city-body">
        <nav className="city-nav" aria-label="Workspace modules">
          {(
            [
              ["Scene Studio", "city"],
              ["Simulation Lab", "radio"],
              ["Run Library", "library"],
              ["Renderer", "chip"],
            ] as const
          ).map(([name, icon]) => (
            <button
              key={name}
              className={module === name ? "active" : ""}
              aria-label={name}
              title={name}
              onClick={() => {
                setModule(name);
                setRightOpen(true);
              }}
            >
              <Icon name={icon} />
              <span>{name.split(" ")[0]}</span>
            </button>
          ))}
          <div className="local-only">
            LOCAL
            <br />
            ONLY
          </div>
        </nav>
        <div
          className={
            "city-workbench " +
            (!leftOpen ? "without-explorer " : "") +
            (!rightOpen ? "without-inspector" : "")
          }
        >
          {leftOpen && (
            <aside className="city-explorer" aria-label="Scene explorer">
              <div className="side-tabs">
                {(["Explorer", "Layers"] as const).map((tab) => (
                  <button
                    key={tab}
                    aria-pressed={explorerTab === tab}
                    onClick={() => setExplorerTab(tab)}
                  >
                    {tab}
                  </button>
                ))}
              </div>
              {explorerTab === "Explorer" ? (
                <>
                  <div className="scene-card">
                    <span className="eyebrow">ACTIVE SCENE</span>
                    <strong>
                      {sceneChoice.endsWith("1200")
                        ? "B2 Indiranagar"
                        : "B1 Indiranagar"}
                    </strong>
                    <span>Bengaluru, India</span>
                    <div className="scene-card-foot">
                      <span className="tiny-dot" /> CACHED OSM GEOMETRY
                    </div>
                  </div>
                  <label className="explorer-search">
                    <Icon name="search" size={15} />
                    <input
                      placeholder="Find an object…"
                      aria-label="Search scene"
                      value={search}
                      onChange={(e) => setSearch(e.target.value)}
                    />
                  </label>
                  <div className="explorer-tree">
                    <details open>
                      <summary>
                        Radio entities{" "}
                        <span>{config?.entities.length ?? 0}</span>
                      </summary>
                      {config?.entities.map((e) => (
                        <button
                          key={e.id}
                          className={
                            "tree-item " + (selected === e.id ? "selected" : "")
                          }
                          onClick={() => select(e.id)}
                        >
                          <span className={"tree-symbol " + e.kind}>
                            {e.kind === "transmitter" ? "TX" : "RX"}
                          </span>
                          <span>
                            {e.id.toUpperCase()}
                            <small>
                              {e.kind === "transmitter"
                                ? "Base station"
                                : "Static receiver"}{" "}
                              · {e.position_m[2]} m
                            </small>
                          </span>
                        </button>
                      ))}
                    </details>
                    <details open>
                      <summary>
                        Buildings <span>{buildings.length}</span>
                      </summary>
                      {(allBuildings || search
                        ? buildings
                        : buildings.slice(0, 7)
                      ).map((b) => (
                        <button
                          key={b.id}
                          className={
                            "tree-item " + (selected === b.id ? "selected" : "")
                          }
                          onClick={() => select(b.id)}
                        >
                          <Icon name="city" size={14} />
                          <span>
                            {b.name}
                            <small>
                              {b.height_m?.toFixed(1)} m ·{" "}
                              {b.height_method?.includes("levels")
                                ? "floor count"
                                : "estimated"}
                            </small>
                          </span>
                        </button>
                      ))}
                      {!allBuildings && !search && buildings.length > 7 && (
                        <button
                          className="tree-more"
                          onClick={() => setAllBuildings(true)}
                        >
                          Show all {buildings.length} buildings
                        </button>
                      )}
                    </details>
                    <details open={!!search}>
                      <summary>
                        Road segments{" "}
                        <span>{scene?.statistics.roads ?? 0}</span>
                      </summary>
                      {roads.map((r) => (
                        <button
                          className="tree-item"
                          key={r.id}
                          onClick={() => select(r.id)}
                        >
                          <span className="road-symbol">╱</span>
                          <span>
                            {r.name}
                            <small>
                              {r.width_m} m · {r.tags.highway}
                            </small>
                          </span>
                        </button>
                      ))}
                    </details>
                    <details>
                      <summary>
                        Materials{" "}
                        <span>{scene?.scene.materials.length ?? 0}</span>
                      </summary>
                      {scene?.scene.materials.map((m) => (
                        <button
                          key={m.id}
                          className="tree-item"
                          onClick={() => select(m.id)}
                        >
                          <i
                            className="material-swatch"
                            style={{ background: m.color }}
                          />
                          <span>
                            {m.name}
                            <small>
                              {m.radio_model
                                ? "Electromagnetic"
                                : "Visual only"}
                            </small>
                          </span>
                        </button>
                      ))}
                    </details>
                  </div>
                  <div className="explorer-foot">
                    <Icon name="layers" size={16} />
                    <span>
                      One geometry source.
                      <br />
                      Shared by solver and renderer.
                    </span>
                  </div>
                </>
              ) : (
                <div className="layer-list">
                  <span className="eyebrow">VIEWPORT VISIBILITY</span>
                  {(Object.keys(layers) as (keyof Layers)[]).map((key) => (
                    <label key={key}>
                      <input
                        type="checkbox"
                        checked={layers[key]}
                        onChange={(e) =>
                          setLayers({ ...layers, [key]: e.target.checked })
                        }
                      />
                      {layerNames[key]}
                    </label>
                  ))}
                  <p>
                    Visibility controls affect the display. Solver geometry and
                    saved results stay authoritative.
                  </p>
                  <button onClick={() => setLayers(defaultLayers)}>
                    Restore layers
                  </button>
                </div>
              )}
            </aside>
          )}

          <main className="city-main">
            <div className="scene-heading">
              <div>
                <span className="eyebrow">
                  SCENE STUDIO <span className="eyebrow-separator">/</span>{" "}
                  {sceneChoice.endsWith("1200") ? "B2 · EXPANDED CITY" : "B1 · DEMONSTRATION SCENE"}
                </span>
                <h1>
                  {SCENE_LABEL[sceneChoice] ?? scene?.scene.name ?? "Scene"}{" "}
                  <span>Wireless environment</span>
                </h1>
              </div>
              <div className="scene-heading-actions">
                <button
                  className="icon-button"
                  aria-label="Scene panel"
                  aria-expanded={leftOpen}
                  title="Toggle scene explorer"
                  onClick={() => setLeftOpen(!leftOpen)}
                >
                  <Icon name="panel" size={17} />
                </button>
                <button
                  className="icon-button"
                  aria-label="Inspector"
                  aria-expanded={rightOpen}
                  title="Toggle inspector"
                  onClick={() => setRightOpen(!rightOpen)}
                >
                  <Icon name="panel" size={17} />
                </button>
              </div>
            </div>
            <div className="city-viewport-toolbar">
              <div className="camera-options">
                {(["Perspective", "Top-down", "Street"] as const).map(
                  (mode) => (
                    <button
                      key={mode}
                      aria-pressed={camera.mode === mode}
                      onClick={() => view(mode)}
                    >
                      {mode}
                    </button>
                  ),
                )}
              </div>
              <button
                className="icon-button"
                title="Fit scene / reset view"
                aria-label="Fit scene"
                onClick={() => view("Perspective")}
              >
                <Icon name="fit" size={16} />
              </button>
              <button
                className="icon-button"
                title="Focus selection"
                aria-label="Focus selection"
                disabled={!selectedCenter}
                onClick={() => view("Perspective", true)}
              >
                <Icon name="focus" size={16} />
              </button>
              <div className="toolbar-spacer" />
              <select
                aria-label="Visualization mode"
                value={visualMode}
                onChange={(e) => setVisualMode(e.target.value as VisualMode)}
              >
                {["Architectural", "Scientific", "Materials"].map((m) => (
                  <option key={m}>{m}</option>
                ))}
              </select>
              <select
                aria-label="Quality"
                value={quality}
                onChange={(e) => setQuality(e.target.value as Quality)}
              >
                {["Performance", "Balanced", "Ultra"].map((m) => (
                  <option key={m}>{m}</option>
                ))}
              </select>
            </div>
            <div
              className="city-canvas"
              data-testid="city-viewport"
              data-ready={!!graphics}
            >
              {scene && config && (
                <Suspense
                  fallback={
                    <div className="scene-loading">Preparing 3D geometry…</div>
                  }
                >
                  <Viewport
                    scene={scene}
                    entities={config.entities}
                    result={shownResult}
                    mode={visualMode}
                    quality={quality}
                    shadows={shadows}
                    layers={layers}
                    camera={camera}
                    selected={selected}
                    receiver={receiver}
                    pathKind={pathKind}
                    pathColorMode={colorMode}
                    onSelect={select}
                    onReady={(info) => {
                      setGraphics(info);
                      setLoadMs(performance.now() - started.current);
                    }}
                  />
                </Suspense>
              )}
              {!scene && (
                <div className="scene-loading">
                  {error ? (
                    <>
                      <strong>Local scene unavailable</strong>
                      <p>{error}</p>
                      <button onClick={() => setRevision(revision + 1)}>
                        Retry connection
                      </button>
                    </>
                  ) : (
                    "Loading authoritative city geometry…"
                  )}
                </div>
              )}
              {scene && (
                <>
                  <div className="viewport-caption">
                    <span className="viewport-live-dot" />
                    {visualMode.toUpperCase()}
                    <small>
                      {scene.statistics.dimensions_m[0]} ×{" "}
                      {scene.statistics.dimensions_m[1]} m ·{" "}
                      {scene.statistics.buildings} buildings
                    </small>
                  </div>
                  <div className="viewport-bottom">
                    <span>
                      Orbit · drag <i /> Pan · right drag <i /> Zoom · scroll
                    </span>
                    <span>ENU · metres</span>
                  </div>
                </>
              )}
              {visualMode === "Materials" && (
                <div className="material-legend">
                  <span>
                    <i style={{ background: "#63c9ce" }} />
                    Concrete
                  </span>
                  <span>
                    <i style={{ background: "#e29b74" }} />
                    Brick
                  </span>
                  <span>
                    <i style={{ background: "#708957" }} />
                    Ground
                  </span>
                  <small>ITU material assignments</small>
                </div>
              )}
            </div>
            <div className="simulation-bar">
              <div className="simulation-state">
                <span
                  className={"state-indicator " + (active ? "working" : "")}
                />
                <strong>
                  {active
                    ? job.stage
                    : job?.state === "cancelled"
                      ? "Run cancelled"
                      : dirty
                        ? "Configuration edited"
                        : shownResult
                          ? "Static solve complete"
                          : "Ready to simulate"}
                </strong>
                <span>
                  {active
                    ? "GPU worker active"
                    : dirty
                      ? "Run to update paths"
                      : shownResult
                        ? `${shownResult.frame.paths.length} computed paths · ${shownResult.links.length} receiver links`
                        : "LOS + specular reflection"}
                </span>
              </div>
              <button
                className="plain-button"
                onClick={() => {
                  setModule("Simulation Lab");
                  setRightOpen(true);
                }}
              >
                Configure
              </button>
              {active ? (
                <button
                  className="cancel-run"
                  onClick={() =>
                    jobRequest(job.id, true)
                      .then(setJob)
                      .catch((e) => setError(message(e)))
                  }
                >
                  Cancel run
                </button>
              ) : (
                <button
                  className="run-button"
                  disabled={!config || busy || readOnly}
                  title={
                    readOnly
                      ? "Read-only evidence server: start the normal API to run the solver"
                      : "Run a full Sionna static solve in a leased GPU worker"
                  }
                  onClick={start}
                >
                  <Icon name="play" size={14} />
                  {busy ? "Submitting…" : "Run simulation"}
                </button>
              )}
            </div>
            {error && scene && (
              <div className="inline-error" role="alert">
                <span>{error}</span>
                <button
                  aria-label="Dismiss error"
                  onClick={() => setError(null)}
                >
                  ×
                </button>
              </div>
            )}
            <section
              className={"path-dock " + (!dock ? "collapsed" : "")}
              aria-label="Propagation results"
            >
              <div className="path-dock-heading">
                <button
                  className="dock-toggle"
                  aria-expanded={dock}
                  onClick={() => setDock(!dock)}
                >
                  <Icon name="radio" size={15} />
                  Propagation <span>{shownResult ? paths.length : "—"}</span>
                </button>
                {dock && (
                  <>
                    <select
                      aria-label="Receiver filter"
                      value={receiver}
                      onChange={(e) => setReceiver(e.target.value)}
                    >
                      {config?.entities
                        .filter((e) => e.kind === "receiver")
                        .map((e) => (
                          <option value={e.id} key={e.id}>
                            {e.id.toUpperCase()}
                          </option>
                        ))}
                      <option value="all">All receivers</option>
                    </select>
                    <select
                      aria-label="Path type"
                      value={pathKind}
                      onChange={(e) => setPathKind(e.target.value as PathKind)}
                    >
                      {["All", "LOS", "Reflected"].map((v) => (
                        <option key={v}>{v}</option>
                      ))}
                    </select>
                    <label className="color-by">
                      Color
                      <select
                        aria-label="Path color"
                        value={colorMode}
                        onChange={(e) =>
                          setColorMode(e.target.value as PathColor)
                        }
                      >
                        {["Kind", "Gain", "Delay"].map((v) => (
                          <option key={v}>{v}</option>
                        ))}
                      </select>
                    </label>
                    <div className="path-legend">
                      {colorMode === "Kind" ? (
                        <>
                          <span className="los-key" />
                          LOS
                          <span className="reflection-key" />
                          Reflection
                        </>
                      ) : (
                        <>
                          <span className="gradient-key" />
                          {colorRange}
                        </>
                      )}
                    </div>
                  </>
                )}
              </div>
              {dock &&
                (shownResult ? (
                  <div className="path-table-scroll">
                    <table className="path-table">
                      <thead>
                        <tr>
                          <th>Path / receiver</th>
                          <th>Type</th>
                          <th>Length</th>
                          <th>Delay</th>
                          <th>Path gain</th>
                          <th>Interactions</th>
                        </tr>
                      </thead>
                      <tbody>
                        {paths.map((p) => {
                          const d = shownResult.path_details.find(
                            (v) => v.path_id === p.id,
                          )!;
                          return (
                            <tr
                              key={p.id}
                              className={selected === p.id ? "selected" : ""}
                              onClick={() => select(p.id)}
                            >
                              <td>
                                <button
                                  aria-label={`Inspect ${p.id}`}
                                  onClick={() => select(p.id)}
                                >
                                  {p.id.replace("-path-", " · ")}
                                </button>
                              </td>
                              <td>
                                <span className={"path-type " + p.kind}>
                                  {p.kind === "los" ? "LOS" : "REFLECTED"}
                                </span>
                              </td>
                              <td>{d.length_m.toFixed(2)} m</td>
                              <td>{(p.delay_s * 1e9).toFixed(2)} ns</td>
                              <td>{number(d.gain_db)} dB</td>
                              <td>{p.interaction_object_ids.length}</td>
                            </tr>
                          );
                        })}
                        {!paths.length && (
                          <tr>
                            <td colSpan={6}>No paths match these filters.</td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <div className="empty-results">
                    {dirty
                      ? "The edited configuration has no computed result. Run the solver to inspect its paths."
                      : "Run the static solver to compute authoritative propagation paths."}
                  </div>
                ))}
            </section>
          </main>

          {rightOpen && (
            <aside className="city-inspector" aria-label="Inspector panel">
              <div className="inspector-heading">
                <span>{module === "Scene Studio" ? "Inspector" : module}</span>
                <span className="micro">
                  {module === "Scene Studio" ? "CONTEXT" : "LOCAL"}
                </span>
              </div>
              <div className="inspector-content">
                {module === "Simulation Lab" && config ? (
                  <>
                    <span className="eyebrow">FULL RECOMPUTATION</span>
                    <h2>Static reference solver</h2>
                    <p className="inspector-intro">
                      Sionna RT · CUDA · deterministic
                    </p>
                    <fieldset
                      className="form-section"
                      disabled={!!active || busy}
                    >
                      <Numeric
                        label="Carrier frequency (GHz)"
                        value={config.frequency_hz / 1e9}
                        change={(v) => updateConfig({ frequency_hz: v * 1e9 })}
                        min={1}
                        max={10}
                        step={0.1}
                      />
                      <Numeric
                        label="Transmit power (dBm)"
                        value={config.transmit_power_dbm}
                        change={(v) => updateConfig({ transmit_power_dbm: v })}
                        min={-30}
                        max={60}
                      />
                      <Numeric
                        label="Maximum reflections"
                        value={config.max_depth}
                        change={(v) => updateConfig({ max_depth: v })}
                        min={0}
                        max={3}
                      />
                      <Numeric
                        label="Samples per source"
                        value={config.samples_per_src}
                        change={(v) => updateConfig({ samples_per_src: v })}
                        min={1000}
                        max={1000000}
                        step={1000}
                      />
                      <Numeric
                        label="Candidate path capacity"
                        value={config.max_num_paths_per_src}
                        change={(v) =>
                          updateConfig({ max_num_paths_per_src: v })
                        }
                        min={100}
                        max={200000}
                        step={1000}
                      />
                      <Numeric
                        label="Random seed"
                        value={config.seed}
                        change={(v) => updateConfig({ seed: v })}
                        min={0}
                        max={2147483647}
                      />
                      <label className="check-field">
                        <input
                          type="checkbox"
                          checked={config.los}
                          onChange={(e) =>
                            updateConfig({ los: e.target.checked })
                          }
                        />
                        Line of sight
                      </label>
                      <label className="check-field">
                        <input
                          type="checkbox"
                          checked={config.specular_reflection}
                          onChange={(e) =>
                            updateConfig({
                              specular_reflection: e.target.checked,
                            })
                          }
                        />
                        Specular reflections
                      </label>
                    </fieldset>
                    <p className="note">
                      Single-element isotropic antennas, vertical polarization.
                      Diffraction, transmission and diffuse scattering are
                      disabled.
                    </p>
                    <button
                      className="wide-button"
                      disabled={!!active || busy}
                      onClick={() => {
                        setConfig(scene!.defaults);
                        setSelected(null);
                      }}
                    >
                      Restore scene configuration
                    </button>
                    <p className="note">
                      Edit transmitter and receiver positions in their
                      inspectors. Positions inside buildings are rejected.
                    </p>
                  </>
                ) : module === "Run Library" ? (
                  <>
                    <span className="eyebrow">PERSISTED LOCAL RESULTS</span>
                    <h2>Recorded runs</h2>
                    <p className="inspector-intro">
                      Completed evidence can be replayed without running the
                      solver.
                    </p>
                    {runs.length ? (
                      runs.map((r) => (
                        <button
                          key={r.id}
                          disabled={r.state !== "completed" || !!active}
                          className={
                            "run-card " +
                            (result?.id === r.id ? "selected" : "")
                          }
                          onClick={() => openRun(r.id)}
                        >
                          <strong>{r.id}</strong>
                          <span>
                            {r.state} ·{" "}
                            {new Date(r.created_at).toLocaleString()}
                          </span>
                        </button>
                      ))
                    ) : (
                      <p className="note">No recorded runs yet.</p>
                    )}
                    {result && (
                      <a
                        className="export-link"
                        href={`/api/jobs/${result.id}/result`}
                        download={`${result.id}.json`}
                      >
                        <Icon name="download" size={16} />
                        Export result JSON
                      </a>
                    )}
                  </>
                ) : module === "Renderer" ? (
                  <>
                    <span className="eyebrow">BROWSER GRAPHICS</span>
                    <h2>Rendering & quality</h2>
                    <p className="inspector-intro">
                      Rendering runs independently of the GPU simulation worker.
                    </p>
                    <dl>
                      <Field label="Preset">{quality}</Field>
                      <Field label="Scene load">{number(loadMs, 0)} ms</Field>
                      <Field label="WebGL">
                        {graphics?.webgl ?? "Unavailable"}
                      </Field>
                      <Field label="Max texture">
                        {graphics?.maxTextureSize ?? "Unavailable"}
                      </Field>
                    </dl>
                    <h3>Active browser adapter</h3>
                    <p className="adapter-name">
                      {graphics?.renderer ??
                        "Browser has not reported an adapter"}
                    </p>
                    <label className="check-field">
                      <input
                        type="checkbox"
                        checked={shadows}
                        disabled={quality === "Performance"}
                        onChange={(e) => setShadows(e.target.checked)}
                      />
                      Sun shadows
                    </label>
                    <p className="note">
                      Performance: DPR 1, no shadows or facade detail. Balanced:
                      DPR ≤ 1.5, 1024 px shadows. Ultra: DPR ≤ 2, 2048 px
                      shadows. Physics settings are unchanged.
                    </p>
                    <p className="note">
                      On-demand frames; static geometry batched by
                      surface/material. Camera timing and solver latency are
                      measured separately in Phase 1 evidence.
                    </p>
                  </>
                ) : entity ? (
                  <>
                    <span className={"eyebrow " + entity.kind}>
                      {entity.kind === "transmitter"
                        ? "BASE STATION"
                        : "STATIC RECEIVER"}
                    </span>
                    <h2>{entity.id.toUpperCase()}</h2>
                    <p className="inspector-intro">
                      Authoritative antenna phase centre
                    </p>
                    <div className="entity-illustration">
                      <Icon name="radio" size={52} />
                      <span>{entity.kind === "transmitter" ? "TX" : "RX"}</span>
                    </div>
                    <h3>Position · local ENU</h3>
                    <fieldset
                      className="position-fields"
                      disabled={!!active || busy}
                    >
                      {["East (m)", "North (m)", "Up (m)"].map((axis, i) => (
                        <Numeric
                          key={axis}
                          label={axis}
                          value={entity.position_m[i]}
                          change={(v) => updateEntity(i, v)}
                          step={0.1}
                        />
                      ))}
                    </fieldset>
                    <dl>
                      <Field label="Antenna">Isotropic · V</Field>
                      <Field label="Frequency">
                        {number((config?.frequency_hz ?? 0) / 1e9, 1)} GHz
                      </Field>
                      {entity.kind === "transmitter" && (
                        <Field label="Power">
                          {config?.transmit_power_dbm} dBm
                        </Field>
                      )}
                    </dl>
                    {shownResult?.links
                      .filter((l) => l.receiver_id === entity.id)
                      .map((link) => (
                        <div className="link-summary" key={link.receiver_id}>
                          <h3>Computed link</h3>
                          <dl>
                            <Field label="Paths">{link.path_count}</Field>
                            <Field label="Coherent power">
                              {number(link.coherent_power_dbm)} dBm
                            </Field>
                            <Field label="Incoherent power">
                              {number(link.incoherent_power_dbm)} dBm
                            </Field>
                            <Field label="RMS delay spread">
                              {number(
                                link.rms_delay_spread_s == null
                                  ? null
                                  : link.rms_delay_spread_s * 1e9,
                              )}{" "}
                              ns
                            </Field>
                          </dl>
                          <p className="note">
                            Coherent: |Σa|² at the carrier. Incoherent: Σ|a|².
                            Neither is a field measurement.
                          </p>
                        </div>
                      ))}
                    <button
                      className="wide-button"
                      onClick={() => view("Perspective", true)}
                    >
                      <Icon name="focus" size={15} />
                      Focus entity
                    </button>
                  </>
                ) : path && detail ? (
                  <>
                    <span className="eyebrow">COMPUTED PROPAGATION</span>
                    <h2>
                      {path.kind === "los"
                        ? "Line of sight"
                        : "Specular reflection"}
                    </h2>
                    <p className="inspector-intro">
                      {path.transmitter_id.toUpperCase()} →{" "}
                      {path.receiver_id.toUpperCase()}
                    </p>
                    <div className="path-diagram">
                      <span>TX</span>
                      <i />
                      {path.kind === "specular" && (
                        <>
                          <b>◇</b>
                          <i />
                        </>
                      )}
                      <span>RX</span>
                    </div>
                    <dl>
                      <Field label="Path ID">{path.id}</Field>
                      <Field label="Length">
                        {detail.length_m.toFixed(4)} m
                      </Field>
                      <Field label="Delay">
                        {(path.delay_s * 1e9).toFixed(4)} ns
                      </Field>
                      <Field label="Path gain">
                        {number(detail.gain_db, 4)} dB
                      </Field>
                      <Field label="Reflections">
                        {path.interaction_object_ids.length}
                      </Field>
                      <Field label="State">Computed · Sionna RT</Field>
                    </dl>
                    <h3>Channel coefficient</h3>
                    <code className="complex-number">
                      {path.coefficient_real.toExponential(5)}
                      <br />
                      {path.coefficient_imag >= 0 ? "+" : ""}
                      {path.coefficient_imag.toExponential(5)} j
                    </code>
                    <p className="note">
                      Baseband coefficient at the carrier. Phase is already
                      included.
                    </p>
                    {path.interaction_object_ids.length > 0 && (
                      <>
                        <h3>Interaction surfaces</h3>
                        {path.interaction_object_ids.map((id, i) => (
                          <button
                            className="surface-link"
                            key={i}
                            onClick={() => select(id)}
                          >
                            <span>
                              {i + 1} · {id}
                            </span>
                            <small>
                              triangle {detail.primitive_indices[i]} ·{" "}
                              {detail.material_ids[i]}
                            </small>
                          </button>
                        ))}
                      </>
                    )}
                    <p className="note">
                      Surface residual ≤{" "}
                      {(detail.maximum_surface_error_m * 1000).toFixed(4)} mm
                      <br />
                      Delay/length residual{" "}
                      {(detail.delay_length_error_m * 1000).toFixed(4)} mm
                    </p>
                    <button
                      className="wide-button"
                      onClick={() => view("Perspective", true)}
                    >
                      Focus path
                    </button>
                  </>
                ) : object ? (
                  <>
                    <span className="eyebrow">
                      {object.category.toUpperCase()}
                    </span>
                    <h2>{object.name}</h2>
                    <p className="inspector-intro">
                      {object.osm_id ?? "Scene surface"}
                    </p>
                    <div className="object-preview">
                      <Icon
                        name={
                          object.category === "building" ? "city" : "layers"
                        }
                        size={50}
                      />
                      <strong>
                        {object.height_m
                          ? `${object.height_m.toFixed(1)} m`
                          : object.width_m
                            ? `${object.width_m} m`
                            : "ENU surface"}
                      </strong>
                      <span>
                        {object.height_m
                          ? "EXTRUDED HEIGHT"
                          : "CANONICAL GEOMETRY"}
                      </span>
                    </div>
                    <dl>
                      {object.height_m !== null && (
                        <Field label="Top height">
                          {object.height_m.toFixed(2)} m
                        </Field>
                      )}
                      {object.width_m !== null && (
                        <Field label="Road width">
                          {object.width_m.toFixed(2)} m
                        </Field>
                      )}
                      <Field label="Role">
                        {object.category === "building" ||
                        object.category === "ground"
                          ? "Electromagnetic"
                          : "Visual only"}
                      </Field>
                      <Field label="Source">OpenStreetMap</Field>
                      <Field label="Mesh triangles">
                        {scene?.scene.meshes
                          .filter((m) => object.mesh_ids.includes(m.id))
                          .reduce((n, m) => n + m.triangles.length, 0)}
                      </Field>
                    </dl>
                    <h3>Geometry provenance</h3>
                    <p className="note">
                      {object.height_method ??
                        object.width_method ??
                        "Source horizontal geometry with a flat terrain assumption."}
                    </p>
                    <h3>Material assumption</h3>
                    <p className="note">{object.material_assumption}</p>
                    <details className="source-tags">
                      <summary>Original OSM tags</summary>
                      {Object.entries(object.tags).map(([k, v]) => (
                        <div key={k}>
                          <strong>{k}</strong>
                          <span>{v}</span>
                        </div>
                      ))}
                    </details>
                    <button
                      className="wide-button"
                      onClick={() => view("Perspective", true)}
                    >
                      <Icon name="focus" size={15} />
                      Focus object
                    </button>
                  </>
                ) : material ? (
                  <>
                    <span className="eyebrow">MATERIAL</span>
                    <h2>{material.name}</h2>
                    <div
                      className="large-material-swatch"
                      style={{ background: material.color }}
                    />
                    <dl>
                      <Field label="Radio model">
                        {material.radio_model ?? "None · visual only"}
                      </Field>
                      <Field label="Assignment">Assumed, not measured</Field>
                      <Field label="Meshes">
                        {
                          scene?.scene.meshes.filter(
                            (m) => m.material_id === material.id,
                          ).length
                        }
                      </Field>
                    </dl>
                    <p className="note">
                      ITU frequency-dependent material model. Homogeneous
                      surfaces; facade details do not change electromagnetic
                      calculations.
                    </p>
                  </>
                ) : (
                  <>
                    <span className="eyebrow">SCENE INFORMATION</span>
                    <h2>A real urban foundation.</h2>
                    <p className="inspector-intro">
                      An offline digital twin of a real Bengaluru neighbourhood.
                    </p>
                    <div className="scene-stats">
                      <div>
                        <strong>{scene?.statistics.buildings ?? "—"}</strong>
                        <span>BUILDINGS</span>
                      </div>
                      <div>
                        <strong>{scene?.statistics.roads ?? "—"}</strong>
                        <span>ROAD SEGMENTS</span>
                      </div>
                    </div>
                    <dl>
                      <Field label="Extent">
                        {scene
                          ? `${scene.statistics.dimensions_m[0]} × ${scene.statistics.dimensions_m[1]} m`
                          : "—"}
                      </Field>
                      <Field label="RF triangles">
                        {scene?.statistics.electromagnetic_triangles.toLocaleString() ??
                          "—"}
                      </Field>
                      <Field label="Visual triangles">
                        {scene?.statistics.visual_triangles.toLocaleString() ??
                          "—"}
                      </Field>
                      <Field label="Coordinates">Local ENU · metres</Field>
                      <Field label="Origin">
                        {scene?.scene.origin
                          ? `${scene.scene.origin.latitude_deg.toFixed(4)}° N, ${scene.scene.origin.longitude_deg.toFixed(4)}° E`
                          : "Unavailable"}
                      </Field>
                      <Field label="Source">
                        {scene?.scene.provenance.source ?? "—"}
                      </Field>
                      <Field label="License">
                        {scene?.scene.provenance.license ?? "—"}
                      </Field>
                      <Field label="Acquired">
                        {scene ? new Date(scene.acquired_at).toLocaleDateString() : "—"}
                      </Field>
                    </dl>
                    <div className="inspector-divider" />
                    <h3>Inspect the environment</h3>
                    <p className="note">
                      Select a building, radio entity or propagation path in the
                      viewport or explorer.
                    </p>
                    <div className="science-note">
                      <span className="eyebrow">MODEL ASSUMPTIONS</span>
                      <p>
                        OSM footprints are real. Building heights, flat terrain
                        and radio materials are estimates or assumptions.
                      </p>
                      <span>
                        {scene?.statistics.levels_heights ?? "—"} heights from
                        floor counts
                        <br />
                        {scene?.statistics.default_heights ?? "—"} heights from
                        class defaults
                        <br />
                        {scene?.statistics.tagged_heights ?? "—"} heights from
                        explicit height tags
                      </span>
                    </div>
                    {shownResult && (
                      <>
                        <h3>Latest full recomputation</h3>
                        <dl>
                          <Field label="Steady trace">
                            {(
                              shownResult.timings_s.steady_full_trace * 1000
                            ).toFixed(1)}{" "}
                            ms
                          </Field>
                          <Field label="Scene / runtime init">
                            {shownResult.timings_s.scene_build_and_imports.toFixed(
                              2,
                            )}{" "}
                            s
                          </Field>
                          <Field label="Warm-up trace">
                            {shownResult.timings_s.initial_trace_and_jit.toFixed(
                              2,
                            )}{" "}
                            s
                          </Field>
                          <Field label="Total compute">
                            {shownResult.timings_s.worker_compute_total.toFixed(
                              2,
                            )}{" "}
                            s
                          </Field>
                        </dl>
                        <p className="note">
                          One recorded run. Timings exclude API queue and
                          browser rendering. Not a speedup claim.
                        </p>
                      </>
                    )}
                  </>
                )}
              </div>
              <div className="inspector-foot">
                SCIENTIFIC STATE · VERSION 1.0
              </div>
            </aside>
          )}
        </div>
      </div>
      <footer className="city-statusbar">
        <span>
          <span className="tiny-dot" />
          {graphics ? "WebGL 2 · demand rendering" : "Initializing renderer"}
          <i />
          {quality}
          <i />
          {config ? `${(config.frequency_hz / 1e9).toFixed(1)} GHz` : "—"}
        </span>
        <a
          href="https://www.openstreetmap.org/copyright"
          target="_blank"
          rel="noreferrer"
        >
          © OpenStreetMap contributors · ODbL
        </a>
        <span title={scene?.scene_sha256}>
          SCENE {scene?.scene_sha256.slice(0, 8) ?? "—"}
        </span>
      </footer>
    </div>
  );
}
