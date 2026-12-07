import { useEffect, useMemo, useRef, useState } from "react";
import ExperimentResults from "./ExperimentResults";
import { api, type ExperimentSummary, type Study } from "./shell/app-api";
import { ShellToolbar, useBreadcrumb } from "./shell/context";
import { param, setParams } from "./shell/router";
import { Button, Collapsible, ErrorMessage, Hint, Loading, Status } from "./shell/ui";
import { fmt, stateTone } from "./shell/format";
import "./experiments.css";

type Trial = { id: string; variant: string; backend: string; groups: string[]; split: string; realization: string; repeat: number; scene: string; receivers: number; state: string; frames: number; expected_frames: number; process_wall_s: number | null; error: string | null };
type Facets = { variants: string[]; backends: string[]; scenes: string[]; groups: string[]; splits: string[]; receivers: number[]; repeats: number[] };
type Detail = { id: string; description: string; state: string; total: number; filtered_total: number; facets: Facets; role: string; completed: number; failed: number; trials: Trial[]; plan_sha256: string; frequency_offsets_hz: number[]; updated_at: string | null };
type Filters = { variant: string; backend: string; scene: string; group: string; split: string; receivers: string; repeat: string; q: string };
const EMPTY: Filters = { variant: "", backend: "", scene: "", group: "", split: "", receivers: "", repeat: "", q: "" };
const ORDER = ["primary", "excluded", "pilot", "auxiliary-hold4", "auxiliary-coverage"];
const ROLE_LABEL: Record<string, string> = {
  primary: "Primary · final inference",
  excluded: "Excluded · timing-affected",
  pilot: "Planning pilot",
  "auxiliary-hold4": "Auxiliary · HOLD-4",
  "auxiliary-coverage": "Auxiliary · native coverage",
};
const SCENE: Record<string, string> = { "bengaluru-indiranagar-300": "B1", "bengaluru-indiranagar-1200": "B2" };

function query(identity: string, offset: number, f: Filters, limit = 50) {
  const p = new URLSearchParams({ offset: String(offset), limit: String(limit) });
  for (const [k, v] of Object.entries(f)) if (v) p.set(k, v);
  return `/api/experiments/${identity}?${p}`;
}
async function get<T>(url: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(url, { signal });
  if (!response.ok) throw new Error(`Local experiment API returned HTTP ${response.status}`);
  return response.json() as Promise<T>;
}

export default function ExperimentWorkspace() {
  const [experiments, setExperiments] = useState<ExperimentSummary[]>([]);
  const [studies, setStudies] = useState<Study[]>([]);
  const [kernelAttempts, setKernelAttempts] = useState<{ attempt: string; exit_code: number | null }[]>([]);
  const [identity, setIdentity] = useState(() => param("plan") ?? "p9-final-v2");
  const [detail, setDetail] = useState<Detail | null>(null);
  const [offset, setOffset] = useState(0);
  const [filters, setFilters] = useState<Filters>(EMPTY);
  const [selected, setSelected] = useState(() => param("trial") ?? "");
  const [configuration, setConfiguration] = useState<unknown>(null);
  const [error, setError] = useState<string | null>(null);
  const [exporting, setExporting] = useState(false);
  const [reload, setReload] = useState(0);
  useBreadcrumb(identity ? identity + (selected ? ` · ${selected}` : "") : null);
  useEffect(() => {
    const controller = new AbortController();
    Promise.all([api.experiments(controller.signal), api.auxiliary(controller.signal)])
      .then(([list, aux]) => {
        setExperiments([...list.experiments].sort((a, b) => ORDER.indexOf(a.role) - ORDER.indexOf(b.role)));
        setStudies(aux.studies);
        setKernelAttempts(aux.kernel ?? []);
      })
      .catch((e: unknown) => !controller.signal.aborted && setError(e instanceof Error ? e.message : String(e)));
    return () => controller.abort();
  }, [reload]);
  useEffect(() => {
    if (!identity) return;
    const controller = new AbortController();
    get<Detail>(query(identity, offset, filters), controller.signal)
      .then((next) => {
        if (!Array.isArray(next.trials) || next.id !== identity) throw new Error("Invalid experiment detail");
        setDetail(next);
        setError(null);
      })
      .catch((e: unknown) => !controller.signal.aborted && setError(e instanceof Error ? e.message : String(e)));
    return () => controller.abort();
  }, [identity, offset, filters, reload]);
  useEffect(() => {
    if (!identity || !selected) return;
    const controller = new AbortController();
    get<unknown>(`/api/experiments/${identity}/trials/${selected}`, controller.signal)
      .then(setConfiguration)
      .catch((e: unknown) => !controller.signal.aborted && setError(e instanceof Error ? e.message : String(e)));
    return () => controller.abort();
  }, [identity, selected]);
  // The inspector sits below the trial table: bring it into view when a trial is opened
  // (Inspect button or a ?trial= deep link) and again when its record arrives.
  const inspector = useRef<HTMLElement>(null);
  useEffect(() => {
    if (selected) inspector.current?.scrollIntoView({ block: "start" });
  }, [selected, configuration]);
  const current = experiments.find((e) => e.id === identity);
  const facets = detail?.facets;
  const setFilter = (k: keyof Filters, v: string) => {
    setFilters((f) => ({ ...f, [k]: v }));
    setOffset(0);
  };
  const choose = (id: string) => {
    // Re-selecting the open plan keeps its loaded detail (clearing it would not trigger a reload).
    if (id === identity) {
      setParams({ plan: id });
      return;
    }
    setIdentity(id);
    setOffset(0);
    setDetail(null);
    setSelected("");
    setConfiguration(null);
    setFilters(EMPTY);
    setParams({ plan: id, trial: null });
  };
  async function exportCsv() {
    // Reproducible export: every trial matching the server-side filters, all pages, with the plan hash.
    if (!detail) return;
    setExporting(true);
    try {
      const rows: Trial[] = [];
      for (let o = 0; o < detail.filtered_total; o += 100) rows.push(...(await get<Detail>(query(identity, o, filters, 100))).trials);
      const header = ["plan", "plan_sha256", "trial", "method", "backend", "scene", "receivers", "groups", "split", "realization", "repeat", "state", "frames", "expected_frames", "process_wall_s"];
      const lines = rows.map((t) => [identity, detail.plan_sha256, t.id, t.variant, t.backend, t.scene, t.receivers, t.groups.join(" "), t.split, t.realization, t.repeat, t.state, t.frames, t.expected_frames, t.process_wall_s ?? ""]);
      const text = [header, ...lines].map((l) => l.map((x) => `"${String(x).replaceAll('"', '""')}"`).join(",")).join("\n");
      const url = URL.createObjectURL(new Blob([text], { type: "text/csv;charset=utf-8" }));
      const a = document.createElement("a");
      a.href = url;
      a.download = `${identity}-trials${Object.values(filters).some(Boolean) ? "-filtered" : ""}.csv`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setExporting(false);
    }
  }
  const record = configuration as { configuration?: { variant?: string; groups?: string[]; split?: string; realization?: string; repeat?: number; request?: { scenario?: { scene_id?: string; receivers?: unknown[]; clock?: { frame_count?: number; step_s?: number } }; method?: { id?: string }; execution?: { backend?: string } | null } }; progress?: { state?: string; frames?: number; process_wall_s?: number; attempt?: string } } | null;
  const active = useMemo(() => Object.entries(filters).filter(([, v]) => v).length, [filters]);
  return (
    <div className="experiment-app">
      <ShellToolbar>
        <span className="wt-badge" title="This workspace never starts, reruns or deletes trials">
          Sealed evidence · read-only
        </span>
        {identity && (
          <a className="wt-btn" href={`/api/experiments/${identity}/plan`}>
            Export frozen plan
          </a>
        )}
      </ShellToolbar>
      <main className="experiment-layout">
        <aside className="experiment-library">
          <p className="experiment-eyebrow">LOCAL EVIDENCE</p>
          <h1>Experiment library</h1>
          <p>Frozen configurations and recorded execution. Opening this page never starts, reruns or deletes a simulation.</p>
          {experiments.length === 0 && !error && <Loading>Reading experiment manifests…</Loading>}
          {experiments.map((e) => (
            <button key={e.id} className={identity === e.id ? "selected" : ""} onClick={() => choose(e.id)}>
              <strong>{e.id}</strong>
              <em className={`exp-role ${e.role}`}>{ROLE_LABEL[e.role] ?? e.role}</em>
              <span>
                {e.state} · {e.completed}/{e.planned} trials · {e.frames.toLocaleString()} frames
              </span>
              <progress value={e.completed} max={e.planned} aria-label={`${e.id} completion`} />
            </button>
          ))}
          {studies.length > 0 && (
            <section className="experiment-aux">
              <p className="experiment-eyebrow">AUXILIARY STUDIES</p>
              {studies.map((s) => (
                <div key={s.id}>
                  <strong>{s.id}</strong>
                  <em className={`exp-role ${s.role}`}>{ROLE_LABEL[s.role] ?? s.role}</em>
                  <span>{s.available ? `${s.state} · ${s.succeeded}/${s.runs} runs succeeded` : "Not found"}</span>
                  <small>{s.note}</small>
                </div>
              ))}
              <div>
                <strong>Kernel microbenchmark</strong>
                <em className="exp-role auxiliary-hold4">Operation-level benchmark</em>
                <span>
                  {kernelAttempts.map((k) => `${k.attempt}: ${k.exit_code === 0 ? "completed" : `failed (exit ${k.exit_code})`}`).join(" · ") || "No attempts recorded"}
                </span>
                <small>a001 failed before any measurement (encoding defect) and is preserved; a002 is the measurement. See GPU Profiler.</small>
              </div>
            </section>
          )}
          <p className="experiment-note">Pilot and excluded plans stay visible for audit. Their presence does not make them final research evidence.</p>
        </aside>
        <section className="experiment-content">
          <div className="experiment-title">
            <div>
              <p className="experiment-eyebrow">SCIENTIFIC EVALUATION</p>
              <h2>{identity || "Select an experiment"}</h2>
              {current && <p className="experiment-note">{current.role_note}. {current.description}</p>}
            </div>
          </div>
          {error && <ErrorMessage error={error} retry={() => setReload((r) => r + 1)} />}
          {current?.role === "excluded" && (
            <p className="exp-warning" role="note">
              Excluded plan: preserved for audit only. Its timings must not be combined with the corrected p9-final-v2 comparisons.
            </p>
          )}
          {!detail && identity && !error && <Loading>Reading frozen plan and progress…</Loading>}
          {detail && (
            <>
              <div className="experiment-metrics">
                <div>
                  <span>Execution state</span>
                  <strong>{detail.state}</strong>
                </div>
                <div>
                  <span>Completed trials</span>
                  <strong>
                    {detail.completed} / {detail.total}
                  </strong>
                </div>
                <div>
                  <span>Failed trials</span>
                  <strong>{detail.failed}</strong>
                </div>
                <div>
                  <span>Channel offsets</span>
                  <strong>{detail.frequency_offsets_hz.map((x) => x / 1e6).join(", ")} MHz</strong>
                </div>
              </div>
              <p className="experiment-note">Complete process time includes startup, initialization, computation, serialization and shutdown. Frame count is not the number of independent statistical samples.</p>
              <div className="exp-filters" aria-label="Trial filters">
                {(
                  [
                    ["group", "Experiment group", facets?.groups],
                    ["variant", "Method", facets?.variants],
                    ["backend", "Backend", facets?.backends],
                    ["scene", "Scene", facets?.scenes],
                    ["receivers", "Receivers", facets?.receivers],
                    ["split", "Split", facets?.splits],
                    ["repeat", "Repeat", facets?.repeats],
                  ] as const
                ).map(([key, label, options]) => (
                  <label key={key} className="wt-field">
                    {label}
                    <select aria-label={`Filter ${label}`} value={filters[key]} onChange={(e) => setFilter(key, e.target.value)}>
                      <option value="">All</option>
                      {(options ?? []).map((o) => (
                        <option key={String(o)} value={String(o)}>
                          {key === "scene" ? `${SCENE[String(o)] ?? ""} ${o}` : String(o)}
                        </option>
                      ))}
                    </select>
                  </label>
                ))}
                <label className="wt-field exp-search">
                  Search trial, method, realization
                  <input aria-label="Search trials" value={filters.q} onChange={(e) => setFilter("q", e.target.value)} placeholder="e.g. t0253, heldout, ADAPT-b6" />
                </label>
                <div className="exp-filter-actions">
                  <Button disabled={!active} onClick={() => { setFilters(EMPTY); setOffset(0); }}>
                    Clear filters
                  </Button>
                  <Button onClick={() => void exportCsv()} disabled={exporting || detail.filtered_total === 0} icon="download">
                    {exporting ? "Exporting…" : "Export CSV"}
                  </Button>
                  <Hint>Exports every trial matching the filters (all pages) with the frozen plan hash, so the selection is reproducible.</Hint>
                </div>
              </div>
              <div className="experiment-table">
                <table>
                  <thead>
                    <tr>
                      <th>Trial</th>
                      <th>Method / backend</th>
                      <th>Scene / receivers</th>
                      <th>Evaluation</th>
                      <th>State</th>
                      <th className="num">Frames</th>
                      <th className="num">Process time</th>
                    </tr>
                  </thead>
                  <tbody>
                    {detail.trials.map((t) => (
                      <tr key={t.id} className={selected === t.id ? "selected" : ""}>
                        <td>
                          <button aria-label={`Inspect ${t.id}`} onClick={() => { setSelected(t.id); setConfiguration(null); setParams({ plan: identity, trial: t.id }); }}>
                            {t.id}
                          </button>
                        </td>
                        <td>
                          {t.variant}
                          <small>{t.backend}</small>
                        </td>
                        <td>
                          {SCENE[t.scene] ?? t.scene}
                          <small>
                            {t.receivers} receiver{t.receivers > 1 ? "s" : ""}
                          </small>
                        </td>
                        <td>
                          {t.groups.join(" · ")}
                          <small>
                            {t.split} · {t.realization} · repeat {t.repeat}
                          </small>
                        </td>
                        <td>
                          <Status tone={stateTone(t.state)}>{t.state}</Status>
                          {t.error && <small>{t.error}</small>}
                        </td>
                        <td className="num">
                          {t.frames}/{t.expected_frames}
                        </td>
                        <td className="num">{t.process_wall_s == null ? "—" : `${t.process_wall_s.toFixed(3)} s`}</td>
                      </tr>
                    ))}
                    {detail.trials.length === 0 && (
                      <tr>
                        <td colSpan={7}>No trial matches these filters.</td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
              <div className="experiment-pagination">
                <button disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - 50))}>
                  Previous
                </button>
                <span>
                  {detail.filtered_total === 0
                    ? "No matching trials"
                    : `Trials ${offset + 1}–${Math.min(offset + 50, detail.filtered_total)} of ${detail.filtered_total}${detail.filtered_total !== detail.total ? ` matching (${detail.total} planned)` : ""}`}
                </span>
                <button disabled={offset + 50 >= detail.filtered_total} onClick={() => setOffset(offset + 50)}>
                  Next
                </button>
              </div>
              <Collapsible title="Frozen configuration identity">
                <code>{detail.plan_sha256}</code>
                <p>Last recorded update: {fmt.date(detail.updated_at)}</p>
              </Collapsible>
            </>
          )}
          {selected && (
            <section ref={inspector} className="experiment-inspector" aria-label="Trial inspector">
              <h3>Trial {selected} · configuration and execution record</h3>
              {!record ? (
                <Loading>Loading record…</Loading>
              ) : (
                <dl className="wt-kv">
                  <dt>Method</dt>
                  <dd>{record.configuration?.variant ?? "—"} ({record.configuration?.request?.method?.id ?? "—"})</dd>
                  <dt>Backend</dt>
                  <dd>{record.configuration?.request?.execution?.backend ?? "REFERENCE"}</dd>
                  <dt>Scene</dt>
                  <dd>{record.configuration?.request?.scenario?.scene_id ?? "—"}</dd>
                  <dt>Receivers</dt>
                  <dd>{record.configuration?.request?.scenario?.receivers?.length ?? "—"}</dd>
                  <dt>Groups / split</dt>
                  <dd>
                    {record.configuration?.groups?.join(", ")} · {record.configuration?.split}
                  </dd>
                  <dt>Realization / repeat</dt>
                  <dd>
                    {record.configuration?.realization} · {record.configuration?.repeat}
                  </dd>
                  <dt>Recorded state</dt>
                  <dd>
                    {record.progress?.state ?? "not started"} · {record.progress?.frames ?? 0} frames · {record.progress?.process_wall_s == null ? "process time unavailable" : `${record.progress.process_wall_s.toFixed(3)} s process`}
                  </dd>
                </dl>
              )}
              <p>Authoritative recorded settings, monitoring samples and errors. Device telemetry is system-wide.</p>
              <Collapsible title="Complete JSON record">
                <pre>{configuration ? JSON.stringify(configuration, null, 2) : "Loading record…"}</pre>
              </Collapsible>
            </section>
          )}
          {identity && <ExperimentResults key={identity} identity={identity} />}
        </section>
      </main>
    </div>
  );
}
