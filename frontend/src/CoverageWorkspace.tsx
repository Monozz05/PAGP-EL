import { useEffect, useMemo, useState } from "react";
import CityViewport, { type CameraCommand } from "./CityViewport";
import CoverageLayer, { CoverageVehicles } from "./CoverageLayer";
import { defaultLayers } from "./city-geometry";
import { GpuProfiler } from "./GpuProfiler";
import { ShellToolbar, useBreadcrumb, useImmersivePanels, useShell } from "./shell/context";
import { param, setParams } from "./shell/router";
import { getPreferences } from "./preferences";
import {
  json,
  loadMap,
  values,
  palette,
  type Config,
  type Run,
  type Loaded,
} from "./coverage";
import "./coverage.css";
const initial: Config = {
  schema_version: "7.0",
  scene_id: "bengaluru-indiranagar-300",
  source_kind: "static",
  source_run: null,
  source_frame: 0,
  center_m: [2, 2.5],
  size_m: [332, 331],
  height_m: 1.5,
  cell_size_m: 5,
  samples_per_tx: 100000,
  seed: 42,
  max_depth: 1,
  los: true,
  specular_reflection: true,
  frequency_hz: 3.5e9,
  transmitters: [],
  antenna: "single_isotropic_vertical",
  receiver: "ideal_matched_noncoherent_cell_average",
};
const fmt = (n: number | null | undefined) =>
  n == null || !Number.isFinite(n) ? "Unavailable" : n.toPrecision(5);
export default function CoverageWorkspace() {
  const { readOnly } = useShell();
  const [config, setConfig] = useState(initial),
    [runs, setRuns] = useState<Run[]>([]),
    [id, setIdState] = useState(() => param("map") ?? ""),
    [map, setMap] = useState<Loaded | null>(null),
    [job, setJob] = useState<Run | null>(null),
    [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [metric, setMetric] = useState("rss"),
    [tx, setTx] = useState(0),
    [opacity, setOpacity] = useState(0.68),
    [outdoor, setOutdoor] = useState(true),
    [project, setProject] = useState(false),
    [overlay, setOverlay] = useState(true),
    [classic, setClassic] = useState(false),
    [automatic, setAutomatic] = useState(true),
    [low, setLow] = useState(-110),
    [high, setHigh] = useState(-45),
    [selected, setSelected] = useState<number | null>(null),
    [panels, setPanels] = useState(true),
    [profiler, setProfiler] = useState(false),
    [other, setOther] = useState(""),
    [comparison, setComparison] = useState<unknown>(null),
    [stats, setStats] = useState<Record<string, number | string | null> | null>(
      null,
    ),
    [threshold, setThreshold] = useState(-90),
    [txText, setTxText] = useState(""),
    [elapsed, setElapsed] = useState(0);
  const [camera, setCamera] = useState<CameraCommand>({
    mode: param("camera") === "top" ? "Top-down" : getPreferences().defaultCamera,
    revision: 0,
    target: null,
    focus: false,
  });
  const update = (v: Partial<Config>) => setConfig((c) => ({ ...c, ...v }));
  const setId = (value: string) => {
    setIdState(value);
    setParams({ map: value || null });
  };
  useEffect(() => {
    const a = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      try {
        const r = await json<{ runs: Run[]; errors: string[] }>(
          "/api/coverage",
          { signal: a.signal },
        );
        setRuns(r.runs);
        if (!id && r.runs.some((r) => r.state === "completed"))
          setIdState(r.runs.find((r) => r.state === "completed")!.id);
        let j: Run | undefined;
        if (id) {
          // A deep-linked map may be older than the 100 most recent listed runs.
          j =
            r.runs.find((r) => r.id === id) ??
            (await json<Run>(`/api/coverage/${encodeURIComponent(id)}`, {
              signal: a.signal,
            }).catch(() => undefined));
          if (j) {
            setJob(j);
            setElapsed((Date.now() - Date.parse(j.created_at)) / 1000);
          } else if (!a.signal.aborted)
            setError(`Coverage map "${id}" is not available in data/coverage-runs.`);
        }
        // Poll quickly only while a job is active; idle maps need no frequent refresh.
        const busy = r.runs.some((x) => !["completed", "failed", "cancelled"].includes(x.state));
        if (!a.signal.aborted) timer = setTimeout(poll, busy ? 1200 : 15000);
        return;
      } catch (e) {
        if (!a.signal.aborted) setError(String(e));
      }
      if (!a.signal.aborted) timer = setTimeout(poll, 5000);
    }
    void poll();
    return () => {
      a.abort();
      clearTimeout(timer);
    };
  }, [id]);
  const completed = job?.state === "completed" && job.id === id;
  useEffect(() => {
    if (!completed || !id) return;
    const a = new AbortController();
    loadMap(id, a.signal)
      .then((m) => {
        setMap(m);
        setCamera((old) => ({
          ...old,
          revision: old.revision + 1,
          focus: m.view.scene.kind === "compatibility_fixture",
        }));
        setConfig(m.result.config);
        setTxText(JSON.stringify(m.result.config.transmitters));
        setOverlay(true);
        setSelected(null);
        setTx(0);
        setError("");
      })
      .catch((e) => {
        if (!a.signal.aborted) setError(String(e));
      });
    return () => a.abort();
  }, [id, completed]);
  useEffect(() => {
    if (!map) return;
    const a = new AbortController();
    const mode =
      metric === "total"
        ? "total"
        : metric === "strongest" || metric === "assignment"
          ? "strongest"
          : "individual";
    json<Record<string, number | string | null>>(
      `/api/coverage/${map.result.id}/statistics?tx=${tx}&mode=${mode}&outdoor=${outdoor}&threshold=${threshold}`,
      { signal: a.signal },
    )
      .then(setStats)
      .catch((e) => {
        if (!a.signal.aborted) setError(String(e));
      });
    return () => a.abort();
  }, [map, tx, metric, outdoor, threshold]);
  const data = useMemo(
    () => (map ? values(map, metric, tx) : new Float64Array()),
    [map, metric, tx],
  );
  const range = useMemo(() => {
    let min = Infinity,
      max = -Infinity;
    for (let i = 0; i < data.length; i++)
      if (
        Number.isFinite(data[i]) &&
        map!.mask[i] & 2 &&
        (!outdoor || map!.mask[i] & 1)
      ) {
        min = Math.min(min, data[i]);
        max = Math.max(max, data[i]);
      }
    return min === Infinity ? [-110, -45] : [min, max === min ? max + 1 : max];
  }, [data, map, outdoor]);
  const min = metric === "assignment" ? 0 : automatic ? range[0] : low,
    max =
      metric === "assignment"
        ? Math.max(1, (map?.result.shape[0] ?? 1) - 1)
        : automatic
          ? range[1]
          : Math.max(low + 0.01, high);
  async function generate() {
    if (submitting) return;
    setSubmitting(true);
    try {
      setError("");
      setOverlay(false);
      const c = {
        ...config,
        transmitters: txText.trim() ? JSON.parse(txText) : [],
      };
      const r = await json<Run>("/api/coverage", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(c),
      });
      setJob(r);
      setRuns((old) => [r, ...old.filter((run) => run.id !== r.id)]);
      setId(r.id);
      setOverlay(false);
    } catch (e) {
      setError(String(e));
    } finally {
      setSubmitting(false);
    }
  }
  const view = useMemo(() => {
    if (!map) return null;
    if (map.view.scene.kind !== "compatibility_fixture") return map.view;
    const c = map.result.config;
    return {
      ...map.view,
      extent_m: [
        c.center_m[0] - c.size_m[0] / 2,
        c.center_m[1] - c.size_m[1] / 2,
        c.center_m[0] + c.size_m[0] / 2,
        c.center_m[1] + c.size_m[1] / 2,
      ] as [number, number, number, number],
    };
  }, [map]);
  const entities = useMemo(
    () =>
      map
        ? map.result.config.transmitters.map((t) => ({
            id: t.id,
            kind: "transmitter" as const,
            position_m: t.position_m,
            orientation_rad: [0, 0, 0] as [number, number, number],
          }))
        : [],
    [map],
  );
  const shown = map && map.result.id === id && completed;
  useBreadcrumb(
    map
      ? `${map.result.config.scene_id.endsWith("1200") ? "B2" : map.result.config.scene_id.endsWith("300") ? "B1" : map.result.config.scene_id} · ${map.result.id}`
      : id || null,
  );
  useImmersivePanels([{ open: panels, set: setPanels }]);
  const c = map?.result.config,
    cols = map?.result.shape[2] ?? 1,
    row = selected === null ? 0 : Math.floor(selected / cols),
    col = selected === null ? 0 : selected % cols;
  const gain =
      map && selected !== null
        ? map.gain[tx * map.mask.length + selected]
        : null,
    watts =
      gain === null || !c
        ? null
        : gain * 10 ** ((c.transmitters[tx].power_dbm - 30) / 10);
  const unit =
    metric === "gain"
      ? "dB"
      : metric === "assignment"
        ? "transmitter index"
        : "dBm";
  return (
    <main className={`coverage-app ${panels ? "" : "collapsed"}`}>
      <ShellToolbar>
        <span className="wt-badge" title="Native Sionna RadioMapSolver; independent of the incremental point-link methods">
          Native Sionna radio maps · not incremental
        </span>
        <button className="wt-btn" onClick={() => setProfiler(true)}>
          Map execution profile
        </button>
        <button className="wt-btn" aria-pressed={!panels} onClick={() => setPanels(!panels)}>
          {panels ? "Collapse panels" : "Show panels"}
        </button>
      </ShellToolbar>
      {panels && (
        <aside className="coverage-config">
          <small>SPATIAL RADIO MAPS</small>
          <h2>Configure coverage</h2>
          <p>Native Sionna / 3.5 GHz</p>
          <label>
            Scene
            <select
              value={config.scene_id}
              onChange={(e) => {
                const urban = e.target.value.includes("bengaluru");
                update({
                  scene_id: e.target.value,
                  center_m: e.target.value.endsWith("1200")
                    ? [0, 0]
                    : urban
                      ? [2, 2.5]
                      : [0, 0],
                  size_m: e.target.value.endsWith("1200")
                    ? [1000, 1000]
                    : urban
                      ? [332, 331]
                      : [40, 30],
                });
              }}
            >
              <option value="bengaluru-indiranagar-300">
                Indiranagar / 332 x 331 m
              </option>
              <option value="bengaluru-indiranagar-1200">
                B2 Indiranagar / 1 km x 1 km analysis
              </option>
              <option value="dynamic-free-space">Controlled free space</option>
              <option value="dynamic-reflection">
                Controlled planar reflection
              </option>
              <option value="dynamic-obstruction">
                Controlled obstruction snapshot
              </option>
            </select>
          </label>
          <label>
            Snapshot source
            <select
              value={config.source_kind}
              onChange={(e) =>
                update({
                  source_kind: e.target.value as Config["source_kind"],
                  source_run: e.target.value === "static" ? null : "",
                })
              }
            >
              <option value="static">Static scene</option>
              <option value="research">Recorded research frame</option>
              <option value="dynamic">Recorded dynamic frame</option>
            </select>
          </label>
          {config.source_kind !== "static" && (
            <>
              <label>
                Saved run identity
                <input
                  value={config.source_run ?? ""}
                  onChange={(e) => update({ source_run: e.target.value })}
                />
              </label>
              <label>
                Source frame
                <input
                  type="number"
                  min="0"
                  max="239"
                  value={config.source_frame}
                  onChange={(e) => update({ source_frame: +e.target.value })}
                />
              </label>
              <p>
                Restores recorded vehicle geometry. No automatic playback
                recomputation.
              </p>
            </>
          )}
          <label>
            Resolution
            <select
              value={config.cell_size_m}
              onChange={(e) => update({ cell_size_m: +e.target.value })}
            >
              {[
                [10, "Draft"],
                [5, "Preview"],
                [2, "Detailed"],
                [1, "High"],
                [0.5, "Ultra"],
              ].map(([n, l]) => (
                <option key={n} value={n}>
                  {l} / {n} m
                </option>
              ))}
            </select>
          </label>
          <label>
            Measurement height (m)
            <input
              type="number"
              min=".5"
              max="100"
              step=".5"
              value={config.height_m}
              onChange={(e) => update({ height_m: +e.target.value })}
            />
          </label>
          <div className="coverage-presets">
            {[1, 1.5, 3, 5, 10].map((h) => (
              <button key={h} onClick={() => update({ height_m: h })}>
                {h} m
              </button>
            ))}
          </div>
          <label>
            Samples per transmitter
            <select
              value={config.samples_per_tx}
              onChange={(e) => update({ samples_per_tx: +e.target.value })}
            >
              {[10000, 100000, 500000, 1000000, 2000000].map((n) => (
                <option key={n}>{n}</option>
              ))}
            </select>
          </label>
          <label>
            Reflection depth
            <select
              value={config.max_depth}
              onChange={(e) => update({ max_depth: +e.target.value })}
            >
              <option value="0">0 / direct only</option>
              <option value="1">1 / static specular</option>
            </select>
          </label>
          <details>
            <summary>Advanced configuration</summary>
            <label>
              Seed
              <input
                type="number"
                value={config.seed}
                onChange={(e) => update({ seed: +e.target.value })}
              />
            </label>
            <label>
              <input
                type="checkbox"
                checked={config.los}
                onChange={(e) => update({ los: e.target.checked })}
              />{" "}
              LOS
            </label>
            <label>
              <input
                type="checkbox"
                checked={config.specular_reflection}
                onChange={(e) =>
                  update({ specular_reflection: e.target.checked })
                }
              />{" "}
              Specular reflection
            </label>
            {[0, 1].map((i) => (
              <label key={i}>
                Extent {i === 0 ? "east" : "north"} (m)
                <input
                  type="number"
                  value={config.size_m[i]}
                  onChange={(e) => {
                    const size: [number, number] = [...config.size_m];
                    size[i] = +e.target.value;
                    update({ size_m: size });
                  }}
                />
              </label>
            ))}
            <label>
              Transmitters JSON (blank restores defaults)
              <textarea
                value={txText}
                onChange={(e) => setTxText(e.target.value)}
                placeholder='[{"id":"tx-01","position_m":[0,0,8],"power_dbm":30}]'
              />
            </label>
          </details>
          <p>
            {Math.ceil(config.size_m[1] / config.cell_size_m)} rows x{" "}
            {Math.ceil(config.size_m[0] / config.cell_size_m)} columns. Limits:
            2M transmitter-cells; 4M total samples. Resolution does not
            establish accuracy.
          </p>
          {readOnly && (
            <p role="note">
              Read-only evidence server: generating maps needs the normal API.
              Saved maps remain fully inspectable.
            </p>
          )}
          <button
            className="primary"
            disabled={submitting || readOnly}
            title={readOnly ? "Unavailable on the read-only evidence server" : "Queue an explicit, cached native coverage job"}
            onClick={() => void generate()}
          >
            {submitting ? "Preparing coverage job..." : "Generate coverage"}
          </button>
          <label>
            Saved map
            <select
              aria-label="Saved map"
              value={id}
              onChange={(e) => {
                setId(e.target.value);
                setOverlay(true);
              }}
            >
              <option value="">Choose a recording</option>
              {runs.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.id} / {r.state}
                </option>
              ))}
            </select>
          </label>
          {job && (
            <div className="coverage-job">
              <b>{job.stage}</b>
              {!["completed", "failed", "cancelled"].includes(job.state) && (
                <>
                  <p>Elapsed {elapsed.toFixed(0)} s / indeterminate</p>
                  <button
                    onClick={() =>
                      void json(`/api/coverage/${id}/cancel`, {
                        method: "POST",
                      }).catch((e) => setError(String(e)))
                    }
                  >
                    Request boundary cancellation
                  </button>
                </>
              )}
              {job.error && <p role="alert">{job.error}</p>}
            </div>
          )}
        </aside>
      )}
      <section className="coverage-viewport">
        {error && (
          <p className="coverage-error" role="alert">
            {error}
          </p>
        )}
        <div className="coverage-toolbar">
          {(["Perspective", "Top-down", "Street"] as const).map((mode) => (
            <button
              key={mode}
              onClick={() =>
                setCamera({
                  mode,
                  revision: camera.revision + 1,
                  target: null,
                  focus: map?.view.scene.kind === "compatibility_fixture",
                })
              }
            >
              {mode}
            </button>
          ))}
          <label>
            <input
              type="checkbox"
              checked={overlay}
              onChange={(e) => setOverlay(e.target.checked)}
            />{" "}
            Coverage overlay
          </label>
        </div>
        {map ? (
          <CityViewport
            scene={view!}
            entities={entities}
            result={null}
            mode="Architectural"
            quality="Balanced"
            shadows={false}
            layers={{ ...defaultLayers, paths: false, labels: false }}
            camera={camera}
            selected={null}
            receiver=""
            pathKind="All"
            pathColorMode="Kind"
            onSelect={() => {}}
            onReady={() => {}}
          >
            <CoverageVehicles map={map} />
            {shown && overlay && (
              <CoverageLayer
                map={map}
                values={data}
                min={min}
                max={max}
                opacity={opacity}
                outdoor={outdoor}
                project={project}
                classic={classic}
                selected={selected}
                onSelect={setSelected}
              />
            )}
          </CityViewport>
        ) : (
          <div className="coverage-empty">
            <h1>Coverage Analysis</h1>
            <p>Generate a radio map or open a saved result.</p>
          </div>
        )}
        {map && (
          <div className="coverage-legend">
            <b>
              {metric === "gain"
                ? "Path gain"
                : metric === "assignment"
                  ? "Strongest transmitter"
                  : metric === "total"
                    ? "Total incoherent power"
                    : metric === "strongest"
                      ? "Strongest received power"
                      : "Received signal strength"}{" "}
              / {unit}
            </b>
            {metric === "assignment" ? (
              <div className="ticks">
                {c?.transmitters.map((t, i) => (
                  <span
                    key={t.id}
                    style={{
                      borderTop: `8px solid rgb(${palette(i / Math.max(1, c.transmitters.length - 1), classic).join(",")})`,
                      paddingTop: 6,
                    }}
                  >
                    {t.id}
                  </span>
                ))}
              </div>
            ) : (
              <>
                <div className={classic ? "ramp classic" : "ramp"} />
                <div className="ticks">
                  {[0, 0.25, 0.5, 0.75, 1].map((t) => (
                    <span key={t}>{(min + t * (max - min)).toFixed(1)}</span>
                  ))}
                </div>
              </>
            )}
            <small>
              {metric === "assignment" &&
                c?.transmitters.map((t, i) => `${i}: ${t.id}`).join(" / ")}
              <br />
              Gray: zero / unavailable log value. Nearest cells; no
              interpolation.
              <br />
              {project ? "Ground projection of" : "Measurement plane at"}{" "}
              {c?.height_m} m / {c?.cell_size_m} m cells
              <br />
              {map.result.source
                ? `Locked snapshot: ${map.result.source.run} / frame ${map.result.source.frame}`
                : "Static scene"}
              {!shown ? " ? Different job selected: overlay hidden" : ""}
            </small>
          </div>
        )}
      </section>
      {panels && (
        <aside className="coverage-inspector">
          <small>MAP & CELL INSPECTOR</small>
          <h2>Spatial measurements</h2>
          <label>
            Metric
            <select aria-label="Metric" value={metric} onChange={(e) => setMetric(e.target.value)}>
              <option value="rss">Received power</option>
              <option value="gain">Path gain</option>
              <option value="strongest">Strongest transmitter power</option>
              <option value="assignment">Strongest transmitter identity</option>
              <option value="total">Total incoherent power</option>
            </select>
          </label>
          <label>
            Transmitter
            <select value={tx} onChange={(e) => setTx(+e.target.value)}>
              {c?.transmitters.map((t, i) => (
                <option key={t.id} value={i}>
                  {t.id} / {t.power_dbm} dBm
                </option>
              ))}
            </select>
          </label>
          <label>
            Opacity
            <input
              aria-label="Coverage opacity"
              type="range"
              min=".1"
              max="1"
              step=".05"
              value={opacity}
              onChange={(e) => setOpacity(+e.target.value)}
            />
          </label>
          <label>
            <input
              type="checkbox"
              checked={outdoor}
              onChange={(e) => setOutdoor(e.target.checked)}
            />{" "}
            Outdoor footprint exclusion
          </label>
          <label>
            <input
              type="checkbox"
              checked={project}
              onChange={(e) => setProject(e.target.checked)}
            />{" "}
            Ground-projected presentation
          </label>
          <label>
            <input
              type="checkbox"
              checked={classic}
              onChange={(e) => setClassic(e.target.checked)}
            />{" "}
            Classic RF palette
          </label>
          <label>
            <input
              type="checkbox"
              checked={automatic}
              onChange={(e) => setAutomatic(e.target.checked)}
            />{" "}
            Automatic colour range
          </label>
          {!automatic && (
            <div className="range">
              <label>
                Minimum
                <input
                  type="number"
                  value={low}
                  onChange={(e) => setLow(+e.target.value)}
                />
              </label>
              <label>
                Maximum
                <input
                  type="number"
                  value={high}
                  onChange={(e) => setHigh(+e.target.value)}
                />
              </label>
            </div>
          )}
          <section>
            <h3>Selected discrete cell</h3>
            {selected === null ? (
              <p>Click the measurement plane to inspect raw data.</p>
            ) : (
              <dl data-testid="coverage-cell">
                <dt>Row / column</dt>
                <dd>
                  {row} / {col}
                </dd>
                <dt>East / north / height (m)</dt>
                <dd>
                  {fmt(
                    c!.center_m[0] + (col + 0.5 - cols / 2) * c!.cell_size_m,
                  )}{" "}
                  /{" "}
                  {fmt(
                    c!.center_m[1] +
                      (row + 0.5 - map!.result.shape[1] / 2) * c!.cell_size_m,
                  )}{" "}
                  / {c!.height_m}
                </dd>
                <dt>Linear gain / dB</dt>
                <dd>
                  {fmt(gain)} /{" "}
                  {fmt(
                    gain !== null && gain > 0 ? 10 * Math.log10(gain) : null,
                  )}
                </dd>
                <dt>Power W / dBm</dt>
                <dd>
                  {fmt(watts)} /{" "}
                  {fmt(
                    watts !== null && watts > 0
                      ? 10 * Math.log10(1000 * watts)
                      : null,
                  )}
                </dd>
                <dt>Validity</dt>
                <dd>
                  {map!.status[tx * map!.mask.length + selected] === 0
                    ? "Positive estimate"
                    : map!.status[tx * map!.mask.length + selected] === 1
                      ? "Zero estimate; log undefined"
                      : "Numerical failure"}
                </dd>
                <dt>Cell dimensions</dt>
                <dd>
                  {c!.cell_size_m} x {c!.cell_size_m} m
                </dd>
                <dt>Metric value</dt>
                <dd>
                  {fmt(data[selected])} {unit}
                </dd>
              </dl>
            )}
          </section>
          <details open>
            <summary>Coverage statistics</summary>
            <label>
              Threshold (dBm)
              <input
                type="number"
                value={threshold}
                onChange={(e) => setThreshold(+e.target.value)}
              />
            </label>
            {stats && (
              <dl>
                {Object.entries(stats)
                  .filter(([k]) => k !== "denominator")
                  .map(([k, v]) => (
                    <div key={k}>
                      <dt>{k.replaceAll("_", " ")}</dt>
                      <dd>
                        {typeof v === "number"
                          ? k.endsWith("_cells") && Number.isInteger(v)
                            ? v.toLocaleString()
                            : fmt(v)
                          : typeof v === "object" && v !== null
                            ? JSON.stringify(v)
                            : (v ?? "Unavailable")}
                      </dd>
                    </div>
                  ))}
              </dl>
            )}
            <small>{stats?.denominator}</small>
          </details>
          <details>
            <summary>Comparison & exports</summary>
            <p>
              Disable automatic range for a common fixed scale across saved
              maps. Comparison requires matching grids and transmitter
              definitions.
            </p>
            <select
              aria-label="Comparison map"
              value={other}
              onChange={(e) => setOther(e.target.value)}
            >
              <option value="">Choose comparison</option>
              {runs
                .filter((r) => r.state === "completed" && r.id !== id)
                .map((r) => (
                  <option key={r.id}>{r.id}</option>
                ))}
            </select>
            <button
              disabled={!other || !shown}
              onClick={() =>
                void json(`/api/coverage/${id}/compare/${other}`)
                  .then(setComparison)
                  .catch((e) => setError(String(e)))
              }
            >
              Compare numerical maps
            </button>
            {comparison !== null && (
              <pre>{JSON.stringify(comparison, null, 2)}</pre>
            )}
            {map && (
              <div className="coverage-exports">
                {other && (
                  <a
                    href={`/api/coverage/${map.result.id}/compare/${other}`}
                    download="coverage-comparison.json"
                  >
                    Comparison JSON
                  </a>
                )}
                <a href={`/api/coverage/${map.result.id}/file/arrays.npz`}>
                  Numerical NPZ
                </a>
                <a href={`/api/coverage/${map.result.id}/export.csv`}>
                  Coordinate CSV
                </a>
                <a
                  href={`/api/coverage/${map.result.id}/result`}
                  download="coverage-metadata.json"
                >
                  Configuration, statistics & timings
                </a>
                <button
                  onClick={() => {
                    const a = document.createElement("a");
                    const canvas = document.createElement("canvas");
                    canvas.width = map.result.shape[2];
                    canvas.height = map.result.shape[1];
                    const ctx = canvas.getContext("2d")!;
                    const image = ctx.createImageData(
                      canvas.width,
                      canvas.height,
                    );
                    for (let i = 0; i < data.length; i++) {
                      const j =
                        ((canvas.height - 1 - Math.floor(i / canvas.width)) *
                          canvas.width +
                          (i % canvas.width)) *
                        4;
                      const valid =
                        Number.isFinite(data[i]) &&
                        map.mask[i] & 2 &&
                        (!outdoor || map.mask[i] & 1);
                      image.data.set(
                        [
                          ...palette((data[i] - min) / (max - min), classic),
                          valid ? 255 : 0,
                        ],
                        j,
                      );
                    }
                    ctx.putImageData(image, 0, 0);
                    a.href = canvas.toDataURL("image/png");
                    a.download = map.result.id + "-" + metric + "-north-up.png";
                    a.click();
                  }}
                >
                  Export discrete map PNG
                </button>
              </div>
            )}
          </details>
          <details>
            <summary>Scientific assumptions & timing</summary>
            {map?.result.assumptions.map((a) => (
              <p key={a}>{a}</p>
            ))}
            <pre>{JSON.stringify(map?.result.timings_s, null, 2)}</pre>
            <p>
              Verified binary transfer and parsing: {map?.transferMs.toFixed(1)}{" "}
              ms. No custom CUDA speedup claim.
            </p>
          </details>
        </aside>
      )}
      {profiler && (
        <GpuProfiler
          execution={null}
          onClose={() => setProfiler(false)}
          coverage={map?.result}
        />
      )}
    </main>
  );
}
