import { workloadName } from "./workloads";
import {
  lazy,
  Suspense,
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";
import type { Scenario, Trajectory, Vehicle } from "./generated/Scenario";
import type { DynamicRun } from "./generated/DynamicRun";
import type { DynamicFrame, EntityState } from "./generated/DynamicFrame";
import type { DynamicScene } from "./generated/DynamicScene";
import {
  FrameCache,
  getRun,
  getRuns,
  getScenarios,
  getScene,
  previewScenario,
  request,
  submitScenario,
} from "./dynamic-api";
import {
  defaultLayers,
  layerNames,
  visiblePaths,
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
import { nextFrame, type DisplayClock } from "./playback";
import DynamicObjects from "./DynamicObjects";
import "./city.css";
import "./dynamic.css";
import { ShellToolbar, useBreadcrumb, useImmersivePanels, useShell } from "./shell/context";
import { param, setParams } from "./shell/router";
import { getPreferences } from "./preferences";

const Viewport = lazy(() => import("./CityViewport"));
const terminal = (run: DynamicRun) =>
  ["completed", "failed", "cancelled"].includes(run.state);
const errorMessage = (e: unknown) =>
  e instanceof Error ? e.message : String(e);
const fixed = (v: number | null | undefined, n = 2) =>
  v == null ? "Unavailable" : v.toFixed(n);
type Debug = {
  index: number;
  runId: string | null;
  cacheFrames: number;
  cacheBytes: number;
  playing: boolean;
  follow: string | null;
  frame: DynamicFrame | null;
};
declare global {
  interface Window {
    waveTwinDynamic?: () => Debug;
  }
}

function NumberField({
  label,
  value,
  onChange,
  step = 1,
}: {
  label: string;
  value: number;
  onChange: (v: number) => void;
  step?: number;
}) {
  return (
    <label className="dyn-field">
      <span>{label}</span>
      <input
        type="number"
        aria-label={label}
        step={step}
        value={value}
        onChange={(e) => {
          if (Number.isFinite(e.target.valueAsNumber))
            onChange(e.target.valueAsNumber);
        }}
      />
    </label>
  );
}

function ScenarioEditor({
  scenario,
  scene,
  change,
  save,
  busy,
}: {
  scenario: Scenario;
  scene: DynamicScene;
  change: (s: Scenario) => void;
  save: () => void;
  busy: boolean;
}) {
  const edit = (fn: (s: Scenario) => void) => {
    const copy = structuredClone(scenario);
    fn(copy);
    change(copy);
  };
  const route = (id: string, height: number): Trajectory => ({
    waypoints: scene.routes
      .find((r) => r.id === id)!
      .points_m.map((p) => ({
        position_m: [p[0], p[1], height],
        time_s: null,
      })) as Trajectory["waypoints"],
    speed_m_s: 4,
    end: "hold",
    stationary_heading_rad: 0,
    route_id: id,
  });
  const count = scenario.clock.duration_s / scenario.clock.step_s + 1;
  return (
    <fieldset disabled={busy} className="dyn-editor">
      <label className="dyn-field">
        <span>Scenario name</span>
        <input
          aria-label="Scenario name"
          value={scenario.name}
          onChange={(e) =>
            edit((s) => {
              s.name = e.target.value;
            })
          }
        />
      </label>
      <div className="dyn-two">
        <NumberField
          label="Duration (s)"
          value={scenario.clock.duration_s}
          step={0.25}
          onChange={(v) =>
            edit((s) => {
              s.clock.duration_s = v;
            })
          }
        />
        <NumberField
          label="Time step (s)"
          value={scenario.clock.step_s}
          step={0.05}
          onChange={(v) =>
            edit((s) => {
              s.clock.step_s = v;
            })
          }
        />
      </div>
      <p className="dyn-hint">
        {Number.isInteger(count) ? count : "Invalid"} inclusive frames · full
        recomputation at every timestamp. No execution-duration estimate.
      </p>
      <details open>
        <summary>
          Vehicles <b>{scenario.vehicles.length}</b>
        </summary>
        {scenario.vehicles.map((v, i) => (
          <div className="dyn-config-item" key={v.id}>
            <strong>{v.id}</strong>
            <div className="dyn-two">
              <label className="dyn-field">
                Model
                <select
                  aria-label={`${v.id} model`}
                  value={v.model}
                  onChange={(e) =>
                    edit((s) => {
                      const model = e.target.value as typeof v.model;
                      s.vehicles[i].model = model;
                      s.vehicles[i].dimensions_m =
                        model === "car"
                          ? [4.4, 1.8, 1.5]
                          : model === "van"
                            ? [4.8, 1.9, 2.4]
                            : [8, 2.2, 3.2];
                    })
                  }
                >
                  <option>car</option>
                  <option>van</option>
                  <option>bus</option>
                </select>
              </label>
              <label className="dyn-field">
                Body
                <input
                  type="color"
                  aria-label={`${v.id} color`}
                  value={v.color}
                  onChange={(e) =>
                    edit((s) => {
                      s.vehicles[i].color = e.target.value;
                    })
                  }
                />
              </label>
            </div>
            {v.trajectory.speed_m_s != null && (
              <NumberField
                label={`${v.id} speed (m/s)`}
                value={v.trajectory.speed_m_s}
                step={0.5}
                onChange={(speed) =>
                  edit((s) => {
                    s.vehicles[i].trajectory.speed_m_s = speed;
                  })
                }
              />
            )}
            {!!scene.routes.length && (
              <label className="dyn-field">
                Replace with full road route
                <select
                  aria-label={`${v.id} route`}
                  value=""
                  onChange={(e) =>
                    edit((s) => {
                      s.vehicles[i].trajectory = route(e.target.value, 0);
                    })
                  }
                >
                  <option value="">Current configured segment</option>
                  {scene.routes.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.name}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <button
              onClick={() =>
                edit((s) => {
                  s.vehicles.splice(i, 1);
                })
              }
            >
              Remove vehicle
            </button>
          </div>
        ))}
        {!!scene.routes.length && scenario.vehicles.length < 16 && (
          <button
            onClick={() =>
              edit((s) => {
                (s.vehicles as Vehicle[]).push({
                  id: `vehicle-${Date.now()}`,
                  model: "car",
                  color: "#42b8cb",
                  dimensions_m: [4.4, 1.8, 1.5],
                  material_id: "vehicle-metal",
                  trajectory: route(scene.routes[0].id, 0),
                });
              })
            }
          >
            + Add vehicle
          </button>
        )}
      </details>
      <details>
        <summary>
          Receivers <b>{scenario.receivers.length}</b>
        </summary>
        {scenario.receivers.map((r, i) => (
          <div className="dyn-config-item" key={r.id}>
            <strong>
              {r.id} · {r.kind}
            </strong>
            {r.trajectory?.speed_m_s != null && (
              <NumberField
                label={`${r.id} speed (m/s)`}
                value={r.trajectory.speed_m_s}
                step={0.25}
                onChange={(v) =>
                  edit((s) => {
                    s.receivers[i].trajectory!.speed_m_s = v;
                  })
                }
              />
            )}
            {r.kind === "mounted" ? (
              <>
                <label className="dyn-field">
                  Parent vehicle
                  <select
                    value={r.parent_vehicle_id!}
                    onChange={(e) =>
                      edit((s) => {
                        s.receivers[i].parent_vehicle_id = e.target.value;
                      })
                    }
                  >
                    {scenario.vehicles.map((v) => (
                      <option key={v.id}>{v.id}</option>
                    ))}
                  </select>
                </label>
                <NumberField
                  label={`${r.id} roof antenna U (m)`}
                  value={r.local_offset_m[2]}
                  step={0.1}
                  onChange={(v) =>
                    edit((s) => {
                      s.receivers[i].local_offset_m[2] = v;
                    })
                  }
                />
              </>
            ) : (
              <NumberField
                label={`${r.id} antenna height (m)`}
                value={r.trajectory!.waypoints[0].position_m[2]}
                step={0.1}
                onChange={(v) =>
                  edit((s) => {
                    s.receivers[i].trajectory!.waypoints.forEach((w) => {
                      w.position_m[2] = v;
                    });
                  })
                }
              />
            )}
            <p className="dyn-hint">
              Isotropic · vertical · global antenna orientation
            </p>
          </div>
        ))}
      </details>
      <details>
        <summary>Transmitter & solver</summary>
        {(["E", "N", "U"] as const).map((axis, i) => (
          <NumberField
            key={axis}
            label={`TX ${axis} (m)`}
            value={scenario.solver.entities[0].position_m[i]}
            step={0.5}
            onChange={(v) =>
              edit((s) => {
                s.solver.entities[0].position_m[i] = v;
              })
            }
          />
        ))}
        <NumberField
          label="Frequency (GHz)"
          value={scenario.solver.frequency_hz / 1e9}
          step={0.1}
          onChange={(v) =>
            edit((s) => {
              s.solver.frequency_hz = v * 1e9;
            })
          }
        />
        <NumberField
          label="TX power (dBm)"
          value={scenario.solver.transmit_power_dbm}
          onChange={(v) =>
            edit((s) => {
              s.solver.transmit_power_dbm = v;
            })
          }
        />
        <NumberField
          label="Reflection depth"
          value={scenario.solver.max_depth}
          onChange={(v) =>
            edit((s) => {
              s.solver.max_depth = v;
            })
          }
        />
        <NumberField
          label="Samples per source"
          value={scenario.solver.samples_per_src}
          step={10000}
          onChange={(v) =>
            edit((s) => {
              s.solver.samples_per_src = v;
            })
          }
        />
        <NumberField
          label="Candidate capacity"
          value={scenario.solver.max_num_paths_per_src}
          step={10000}
          onChange={(v) =>
            edit((s) => {
              s.solver.max_num_paths_per_src = v;
            })
          }
        />
        <NumberField
          label="Random seed"
          value={scenario.solver.seed}
          onChange={(v) =>
            edit((s) => {
              s.solver.seed = v;
            })
          }
        />
        {(["los", "specular_reflection"] as const).map((key) => (
          <label className="dyn-check" key={key}>
            <input
              type="checkbox"
              checked={scenario.solver[key]}
              onChange={(e) =>
                edit((s) => {
                  s.solver[key] = e.target.checked;
                })
              }
            />
            {key === "los" ? "LOS" : "Specular reflections"}
          </label>
        ))}
      </details>
      <details>
        <summary>Waypoints & advanced JSON</summary>
        <p className="dyn-hint">
          Edit timed waits, loops, independent routes, mounted offsets and
          receiver lists. Backend validation is required.
        </p>
        <textarea
          key={JSON.stringify(scenario)}
          aria-label="Scenario JSON"
          defaultValue={JSON.stringify(scenario, null, 2)}
          onBlur={(e) => {
            try {
              const input = e.target;
              void request("/scenarios/validate", JSON.parse(input.value))
                .then((data) => change(data as Scenario))
                .catch((err) => {
                  input.setCustomValidity(errorMessage(err));
                  input.reportValidity();
                });
            } catch {
              e.target.setCustomValidity("Invalid JSON");
              e.target.reportValidity();
            }
          }}
        />
      </details>
      <button className="dyn-save" onClick={save}>
        Save as new scenario
      </button>
    </fieldset>
  );
}

export default function DynamicWorkspace() {
  const prefs = getPreferences();
  const { readOnly } = useShell();
  const [catalog, setCatalog] = useState<Scenario[]>([]),
    [scenario, setScenario] = useState<Scenario | null>(null),
    [scene, setScene] = useState<DynamicScene | null>(null);
  const [run, setRun] = useState<DynamicRun | null>(null),
    [runs, setRuns] = useState<DynamicRun[]>([]),
    [frame, setFrame] = useState<DynamicFrame | null>(null),
    [next, setNext] = useState<DynamicFrame | null>(null),
    [preview, setPreview] = useState<EntityState[]>([]);
  const [index, setIndex] = useState(0),
    [playing, setPlaying] = useState(false),
    [speed, setSpeed] = useState<number>(prefs.playbackSpeed),
    [loop, setLoop] = useState(false),
    [interpolate, setInterpolate] = useState(false),
    [follow, setFollow] = useState<string | null>(null);
  const [cursor, setCursor] = useState(0);
  const [selected, setSelected] = useState<string | null>(null),
    [tab, setTab] = useState("Scenario"),
    [error, setError] = useState<string | null>(null),
    [notice, setNotice] = useState(""),
    [valid, setValid] = useState(false),
    [loading, setLoading] = useState(false),
    [live, setLive] = useState(true);
  const [left, setLeft] = useState(true),
    [right, setRight] = useState(true),
    [mode, setMode] = useState<VisualMode>("Architectural"),
    [quality, setQuality] = useState<Quality>(prefs.quality),
    [layers, setLayers] = useState(() => ({ ...defaultLayers, labels: prefs.entityLabels })),
    [routesVisible, setRoutesVisible] = useState(true),
    [adaptive, setAdaptive] = useState(true),
    [shadows, setShadows] = useState(prefs.shadows);
  const [receiver, setReceiver] = useState("all"),
    [kind, setKind] = useState<PathKind>("All"),
    [color, setColor] = useState<PathColor>("Kind"),
    [graphics, setGraphics] = useState<Graphics | null>(null);
  const [camera, setCamera] = useState<CameraCommand>({
    mode: prefs.defaultCamera,
    revision: 0,
    target: null,
    focus: false,
  });
  const [now, setNow] = useState(() => Date.now());
  const [cacheUsage, setCacheUsage] = useState({ frames: 0, bytes: 0 });
  const renderRateLabel = useRef<HTMLSpanElement>(null);
  const cache = useRef<FrameCache | null>(null),
    generation = useRef(0),
    latest = useRef<DynamicRun | null>(null);
  const clock = useRef<DisplayClock>({
    alpha: 0,
    started: 0,
    durationMs: 250,
    playing: false,
    interpolate: false,
  });
  const active = run != null && !terminal(run);
  const runId = run?.id,
    runState = run?.state;
  const closeRecording = useCallback(() => {
    generation.current++;
    cache.current?.close();
  }, []);

  const seek = useCallback(
    async (target: number, currentCache = cache.current) => {
      if (!currentCache || target < 0) return;
      const token = ++generation.current;
      setCursor(target);
      currentCache.interrupt();
      try {
        const data = await currentCache.get(target);
        if (token !== generation.current || currentCache.disposed) return;
        const available = latest.current?.frames.length ?? 0;
        const following =
          target + 1 < available ? await currentCache.get(target + 1) : null;
        if (token !== generation.current || currentCache.disposed) return;
        setFrame(data);
        setNext(following);
        setIndex(target);
        setCacheUsage({
          frames: currentCache.size,
          bytes: currentCache.byteSize,
        });
        clock.current.started = performance.now();
        clock.current.alpha = 0;
      } catch (e) {
        if (token === generation.current && !currentCache.disposed) {
          setError(errorMessage(e));
          setPlaying(false);
        }
      }
    },
    [],
  );
  const refresh = useCallback(async () => {
    const data = await getRuns();
    setRuns(data.runs);
    if (data.unavailable_runs.length)
      setError(data.unavailable_runs.join("; "));
  }, []);
  const openRun = useCallback(
    async (value: DynamicRun) => {
      setPlaying(false);
      setFollow(null);
      setSelected(null);
      setError(null);
      generation.current++;
      cache.current?.close();
      setFrame(null);
      setNext(null);
      const loadedScene = await getScene(value.scenario.scene_id);
      if (loadedScene.scene_sha256 !== value.scenario.scene_sha256)
        throw new Error(
          "Recording scene has changed; original geometry is required for aligned replay",
        );
      latest.current = value;
      setParams({ run: value.id, scenario: null });
      const current = new FrameCache(value);
      cache.current = current;
      setRun(value);
      setScenario(value.scenario);
      setScene(loadedScene);
      setFrame(null);
      setNext(null);
      setIndex(0);
      setCursor(0);
      setReceiver(value.scenario.receivers[0].id);
      setCamera((c) => ({
        ...c,
        mode: "Perspective",
        target: null,
        focus: false,
        revision: c.revision + 1,
      }));
      if (value.frames.length) await seek(0, current);
    },
    [seek],
  );
  useEffect(() => {
    let cancelled = false;
    Promise.all([getScenarios(), getRuns()])
      .then(async ([scenarios, recordings]) => {
        if (cancelled) return;
        setCatalog(scenarios);
        setRuns(recordings.runs);
        const wantedRun = param("run"),
          wantedScenario = param("scenario");
        if (wantedRun) {
          // Deep link: open the exact recording (may be older than the first page).
          let value: DynamicRun;
          try {
            value = await getRun(wantedRun);
          } catch {
            throw new Error(
              `Recording "${wantedRun}" is not available in data/dynamic-runs.`,
            );
          }
          if (!cancelled) await openRun(value);
          return;
        }
        const chosen =
          scenarios.find((s) => s.id === (wantedScenario ?? "urban-multiple")) ??
          scenarios[0];
        // Default view: newest completed recording; partial (cancelled/failed) ones stay openable from the list.
        const saved =
          recordings.runs.find((r) => r.scenario.id === chosen.id && r.state === "completed" && r.frames.length > 0) ??
          recordings.runs.find((r) => r.scenario.id === chosen.id && r.frames.length > 0);
        if (saved) await openRun(saved);
        else {
          setScenario(chosen);
          setScene(await getScene(chosen.scene_id));
        }
      })
      .catch((e) => {
        if (!cancelled) setError(errorMessage(e));
      });
    return () => {
      cancelled = true;
      closeRecording();
    };
  }, [openRun, closeRecording]);
  useEffect(() => {
    // The scenario preview is a POST validation; the GET-only evidence server refuses it.
    if (!scenario || readOnly) return;
    const abort = new AbortController();
    const timeout = setTimeout(() => {
      previewScenario(scenario, abort.signal)
        .then((data) => {
          setPreview([...data.state.entities, ...data.state.vehicles]);
          setValid(true);
        })
        .catch((e) => {
          if (!abort.signal.aborted) {
            setValid(false);
            setError(errorMessage(e));
          }
        });
    }, 300);
    return () => {
      clearTimeout(timeout);
      abort.abort();
    };
  }, [scenario, readOnly]);
  // Elapsed-time display while a submitted run initializes (B2 setup can take ~30–40 s).
  const initializing = !!run && !terminal(run) && run.frames.length === 0;
  useEffect(() => {
    if (!initializing) return;
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, [initializing]);
  useEffect(() => {
    if (
      !runId ||
      !runState ||
      ["completed", "failed", "cancelled"].includes(runState)
    )
      return;
    let stopped = false;
    let timer: ReturnType<typeof setTimeout>;
    const poll = async () => {
      try {
        const value = await getRun(runId);
        if (stopped) return;
        latest.current = value;
        if (cache.current) cache.current.run = value;
        setRun((previous) =>
          previous?.updated_at === value.updated_at &&
          previous.request === value.request
            ? previous
            : value,
        );
        if (
          live &&
          !playing &&
          value.frames.length > 0 &&
          value.frames.length - 1 !== index
        )
          await seek(value.frames.length - 1);
        if (terminal(value)) {
          await refresh();
          return;
        }
      } catch (e) {
        if (!stopped) setError("Progress connection: " + errorMessage(e));
      }
      if (!stopped) timer = setTimeout(poll, 800);
    };
    timer = setTimeout(poll, 800);
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [runId, runState, live, playing, index, seek, refresh]);
  useEffect(() => {
    clock.current.playing = playing;
    clock.current.interpolate = interpolate && mode !== "Scientific";
    clock.current.durationMs =
      ((scenario?.clock.step_s ?? 0.25) * 1000) / speed;
    clock.current.started = performance.now();
    if (!playing || !runId) return;
    const timeout = setTimeout(() => {
      const available = latest.current?.frames.length ?? 0;
      const target = nextFrame(index, available, loop);
      if (target === index) {
        setPlaying(false);
        return;
      }
      void seek(target);
    }, clock.current.durationMs);
    return () => clearTimeout(timeout);
  }, [
    playing,
    index,
    runId,
    scenario?.clock.step_s,
    speed,
    loop,
    interpolate,
    mode,
    seek,
  ]);
  useEffect(() => {
    window.waveTwinDynamic = () => ({
      index,
      runId: run?.id ?? null,
      cacheFrames: cache.current?.size ?? 0,
      cacheBytes: cache.current?.byteSize ?? 0,
      playing,
      follow,
      frame,
    });
    return () => {
      delete window.waveTwinDynamic;
    };
  }, [index, run, playing, follow, frame]);

  useEffect(() => {
    let last = performance.now(),
      count = 0;
    const timer = setInterval(() => {
      const current = window.waveTwinCity?.snapshot();
      const now = performance.now();
      if (current) {
        if (renderRateLabel.current)
          renderRateLabel.current.textContent = `Render ${Math.max(0, ((current.frames - count) * 1000) / (now - last)).toFixed(1)} callbacks/s`;
        count = current.frames;
      }
      last = now;
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  async function choose(id: string) {
    const choice = catalog.find((s) => s.id === id)!;
    setPlaying(false);
    setFollow(null);
    setSelected(null);
    setError(null);
    generation.current++;
    cache.current?.close();
    cache.current = null;
    setRun(null);
    latest.current = null;
    setFrame(null);
    setNext(null);
    setIndex(0);
    setCursor(0);
    setValid(false);
    setScenario(choice);
    setParams({ run: null, scenario: choice.id });
    setReceiver(choice.receivers[0].id);
    setScene(await getScene(choice.scene_id));
    setCamera((c) => ({
      ...c,
      mode: "Perspective",
      target: null,
      focus: false,
      revision: c.revision + 1,
    }));
  }
  function edit(value: Scenario) {
    setScenario(value);
    setValid(false);
    setError(null);
    setPlaying(false);
    setRun(null);
    latest.current = null;
    cache.current?.close();
    cache.current = null;
    generation.current++;
    setFrame(null);
    setNext(null);
    setIndex(0);
    setCursor(0);
  }
  async function start() {
    if (!scenario) return;
    setLoading(true);
    setError(null);
    try {
      const value = await submitScenario(scenario);
      await openRun(value);
      setLive(true);
      setNotice("Worker queued. Every configured frame will be computed.");
      await refresh();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setLoading(false);
    }
  }
  async function control(action: string) {
    if (!run) return;
    try {
      const value = await getRun(run.id, action);
      setRun(value);
      latest.current = value;
    } catch (e) {
      setError(errorMessage(e));
    }
  }
  async function save() {
    if (!scenario) return;
    try {
      const copy = { ...scenario, id: "scenario-" + Date.now() };
      await request("/scenarios", copy);
      setCatalog(await getScenarios());
      setScenario(copy);
      setNotice("Saved immutable scenario " + copy.id);
    } catch (e) {
      setError(errorMessage(e));
    }
  }
  function cameraMode(view: CameraView) {
    setFollow(null);
    const vehicle =
      frame?.vehicle_poses.find((p) => p.id === selected) ??
      frame?.vehicle_poses[0];
    setCamera((c) => ({
      mode: view,
      revision: c.revision + 1,
      target: view === "Street" && vehicle ? vehicle.position_m : null,
      focus: false,
      heading:
        view === "Street" && vehicle ? vehicle.orientation_rad[0] : undefined,
    }));
  }
  function focus() {
    const entity = [
      ...(frame?.vehicle_poses ?? []),
      ...(frame?.frame.entities ?? preview),
    ].find((p) => p.id === selected);
    const object = scene?.objects.find(
      (o) => o.id === selected || o.mesh_ids.includes(selected ?? ""),
    );
    const target = entity?.position_m ?? object?.center_m;
    if (target) {
      setFollow(null);
      setCamera((c) => ({
        mode: "Perspective",
        revision: c.revision + 1,
        target,
        focus: true,
        entityFocus: !!entity,
      }));
    }
  }
  function select(id: string | null) {
    setSelected(id);
    if (scenario?.receivers.some((r) => r.id === id)) setReceiver(id!);
  }
  const paths = visiblePaths(frame, receiver, kind);
  const selectedVehicle = scenario?.vehicles.find((v) => v.id === selected);
  const entity = [
    ...(frame?.vehicle_poses ?? []),
    ...(frame?.frame.entities ?? preview),
  ].find((p) => p.id === selected);
  const selectedPath = frame?.frame.paths.find((p) => p.id === selected),
    detail = frame?.path_details.find((d) => d.path_id === selected);
  const building = scene?.objects.find(
    (o) => o.id === selected || o.mesh_ids.includes(selected ?? ""),
  );
  const latestEntry = run?.frames.at(-1),
    link = frame?.links.find((l) => l.receiver_id === selected);
  const visualInterpolation = playing && interpolate && mode !== "Scientific";
  const elapsed = run?.timings_s.worker_wall_total;
  useBreadcrumb(
    scenario ? scenario.name + (run ? ` · ${run.id}` : " · not computed") : null,
  );
  useImmersivePanels([
    { open: left, set: setLeft },
    { open: right, set: setRight },
  ]);

  return (
    <div className="dynamic-app">
      <ShellToolbar>
        <span
          className="wt-badge"
          title="Every timestamp is a full Sionna recomputation; playback never starts the solver"
        >
          FULL recomputation reference
        </span>
      </ShellToolbar>
      <nav className="dyn-nav">
        {["Scenario", "Entities", "Recordings", "Display"].map((t) => (
          <button
            key={t}
            aria-label={t}
            className={tab === t ? "active" : ""}
            onClick={() => {
              setTab(t);
              setLeft(true);
            }}
          >
            <span>
              {t === "Scenario"
                ? "◇"
                : t === "Entities"
                  ? "▥"
                  : t === "Recordings"
                    ? "▤"
                    : "☷"}
            </span>
            {t}
          </button>
        ))}
      </nav>
      {error && (
        <div role="alert" className="dyn-error">
          {error}
          <button onClick={() => setError(null)} aria-label="Dismiss error">
            ×
          </button>
        </div>
      )}
      <div
        className={`dyn-workspace ${left ? "" : "no-left"} ${right ? "" : "no-right"}`}
      >
        {left && (
          <aside className="dyn-left">
            <div className="dyn-panel-title">
              {tab}
              <button
                aria-label="Collapse scenario panel"
                onClick={() => setLeft(false)}
              >
                ‹
              </button>
            </div>
            <div className="dyn-scroll">
              {tab === "Scenario" && (
                <>
                  <label className="dyn-field">
                    <span>Scene & saved scenario</span>
                    <select
                      aria-label="Choose scenario"
                      value={scenario?.id ?? ""}
                      disabled={active}
                      onChange={(e) => void choose(e.target.value)}
                    >
                      {catalog.map((s) => (
                        <option key={s.id} value={s.id}>
                          {workloadName(s)}
                        </option>
                      ))}
                    </select>
                  </label>
                  {readOnly && (
                    <p className="dyn-readonly" role="note">
                      Read-only evidence server: scenario editing, saving and
                      computation need the normal API. Recordings remain fully
                      replayable.
                    </p>
                  )}
                  {scenario && scene && (
                    <ScenarioEditor
                      {...{ scenario, scene, save }}
                      change={edit}
                      busy={active || readOnly}
                    />
                  )}
                </>
              )}
              {tab === "Entities" && (
                <>
                  <p className="dyn-kicker">AUTHORITATIVE ENTITIES</p>
                  {scenario?.vehicles.map((v) => (
                    <button
                      key={v.id}
                      className={`dyn-object ${selected === v.id ? "active" : ""}`}
                      onClick={() => select(v.id)}
                    >
                      <span style={{ color: v.color }}>▰</span>
                      <div>
                        {v.id}
                        <small>
                          {v.model} · {v.dimensions_m.join(" × ")} m
                        </small>
                      </div>
                    </button>
                  ))}
                  {scenario?.solver.entities.map((e) => (
                    <button
                      key={e.id}
                      className={`dyn-object ${selected === e.id ? "active" : ""}`}
                      onClick={() => select(e.id)}
                    >
                      <span>{e.kind === "transmitter" ? "⊙" : "⌁"}</span>
                      <div>
                        {e.id}
                        <small>{e.kind}</small>
                      </div>
                    </button>
                  ))}
                  <details>
                    <summary>{scene?.statistics.buildings} buildings</summary>
                    {scene?.objects
                      .filter((o) => o.category === "building")
                      .map((o) => (
                        <button
                          className="dyn-object"
                          key={o.id}
                          onClick={() => select(o.mesh_ids[0])}
                        >
                          {o.name}
                        </button>
                      ))}
                  </details>
                </>
              )}
              {tab === "Recordings" && (
                <>
                  <button
                    onClick={() =>
                      void refresh().catch((e) => setError(errorMessage(e)))
                    }
                  >
                    Refresh recordings
                  </button>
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
                        .catch((e) => setError(errorMessage(e)))
                    }
                  >
                    Load older recordings
                  </button>
                  <p className="dyn-hint">
                    Reopen committed frames without a solver. Incomplete
                    recordings remain explicitly labeled.
                  </p>
                  {runs.map((r) => (
                    <button
                      className={`dyn-record ${r.id === run?.id ? "active" : ""}`}
                      key={r.id}
                      disabled={active && r.id !== run?.id}
                      onClick={() =>
                        void openRun(r).catch((e) => setError(errorMessage(e)))
                      }
                    >
                      <strong>{r.scenario.name}</strong>
                      <span>
                        {r.state} · {r.frames.length}/{r.expected_frames} frames
                      </span>
                      <small>{r.id}</small>
                    </button>
                  ))}
                </>
              )}
              {tab === "Display" && (
                <>
                  <p className="dyn-kicker">DISPLAY ONLY · PHYSICS UNCHANGED</p>
                  {Object.entries(layerNames).map(([key, name]) => (
                    <label className="dyn-check" key={key}>
                      <input
                        type="checkbox"
                        checked={layers[key as keyof typeof layers]}
                        onChange={(e) =>
                          setLayers({ ...layers, [key]: e.target.checked })
                        }
                      />
                      {name}
                    </label>
                  ))}
                  <label className="dyn-check">
                    <input
                      type="checkbox"
                      checked={routesVisible}
                      onChange={(e) => setRoutesVisible(e.target.checked)}
                    />
                    Trajectory overlays
                  </label>
                  <label className="dyn-check">
                    <input
                      type="checkbox"
                      checked={adaptive}
                      onChange={(e) => setAdaptive(e.target.checked)}
                    />
                    Adaptive pixel ratio
                  </label>
                  <label className="dyn-check">
                    <input
                      type="checkbox"
                      checked={shadows}
                      onChange={(e) => setShadows(e.target.checked)}
                    />
                    Shadows
                  </label>
                  <p className="dyn-hint">
                    {graphics?.renderer ?? "Detecting browser adapter"}
                  </p>
                  <p className="dyn-hint">
                    Solver:{" "}
                    {run?.gpu_memory.name ?? "Recorded after computation"}
                  </p>
                  <p className="dyn-hint">
                    Resident replay cache: {cacheUsage.frames}/3 frames ·{" "}
                    {(cacheUsage.bytes / 1024).toFixed(0)} KiB
                  </p>
                </>
              )}
            </div>
            <div className="dyn-panel-foot">
              One geometry source.
              <br />
              Recorded poses and genuine paths.
            </div>
          </aside>
        )}
        <main className="dyn-main">
          <div className="dyn-title">
            <div>
              <span className="dyn-kicker">
                DYNAMIC SIMULATION /{" "}
                {scenario?.purpose === "research"
                  ? "BENGALURU"
                  : "ANALYTICAL FIXTURE"}
              </span>
              <h1>{scenario?.name ?? "Opening local recordings…"}</h1>
            </div>
            <div>
              <button
                aria-label="Toggle scenario panel"
                onClick={() => setLeft(!left)}
              >
                ◧
              </button>
              <button
                aria-label="Toggle inspector"
                onClick={() => setRight(!right)}
              >
                ◨
              </button>
            </div>
          </div>
          <div className="dyn-toolbar">
            <div>
              {(["Perspective", "Top-down", "Street"] as CameraView[]).map(
                (view) => (
                  <button
                    key={view}
                    className={camera.mode === view && !follow ? "active" : ""}
                    onClick={() => cameraMode(view)}
                  >
                    {view}
                  </button>
                ),
              )}
              <button
                onClick={() => cameraMode("Perspective")}
                title="Fit and reset camera"
              >
                Fit / reset
              </button>
              {follow && (
                <button
                  className="active"
                  onClick={() => {
                    setFollow(null);
                  }}
                >
                  Exit follow
                </button>
              )}
            </div>
            <div>
              <select
                aria-label="Rendering style"
                value={mode}
                onChange={(e) => setMode(e.target.value as VisualMode)}
              >
                <option>Architectural</option>
                <option>Scientific</option>
                <option>Materials</option>
              </select>
              <select
                aria-label="Rendering quality"
                value={quality}
                onChange={(e) => setQuality(e.target.value as Quality)}
              >
                <option>Performance</option>
                <option>Balanced</option>
                <option>Ultra</option>
              </select>
            </div>
          </div>
          <div className="dyn-viewport">
            {scene && scenario && (
              <Suspense
                fallback={
                  <div className="boot-message">Loading 3D renderer…</div>
                }
              >
                <Viewport
                  scene={scene}
                  entities={scenario.solver.entities}
                  result={visualInterpolation ? null : frame}
                  {...{
                    mode,
                    quality,
                    shadows,
                    layers,
                    camera,
                    selected,
                    receiver,
                  }}
                  pathKind={kind}
                  pathColorMode={color}
                  onSelect={select}
                  onReady={setGraphics}
                  hideRadioModels
                  measuring={playing}
                >
                  <DynamicObjects
                    {...{
                      scenario,
                      frame,
                      next,
                      clock,
                      selected,
                      follow,
                      adaptive,
                      quality,
                      preview,
                    }}
                    scientific={mode === "Scientific" || layers.solver}
                    routes={routesVisible}
                    labels={layers.labels}
                    radiosVisible={layers.entities}
                    onSelect={select}
                  />
                </Viewport>
              </Suspense>
            )}
            <div className="dyn-scene-caption">
              {scene?.statistics.buildings ?? 0} buildings ·{" "}
              {scenario?.vehicles.length ?? 0} vehicles ·{" "}
              {scenario?.receivers.length ?? 0} receivers
            </div>
            <div
              className={`dyn-state-caption ${visualInterpolation ? "interpolated" : ""}`}
            >
              {visualInterpolation
                ? "VISUAL INTERPOLATION · computed paths hidden"
                : frame
                  ? `EXACT COMPUTED STATE · t = ${frame.frame.simulation_time_s.toFixed(2)} s`
                  : "CONFIGURATION PREVIEW · no solver results"}
              {follow && <span>Following {follow}</span>}
            </div>
          </div>
          <section className="dyn-computation">
            <div>
              <strong>
                <i className={active ? "busy" : ""} />
                {run ? run.state.toUpperCase() : "Ready to configure"}
              </strong>
              <small>
                {run?.request
                  ? `${run.request} requested · takes effect at next frame boundary`
                  : (run?.stage ?? notice ?? "No computation started")}
              </small>
              {run?.error && <small className="dyn-failure">{run.error}</small>}
            </div>
            <div className="dyn-compute-controls">
              {active ? (
                <>
                  <button
                    onClick={() =>
                      void control(
                        run.state === "paused" || run.request === "pause"
                          ? "resume"
                          : "pause",
                      )
                    }
                  >
                    {run.state === "paused" || run.request === "pause"
                      ? "Resume computation"
                      : "Pause computation"}
                  </button>
                  <button
                    onClick={() => void control("cancel")}
                    disabled={run.request === "cancel"}
                  >
                    Cancel computation
                  </button>
                </>
              ) : (
                <button
                  className="primary"
                  onClick={() => void start()}
                  disabled={!valid || loading || readOnly}
                  title={
                    readOnly
                      ? "Read-only evidence server: start the normal API to compute scenarios"
                      : undefined
                  }
                >
                  {loading ? "Submitting…" : "▶ Compute scenario"}
                </button>
              )}
            </div>
          </section>
          {run && (
            <div className="dyn-progress">
              <progress value={run.frames.length} max={run.expected_frames} />
              <span>
                {run.frames.length}/{run.expected_frames} frames
              </span>
              <span>
                {latestEntry
                  ? `Latest computed: ${latestEntry.path_count} paths · ${latestEntry.los_count} LOS · ${latestEntry.path_count - latestEntry.los_count} reflected`
                  : initializing
                    ? `Initializing worker and scene (${run.stage ?? "starting"}) · ${Math.max(0, (now - Date.parse(run.created_at)) / 1000).toFixed(0)} s since submission; no progress percentage is available during native setup`
                    : "No frames recorded"}
              </span>
              <span ref={renderRateLabel}>Rendering rate pending</span>
              <span>
                Latest solve{" "}
                {fixed(
                  (latestEntry?.timings_s
                    .full_trace_including_lazy_acceleration_update ?? 0) * 1000,
                  1,
                )}{" "}
                ms
              </span>
              <span>Compute elapsed {fixed(elapsed, 1)} s</span>
              <span>
                {elapsed && run.frames.length
                  ? `${(run.frames.length / elapsed).toFixed(2)} solver frames/s incl. setup`
                  : "Throughput unavailable"}
              </span>
            </div>
          )}
          <section className="dyn-playback" aria-label="Recorded playback">
            <div className="dyn-playback-head">
              <strong>RECORDED PLAYBACK</strong>
              <span>
                Frame {frame ? index + 1 : 0} / {run?.frames.length ?? 0} ·{" "}
                {fixed(frame?.frame.simulation_time_s)} s
              </span>
              <label>
                <input
                  type="checkbox"
                  checked={live}
                  onChange={(e) => setLive(e.target.checked)}
                />{" "}
                Follow latest during computation
              </label>
            </div>
            <input
              className="dyn-timeline"
              type="range"
              aria-label="Playback timeline"
              min={0}
              max={Math.max(0, (run?.frames.length ?? 1) - 1)}
              value={cursor}
              disabled={!frame}
              onChange={(e) => {
                setPlaying(false);
                setLive(false);
                void seek(Number(e.target.value));
              }}
            />
            <div className="dyn-playback-buttons">
              <div>
                <button
                  aria-label="Restart playback"
                  disabled={!frame}
                  onClick={() => {
                    setPlaying(false);
                    setLive(false);
                    void seek(0);
                  }}
                >
                  ↤
                </button>
                <button
                  aria-label="Previous frame"
                  disabled={!frame || index === 0}
                  onClick={() => {
                    setPlaying(false);
                    setLive(false);
                    void seek(cursor - 1);
                  }}
                >
                  ‹
                </button>
                <button
                  className="primary"
                  disabled={!frame}
                  onClick={() => {
                    setLive(false);
                    if (!playing && index === (run?.frames.length ?? 1) - 1)
                      void seek(0);
                    setPlaying(!playing);
                  }}
                >
                  {playing ? "Pause playback" : "Play recording"}
                </button>
                <button
                  aria-label="Next frame"
                  disabled={!frame || index + 1 >= (run?.frames.length ?? 0)}
                  onClick={() => {
                    setPlaying(false);
                    setLive(false);
                    void seek(cursor + 1);
                  }}
                >
                  ›
                </button>
                <select
                  aria-label="Playback speed"
                  value={speed}
                  onChange={(e) => setSpeed(Number(e.target.value))}
                >
                  {[0.25, 0.5, 1, 2, 4].map((s) => (
                    <option key={s} value={s}>
                      {s}×
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label>
                  <input
                    type="checkbox"
                    checked={loop}
                    onChange={(e) => setLoop(e.target.checked)}
                  />{" "}
                  Loop
                </label>
                <label>
                  <input
                    type="checkbox"
                    checked={interpolate}
                    onChange={(e) => setInterpolate(e.target.checked)}
                  />{" "}
                  Smooth visual motion
                </label>
              </div>
            </div>
            <small>
              Seeking reads stored frames. Exact inspection preserves scientific
              poses, paths and coefficients. Smooth motion hides paths;
              scientific mode stays exact.
            </small>
          </section>
          <section className="dyn-paths">
            <div className="dyn-path-toolbar">
              <strong>
                Propagation <b>{paths.length}</b>
              </strong>
              <select
                aria-label="Path receiver"
                value={receiver}
                onChange={(e) => setReceiver(e.target.value)}
              >
                <option value="all">All receivers</option>
                {scenario?.receivers.map((r) => (
                  <option key={r.id}>{r.id}</option>
                ))}
              </select>
              <select
                aria-label="Path type"
                value={kind}
                onChange={(e) => setKind(e.target.value as PathKind)}
              >
                <option>All</option>
                <option>LOS</option>
                <option>Reflected</option>
              </select>
              <select
                aria-label="Path color"
                value={color}
                onChange={(e) => setColor(e.target.value as PathColor)}
              >
                <option>Kind</option>
                <option>Gain</option>
                <option>Delay</option>
              </select>
              <span>
                {color === "Kind"
                  ? "━ LOS   ┄ Reflection"
                  : color === "Gain"
                    ? "Blue → amber: low → high gain"
                    : "Blue → amber: short → long delay"}
              </span>
            </div>
            <div className="dyn-path-list">
              {paths.slice(0, 150).map((p) => (
                <button
                  key={p.id}
                  className={selected === p.id ? "active" : ""}
                  onClick={() => select(p.id)}
                >
                  <span>
                    {p.receiver_id} · {p.id.split("-").at(-1)}
                  </span>
                  <span>{p.kind === "los" ? "LOS" : "REFLECTED"}</span>
                  <span>{(p.delay_s * 1e9).toFixed(2)} ns</span>
                  <span>
                    {
                      frame?.events.current.find((e) => e.path_id === p.id)
                        ?.state
                    }
                  </span>
                </button>
              ))}
              {!paths.length && (
                <p>
                  {frame
                    ? "No paths found for this frame and filter within the configured model/budget."
                    : "Run or open a recording to inspect genuine computed paths."}
                </p>
              )}
              {paths.length > 150 && (
                <p>
                  Showing first 150 rows; full frame is available through
                  export/API.
                </p>
              )}
            </div>
          </section>
        </main>
        {right && (
          <aside className="dyn-right">
            <div className="dyn-panel-title">
              Inspector
              <button
                aria-label="Collapse inspector"
                onClick={() => setRight(false)}
              >
                ›
              </button>
            </div>
            <div className="dyn-scroll">
              <span className="dyn-kicker">
                {selectedVehicle
                  ? "MOVING RF OBSTACLE"
                  : selectedPath
                    ? "FULL RECOMPUTATION PATH"
                    : entity
                      ? entity.kind.toUpperCase()
                      : building
                        ? "GEOGRAPHIC OBJECT"
                        : "RECORDING CONTEXT"}
              </span>
              <h2>{selected ?? "A dynamic urban reference."}</h2>
              {entity && (
                <>
                  <div className="dyn-inspector-model">
                    {selectedVehicle
                      ? selectedVehicle.model.toUpperCase()
                      : entity.kind === "transmitter"
                        ? "TX"
                        : "RX"}
                  </div>
                  <dl>
                    <dt>Position · ENU metres</dt>
                    <dd>
                      {entity.position_m.map((p) => p.toFixed(3)).join(", ")}
                    </dd>
                    <dt>Heading</dt>
                    <dd>
                      {((entity.orientation_rad[0] * 180) / Math.PI).toFixed(2)}
                      ° from east toward north
                    </dd>
                    {selectedVehicle && (
                      <>
                        <dt>RF geometry</dt>
                        <dd>
                          Closed cuboid ·{" "}
                          {selectedVehicle.dimensions_m.join(" × ")} m
                        </dd>
                        <dt>Material</dt>
                        <dd>Homogeneous ITU metal assumption</dd>
                        <dt>Route / motion</dt>
                        <dd>
                          {selectedVehicle.trajectory.route_id ??
                            "Configured ENU waypoints"}
                        </dd>
                        <dt>Visual detail</dt>
                        <dd>
                          Body, cabin, glazing, wheels, lamps. Decorative detail
                          does not alter RF geometry.
                        </dd>
                      </>
                    )}
                    {!selectedVehicle && (
                      <>
                        <dt>Antenna</dt>
                        <dd>Isotropic · vertical · global orientation</dd>
                        <dt>Carrier</dt>
                        <dd>
                          {(scenario?.solver.frequency_hz ?? 0) / 1e9} GHz
                        </dd>
                      </>
                    )}
                    {link && (
                      <>
                        <dt>Computed link</dt>
                        <dd>
                          {link.path_count} paths · {link.los_count} LOS
                        </dd>
                        <dt>Coherent power</dt>
                        <dd>{fixed(link.coherent_power_dbm)} dBm</dd>
                        <dt>Incoherent power</dt>
                        <dd>{fixed(link.incoherent_power_dbm)} dBm</dd>
                      </>
                    )}
                  </dl>
                  <button className="dyn-wide" onClick={focus}>
                    Focus entity
                  </button>
                  {entity.kind !== "transmitter" && (
                    <button
                      className="dyn-wide primary"
                      onClick={() => {
                        setCamera((c) => ({
                          ...c,
                          mode: "Perspective",
                          revision: c.revision + 1,
                        }));
                        setFollow(entity.id);
                      }}
                    >
                      Follow {entity.kind}
                    </button>
                  )}
                </>
              )}
              {selectedPath && (
                <>
                  <dl>
                    <dt>Type</dt>
                    <dd>{selectedPath.kind}</dd>
                    <dt>Distance</dt>
                    <dd>{fixed(detail?.length_m, 4)} m</dd>
                    <dt>Delay</dt>
                    <dd>{fixed(selectedPath.delay_s * 1e9, 4)} ns</dd>
                    <dt>Gain</dt>
                    <dd>{fixed(detail?.gain_db)} dB</dd>
                    <dt>Complex coefficient</dt>
                    <dd>
                      {selectedPath.coefficient_real.toExponential(5)} + j(
                      {selectedPath.coefficient_imag.toExponential(5)})
                    </dd>
                    <dt>Interactions</dt>
                    <dd>
                      {selectedPath.interaction_object_ids.join(" → ") ||
                        "Direct"}
                    </dd>
                    <dt>Materials</dt>
                    <dd>{detail?.material_ids.join(" → ") || "None"}</dd>
                    <dt>Observed correspondence</dt>
                    <dd>
                      {
                        frame?.events.current.find(
                          (e) => e.path_id === selected,
                        )?.state
                      }{" "}
                      · not reused
                    </dd>
                  </dl>
                  {selectedPath.vertices_m.map((v, i) => (
                    <p className="dyn-hint" key={i}>
                      {i}: {v.map((x) => x.toFixed(4)).join(", ")}
                    </p>
                  ))}
                </>
              )}
              {building && !entity && !selectedPath && (
                <>
                  <dl>
                    <dt>Source</dt>
                    <dd>OpenStreetMap {building.osm_id}</dd>
                    <dt>Height</dt>
                    <dd>
                      {building.height_m} m · {building.height_method}
                    </dd>
                    <dt>Material assumption</dt>
                    <dd>{building.material_assumption}</dd>
                  </dl>
                  <button onClick={focus}>Focus building</button>
                </>
              )}
              {!entity && !selectedPath && !building && (
                <>
                  <p className="dyn-hint">
                    Full Sionna tracing at each authoritative timestamp.
                    Playback does not start the solver.
                  </p>
                  <div className="dyn-stat-grid">
                    <div>
                      <b>{scenario?.vehicles.length ?? 0}</b>Vehicles
                    </div>
                    <div>
                      <b>{scenario?.receivers.length ?? 0}</b>Receivers
                    </div>
                    <div>
                      <b>{scene?.statistics.buildings ?? 0}</b>Buildings
                    </div>
                    <div>
                      <b>{run?.frames.length ?? 0}</b>Recorded frames
                    </div>
                  </div>
                  <dl>
                    <dt>Scene</dt>
                    <dd>{scenario?.scene_id}</dd>
                    <dt>Simulation step</dt>
                    <dd>{scenario?.clock.step_s} s</dd>
                    <dt>Run status</dt>
                    <dd>{run?.state ?? "No recording selected"}</dd>
                    <dt>Storage</dt>
                    <dd>
                      {run
                        ? `${run.frames.reduce((n, f) => n + f.bytes, 0).toLocaleString()} frame bytes`
                        : "No frames"}
                    </dd>
                    <dt>Correspondence</dt>
                    <dd>
                      Ordered object + primitive topology. Ambiguities are
                      explicit; array indices are not track IDs.
                    </dd>
                    <dt>Scientific limits</dt>
                    <dd>
                      LOS/specular only, finite sampling, modeled
                      heights/materials, no physical calibration or Doppler.
                    </dd>
                  </dl>
                </>
              )}
              {frame && (
                <button
                  className="dyn-wide"
                  onClick={() => {
                    const url = URL.createObjectURL(
                      new Blob([JSON.stringify(frame, null, 2)], {
                        type: "application/json",
                      }),
                    );
                    const a = document.createElement("a");
                    a.href = url;
                    a.download = `${run!.id}-frame-${index}.json`;
                    a.click();
                    setTimeout(() => URL.revokeObjectURL(url), 1000);
                  }}
                >
                  Export exact frame JSON
                </button>
              )}
            </div>
            <div className="dyn-panel-foot">
              Simulation / rendering / playback clocks are separate.
            </div>
          </aside>
        )}
      </div>
      <footer className="dyn-footer">
        <span>
          ● Local only · {graphics?.webgl.split(" ")[0] ?? "WebGL"} · {quality}
        </span>
        <span>{scene?.attribution}</span>
        <span>{run?.id ?? "Configuration preview"}</span>
      </footer>
    </div>
  );
}
