import { TimingChart } from "../GpuProfiler";
import { useGpuEvidence } from "../gpu-evidence";
import { api, type KernelRow } from "../shell/app-api";
import { ShellToolbar } from "../shell/context";
import { claimTone } from "../shell/evidence";
import { href } from "../shell/router";
import { DataTable, ErrorMessage, Link, Loading, Metric, Notice, Panel, Status } from "../shell/ui";
import { fmt } from "../shell/format";
import { useLoad } from "../shell/useLoad";

const ms = (s: number) => `${(s * 1000).toFixed(3)} ms`;

export default function GpuWorkspace() {
  const { telemetry, library, selected, setSelected, error } = useGpuEvidence();
  const kernels = useLoad("kernels", api.kernels);
  const claims = useLoad("claims", api.claims);
  const status = useLoad("status", api.status);
  const report = library?.reports.find((r) => r.id === selected);
  const k = kernels.data && kernels.data.available ? kernels.data : null;
  return (
    <div className="wt-page gpu-page">
      <ShellToolbar>
        <span className="wt-badge" title="AUTO backend selection is not offered">
          AUTO backend unavailable
        </span>
      </ShellToolbar>
      <header className="wt-page-head">
        <div>
          <p className="wt-eyebrow">Compute</p>
          <h1>GPU Profiler</h1>
          <p>
            Live device sensors, the recorded kernel microbenchmark and historical benchmark reports. Operation-level kernel time is not frame time or application
            latency; per-frame execution diagnostics are in each recording (Simulation Lab → Frame execution profile).
          </p>
        </div>
      </header>
      <Panel
        title={telemetry?.device ?? "Device sensors"}
        eyebrow="Live · device-wide · every 5 s while this page is open"
        actions={<Status tone={telemetry ? "ok" : error ? "bad" : "neutral"}>{telemetry ? `Sampled ${fmt.date(telemetry.sampled_at)}` : error ? "Unavailable" : "Reading"}</Status>}
      >
        {error && <ErrorMessage error={error} />}
        <div className="wt-metrics">
          {(
            [
              ["Memory in use", telemetry?.memory_used_mb, "MiB"],
              ["Memory capacity", telemetry?.memory_total_mb, "MiB"],
              ["Utilization", telemetry?.utilization_percent, "%"],
              ["Temperature", telemetry?.temperature_c, "°C"],
              ["Power", telemetry?.power_w, "W"],
            ] as const
          ).map(([label, v, unit]) => (
            <Metric key={label} label={label} value={v == null ? "Unavailable" : v.toFixed(1)} unit={v == null ? undefined : unit} />
          ))}
        </div>
        <p className="wt-muted">
          {telemetry?.scope ?? "Whole-device values, not attributable to WAVE TWIN"}. Includes every process using the GPU (display, browser, other applications).
          {telemetry && telemetry.unavailable.length > 0 && ` Unavailable: ${telemetry.unavailable.join("; ")}.`} Driver {telemetry?.driver ?? "unavailable"}.
        </p>
      </Panel>
      <Panel title="Custom CUDA visibility kernel · Phase 9 microbenchmark" eyebrow="Historical · recorded once · operation-level">
        {kernels.error && <ErrorMessage error={kernels.error} retry={kernels.reload} />}
        {kernels.loading && !kernels.data && <Loading />}
        {kernels.data && !kernels.data.available && <Notice tone="warn">{kernels.data.reason}</Notice>}
        {k && (
          <>
            <div className="wt-metrics">
              <Metric label="Device" value={k.device} />
              <Metric label="CUDA runtime / driver" value={`${k.cuda_runtime} / ${k.driver}`} />
              {Object.entries(k.initialization_s).map(([name, v]) => (
                <Metric key={name} label={`One-time ${name.replaceAll("_", " ")}`} value={v.toFixed(3)} unit="s" note="Excluded from the rows below" />
              ))}
            </div>
            <DataTable<KernelRow>
              rows={k.rows}
              rowKey={(r) => `${r.scene}:${r.segments}:${r.block}`}
              caption="Median of repetitions: CUDA call wall time including transfers, against optimized CPU, for unchanged float64 segment/triangle predicates"
              columns={[
                { key: "scene", label: "Fixture", render: (r) => r.scene },
                { key: "tri", label: "Triangles", numeric: true, render: (r) => r.triangles.toLocaleString() },
                { key: "seg", label: "Segments", numeric: true, render: (r) => r.segments.toLocaleString() },
                { key: "pairs", label: "Pair work items", numeric: true, render: (r) => r.pairs.toLocaleString() },
                { key: "launch", label: "Block × grid", numeric: true, render: (r) => `${r.block} × ${r.grid}` },
                { key: "reps", label: "Reps (warm-up)", numeric: true, render: (r) => `${r.repetitions} (${r.warmups})` },
                { key: "cpu", label: "Optimized CPU", numeric: true, render: (r) => ms(r.optimized_cpu_median_s) },
                { key: "cuda", label: "CUDA call", numeric: true, render: (r) => ms(r.cuda_call_median_s) },
                {
                  key: "ratio",
                  label: "CPU/CUDA",
                  numeric: true,
                  title: "Operation-level ratio; not a frame or application speedup",
                  render: (r) => (r.ratio == null ? <span title={r.ratio_unavailable_reason ?? ""}>Not defined</span> : `${r.ratio.toFixed(2)}×`),
                },
                { key: "mm", label: "Mismatches", numeric: true, render: (r) => r.categorical_mismatches },
                { key: "mem", label: "Geometry / pool", numeric: true, render: (r) => `${(r.geometry_bytes / 1048576).toFixed(2)} / ${(r.pool_bytes / 1048576).toFixed(2)} MiB` },
              ]}
            />
            <p className="wt-muted">{k.note}</p>
            <p className="wt-muted">
              Fixture: {k.fixture_note}. Attempts:{" "}
              {k.attempts.map((a) => `${a.attempt} ${a.exit_code === 0 ? "completed" : `failed (exit ${a.exit_code})`}`).join(" · ")}. a001 failed before any measurement
              and is preserved. Source <span className="wt-mono">{k.source}</span> · sha256 {fmt.short(k.sha256)}.
            </p>
          </>
        )}
      </Panel>
      <div className="wt-grid-2">
        <Panel title="What the evidence says" eyebrow="Claims register (verbatim)">
          <ul className="res-claims">
            {["C9", "C10", "C11", "C20"].map((id) => {
              const c = claims.data?.claims.find((x) => x.id === id);
              return c ? (
                <li key={id} className="res-claim">
                  <div>
                    <span className="wt-mono">{c.id}</span>
                    <Status tone={claimTone(c.status)}>{c.status}</Status>
                  </div>
                  <strong>{c.claim}</strong>
                  <p>{c.evidence}</p>
                </li>
              ) : null;
            })}
          </ul>
          <p className="wt-muted">
            Complete-process comparisons: <Link href={href("results", { section: "backend" })}>Results → CPU and custom CUDA</Link>.{" "}
            {String(status.data?.limits.auto_backend ?? "")}
          </p>
        </Panel>
        <Panel title="Computational architecture" eyebrow="Logical schematic · not a measured warp schedule">
          <ol className="gpu-flow" aria-label="Custom visibility pipeline">
            <li>Canonical RF triangles (scene hash)</li>
            <li>Persistent structure-of-arrays device buffers (bounded pools)</li>
            <li>One thread per segment × triangle pair, grid-stride loop, float64, no fast math</li>
            <li>Conservative hit / ambiguity flags; explicit stream completion</li>
            <li>Canonical CPU endpoint and ambiguity resolution</li>
            <li>Unchanged CPU coefficients, scheduler and FULL fallback (Sionna)</li>
          </ol>
          <p className="wt-muted">
            Sionna and custom work run sequentially in one leased worker process. No CUDA coefficients, reflection reconstruction or all-GPU pipeline is claimed.
          </p>
        </Panel>
      </div>
      <Panel title="Historical benchmark reports" eyebrow="Phase 6 / Phase 8 · recorded">
        <label className="wt-field">
          Recorded benchmark
          <select aria-label="Recorded benchmark" value={selected} onChange={(e) => setSelected(e.target.value)}>
            {library?.reports.map((r) => (
              <option key={r.id} value={r.id}>
                {r.kind} / {r.id}
              </option>
            ))}
          </select>
        </label>
        {!library && !error && <Loading />}
        {library && !report && <p className="wt-muted">No completed benchmark summary is recorded.</p>}
        {report && (
          <>
            <p className="wt-muted">
              {report.source}. {report.limitations.join(" ")}
            </p>
            <div className="gpu-chart-grid">
              <section>
                <h3>CPU and CUDA operation time</h3>
                <p className="wt-muted">Per-workload comparison only; no validated crossover rule exists.</p>
                <TimingChart points={report.points} kind="total" />
              </section>
              <section>
                <h3>Host-device transfer</h3>
                <TimingChart points={report.points} kind="transfer" />
              </section>
              <section>
                <h3>Kernel duration</h3>
                <TimingChart points={report.points} kind="kernel" />
              </section>
              <section>
                <h3>Custom device buffers</h3>
                <TimingChart points={report.points} kind="memory" />
              </section>
            </div>
          </>
        )}
      </Panel>
    </div>
  );
}
