import { lazy, Suspense, useEffect, useState } from "react";

const ExperimentReplay = lazy(() => import("./ExperimentReplay"));
const ExperimentPublication = lazy(() => import("./ExperimentPublication"));

type Quantity = { value: number | null; unavailable_reason: string | null };
type Row = { trial_id: string; variant: string; backend: string; scene_id: string; split: string; groups: string[]; realization: string; repeat: number; scenario_sha256: string; process_wall_s: number; channel_nmse: Quantity | null; matched_coefficient_nmse: Quantity | null; path_recall: Quantity | null; missing_path_frames: number | null; full_calls: number };
type Snapshot = { available: boolean; reason?: string; complete?: boolean; completed_trials?: number; frames?: number; snapshot?: string; source_sha256?: string; trials?: Row[] };
const value = (q: Quantity | null) => q?.value == null ? "Undefined" : q.value.toExponential(3);
const key = (r: Row) => `${r.scenario_sha256}:${r.repeat}`;

export default function ExperimentResults({ identity }: { identity: string }) {
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selection, setSelection] = useState("");
  const [filter, setFilter] = useState("");
  const [replay, setReplay] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      try {
        const response = await fetch(`/api/experiments/${identity}/results`, { signal: controller.signal });
        if (!response.ok) throw new Error(`Results API returned HTTP ${response.status}`);
        const result = await response.json() as Snapshot;
        if (typeof result.available !== "boolean" || (result.available && !Array.isArray(result.trials))) throw new Error("Invalid analysis snapshot");
        setSnapshot(result); setError(null);
      } catch (e) {
        if (!controller.signal.aborted) setError(e instanceof Error ? e.message : String(e));
      } finally {
        if (!controller.signal.aborted) timer = setTimeout(() => void poll(), 15000);
      }
    }
    void poll();
    return () => { controller.abort(); clearTimeout(timer); };
  }, [identity]);
  const rows = snapshot?.trials ?? [];
  const populations = Array.from(new Map(rows.map(r => [key(r), r])).values());
  const selectedKey = selection || (populations[0] ? key(populations[0]) : "");
  const paired = rows.filter(r => key(r) === selectedKey);
  const maximum = Math.max(0, ...paired.map(r => r.process_wall_s));
  const filtered = rows.filter(r => [r.variant, r.backend, r.scene_id, r.realization, r.split, ...r.groups].join(" ").toLowerCase().includes(filter.toLowerCase()));
  function download() {
    const header = ["trial", "method", "backend", "scenario", "repeat", "process_s", "channel_nmse", "missing_path_frames"];
    const lines = filtered.map(r => [r.trial_id, r.variant, r.backend, r.realization, r.repeat, r.process_wall_s, r.channel_nmse?.value ?? "", r.missing_path_frames ?? ""]);
    const text = [header, ...lines].map(line => line.map(x => `"${String(x).replaceAll('"', '""')}"`).join(",")).join("\n");
    const url = URL.createObjectURL(new Blob([text], { type: "text/csv;charset=utf-8" }));
    const anchor = document.createElement("a"); anchor.href = url; anchor.download = `${identity}-filtered-results.csv`; anchor.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return <section className="experiment-results"><p className="experiment-eyebrow">VERIFIED OFFLINE ANALYSIS</p><h2>Recorded results</h2>
    {error && <p role="alert">{error}</p>}
    {!snapshot?.available ? <p>{snapshot?.reason ?? "Reading analysis availability…"}</p> : <>
      <p className="experiment-note">{snapshot.complete ? "Matrix analysis" : "INTERIM — incomplete matrix"} · {snapshot.completed_trials} verified trials · {snapshot.frames} frames · snapshot {snapshot.snapshot}. Numerical comparisons, not field validation.</p>
      <label className="experiment-filter">Compare one physical realization and repeat<select value={selectedKey} onChange={e => setSelection(e.target.value)}>{populations.map(r => <option key={key(r)} value={key(r)}>{r.realization} · repeat {r.repeat}</option>)}</select></label>
      <svg role="img" aria-label="Complete process time for exactly paired trials" viewBox={`0 0 680 ${Math.max(70, paired.length * 28 + 35)}`} className="experiment-cost-chart">
        <text x="230" y="16" fill="#b8cbd9" fontSize="12">Complete process time, seconds (zero baseline)</text>
        {paired.map((r, i) => <g key={r.trial_id}><text x="0" y={i * 28 + 43} fill="#c8d9e7" fontSize="12">{r.variant} / {r.backend}</text><rect x="230" y={i * 28 + 29} width={maximum ? 340 * r.process_wall_s / maximum : 0} height="18" fill="#459f99" /><text x="580" y={i * 28 + 43} fill="#c8d9e7" fontSize="12">{r.process_wall_s.toFixed(3)} s</text></g>)}
      </svg>
      <p className="experiment-note">Individual runs; no confidence intervals implied. Includes all FULL fallbacks. CPU/CUDA denote custom visibility backends; FULL uses Sionna CUDA. Workstation activity was not isolated.</p>
      <div className="experiment-title"><label className="experiment-filter">Filter all analyzed trials<input value={filter} onChange={e => setFilter(e.target.value)} placeholder="Method, backend, scene, group or held_out" /></label><button onClick={download}>Export filtered CSV</button></div>
      <div className="experiment-table experiment-results-table"><table><thead><tr><th>Trial / realization</th><th>Method</th><th>All-path channel NMSE</th><th>Matched coefficient NMSE</th><th>Path recall</th><th>Missing path-frames</th><th>FULL calls</th></tr></thead><tbody>{filtered.map(r => <tr key={r.trial_id}><td><button onClick={() => setReplay(r.trial_id)}>View {r.trial_id} in 3D</button><small>{r.realization} · repeat {r.repeat}</small></td><td>{r.variant}<small>{r.backend}</small></td><td title={r.channel_nmse?.unavailable_reason ?? ""}>{value(r.channel_nmse)}</td><td title={r.matched_coefficient_nmse?.unavailable_reason ?? ""}>{value(r.matched_coefficient_nmse)}</td><td title={r.path_recall?.unavailable_reason ?? ""}>{value(r.path_recall)}</td><td>{r.missing_path_frames ?? "Undefined"}</td><td>{r.full_calls}</td></tr>)}</tbody></table></div>
      {replay && <Suspense fallback={<p>Loading recorded city?</p>}><ExperimentReplay key={replay} identity={identity} trial={replay} /></Suspense>}
      <details><summary>Analysis source identity</summary><code>{snapshot.source_sha256}</code></details>
      {snapshot.complete && <Suspense fallback={<p>Loading final publication…</p>}><ExperimentPublication identity={identity} /></Suspense>}
    </>}
  </section>;
}
