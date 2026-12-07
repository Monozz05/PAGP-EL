import type { Result as CoverageResult } from "./coverage";
import type { ResearchFrame } from "./generated/ResearchFrame";
import type { BenchmarkPoint } from "./generated/BenchmarkLibrary";
import { useGpuEvidence } from "./gpu-evidence";
import "./gpu.css";

type Execution = ResearchFrame["execution"];
const ms = (v: number | undefined) =>
  v == null ? "Unavailable" : `${(v * 1000).toFixed(3)} ms`;

export function GpuInspector({
  execution: e,
  full,
  frameTimings,
}: {
  execution: Execution;
  full: boolean;
  frameTimings?: Record<string, number>;
}) {
  return (
    <details className="gpu-inspector">
      <summary>Execution & kernel diagnostics</summary>
      {!e ? (
        <p>
          Historical CPU incremental recording. Custom CUDA diagnostics were not
          recorded.
        </p>
      ) : (
        <>
          <p data-testid="actual-backend">
            <b>{e.actual}</b> · requested {e.requested} ·{" "}
            {e.strict ? "strict" : "explicit CPU fallback allowed"}
          </p>
          {full && (
            <p>
              Sionna FULL executed this frame. Tentative custom work, if any,
              was discarded.
            </p>
          )}
          <dl>
            <dt>Active kernels</dt>
            <dd>{e.kernels.join(", ") || "None this frame"}</dd>
            <dt>Pair work items</dt>
            <dd>{e.work_items.toLocaleString()}</dd>
            <dt>Block / largest grid</dt>
            <dd>
              {e.block_size} threads / {e.max_grid_blocks} blocks
            </dd>
            <dt>Precision</dt>
            <dd>{e.precision}</dd>
            <dt>Custom live buffers</dt>
            <dd>{(e.device_buffer_bytes / 1048576).toFixed(3)} MiB</dd>
            <dt>Custom pool reserved</dt>
            <dd>{(e.pool_reserved_bytes / 1048576).toFixed(3)} MiB</dd>
            <dt>Scalar resolutions</dt>
            <dd>{e.reference_resolutions}</dd>
          </dl>
          <table>
            <thead>
              <tr>
                <th>Measured scope</th>
                <th>Duration</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(e.timings_s).map(([k, v]) => (
                <tr key={k}>
                  <td>{k.replaceAll("_", " ")}</td>
                  <td>{ms(v)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {frameTimings && (
            <details>
              <summary>Complete frame timing breakdown</summary>
              <table>
                <tbody>
                  {Object.entries(frameTimings).map(([k, v]) => (
                    <tr key={k}>
                      <td>{k.replaceAll("_", " ")}</td>
                      <td>{ms(v)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </details>
          )}
          <p>
            Nested timings are not additive. CPU: {e.cpu_operations.join(", ")}.
          </p>
          {e.fallback_reasons.map((r, i) => (
            <p role="status" key={i}>
              {r}
            </p>
          ))}
        </>
      )}
    </details>
  );
}

export function TimingChart({
  points,
  kind,
}: {
  points: BenchmarkPoint[];
  kind: "total" | "transfer" | "kernel" | "memory";
}) {
  const rows = points;
  const value = (p: BenchmarkPoint) =>
    kind === "transfer"
      ? p.transfer_ms
      : kind === "kernel"
        ? p.kernel_ms
        : kind === "memory"
          ? p.device_bytes / 1048576
          : p.cuda_ms;
  const max = Math.max(
    0.001,
    ...rows.flatMap((p) =>
      kind === "total" ? [p.cpu_ms, p.cuda_ms] : [value(p)],
    ),
  );
  const h = 40 + rows.length * 28;
  return (
    <svg
      role="img"
      aria-label={`${kind} benchmark chart`}
      viewBox={`0 0 680 ${h}`}
    >
      <text x="200" y="16">
        {kind === "memory" ? "MiB" : "milliseconds"} · linear axis 0–
        {max.toPrecision(3)}
        {kind === "total" ? " · CPU blue / CUDA gold" : ""}
      </text>
      {rows.map((p, i) => (
        <g key={`${p.label}-${i}`}>
          <title>{`${p.label}: CPU ${p.cpu_ms} ms; CUDA operation ${p.cuda_ms} ms; kernel ${p.kernel_ms} ms; transfers ${p.transfer_ms} ms; mismatches ${p.mismatches}`}</title>
          <text x="0" y={38 + i * 28}>
            {p.label.slice(0, 28)}
          </text>
          {kind === "total" && (
            <rect
              x="200"
              y={25 + i * 28}
              width={(440 * p.cpu_ms) / max}
              height="9"
              fill="#80bfff"
            />
          )}
          <rect
            x="200"
            y={35 + i * 28}
            width={(440 * value(p)) / max}
            height="9"
            fill="#f0c77b"
          />
        </g>
      ))}
    </svg>
  );
}

export function GpuProfiler({
  onClose,
  execution,
  coverage,
}: {
  coverage?: CoverageResult;
  onClose: () => void;
  execution: Execution;
}) {
  const { telemetry, library, selected, setSelected, error } = useGpuEvidence();
  const report = library?.reports.find((r) => r.id === selected);
  return (
    <section
      className="gpu-profiler"
      role="dialog"
      aria-modal="true"
      aria-label="GPU Profiler"
    >
      <header>
        <div>
          <small>WAVE TWIN / COMPUTE</small>
          <h1>GPU Profiler</h1>
          <p>
            Recorded computation, live device sensors, explicit numerical
            verification.
          </p>
        </div>
        <button onClick={onClose}>Return to city</button>
      </header>
      {coverage && (
        <section>
          <h2>Native Sionna coverage computation</h2>
          <p>
            {coverage.id} / {coverage.shape.join(" x ")} transmitter / row /
            column / {coverage.config.samples_per_tx} samples per transmitter
          </p>
          <p>
            Native RadioMapSolver; independent of custom incremental visibility
            kernels.
          </p>
          <dl>
            {Object.entries(coverage.timings_s).map(([k, v]) => (
              <div key={k}>
                <dt>{k}</dt>
                <dd>{(v * 1000).toFixed(2)} ms</dd>
              </div>
            ))}
          </dl>
          <pre>{JSON.stringify(coverage.gpu_after, null, 2)}</pre>
        </section>
      )}
      {error && <p role="alert">{error}</p>}
      <div className="gpu-sensors">
        <div>
          <small>DEVICE-WIDE SENSORS · 5 s</small>
          <h2>{telemetry?.device ?? "Reading device…"}</h2>
          <p>
            Driver {telemetry?.driver ?? "unavailable"} ·{" "}
            {telemetry?.sampled_at}
          </p>
        </div>
        {(
          [
            ["Memory", telemetry?.memory_used_mb, "MiB"],
            ["Capacity", telemetry?.memory_total_mb, "MiB"],
            ["Utilization", telemetry?.utilization_percent, "%"],
            ["Temperature", telemetry?.temperature_c, "°C"],
            ["Power", telemetry?.power_w, "W"],
          ] as const
        ).map(([k, v, u]) => (
          <div key={k}>
            <small>{k}</small>
            <strong>
              {v == null ? "Unavailable" : `${v.toFixed(1)} ${u}`}
            </strong>
          </div>
        ))}
      </div>
      <p>
        {telemetry?.scope}. {telemetry?.unavailable.join("; ")}
      </p>
      <label>
        Recorded benchmark{" "}
        <select
          aria-label="Recorded benchmark"
          value={selected}
          onChange={(e) => setSelected(e.target.value)}
        >
          {library?.reports.map((r) => (
            <option key={r.id} value={r.id}>
              {r.kind} / {r.id}
            </option>
          ))}
        </select>
      </label>
      {!report ? (
        <p>
          No completed benchmark summary is available. Run the local Phase 6
          evaluation scripts.
        </p>
      ) : (
        <>
          <p>{report.source}</p>
          <p>{report.limitations.join(" ")}</p>
          <div className="gpu-chart-grid">
            <section>
              <h2>CPU and CUDA operation time</h2>
              <p>Per-workload comparison only; no validated crossover rule exists.</p>
              <TimingChart points={report.points} kind="total" />
            </section>
            <section>
              <h2>Host-device transfer overhead</h2>
              <TimingChart points={report.points} kind="transfer" />
            </section>
            <section>
              <h2>Kernel duration</h2>
              <TimingChart points={report.points} kind="kernel" />
            </section>
            <section>
              <h2>Custom device buffers</h2>
              <TimingChart points={report.points} kind="memory" />
            </section>
          </div>
          <h2>Numerical correctness & measured operation speedup</h2>
          <table>
            <thead>
              <tr>
                <th>Workload</th>
                <th>CPU ms</th>
                <th>CUDA ms</th>
                <th>CPU/CUDA</th>
                <th>Pair work items</th>
                <th>Categorical mismatches</th>
                <th>FULL calls</th>
              </tr>
            </thead>
            <tbody>
              {report.points.map((p, i) => (
                <tr key={i}>
                  <td>{p.label}</td>
                  <td>{p.cpu_ms.toFixed(3)}</td>
                  <td>{p.cuda_ms.toFixed(3)}</td>
                  <td>
                    {p.speedup == null
                      ? "Not defined"
                      : `${p.speedup.toFixed(3)}×`}
                  </td>
                  <td>{p.work_items.toLocaleString()}</td>
                  <td>{p.mismatches}</td>
                  <td>{p.full_calls ?? "not applicable"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
      <h2>Computational architecture</h2>
      <p className="gpu-schematic">
        Canonical RF triangles → persistent SoA buffers → segment × triangle
        threads → conservative flags → CPU endpoint/ambiguity resolution →
        unchanged coefficients & scheduler
      </p>
      <p>
        Logical schematic, not a measured warp schedule. One thread per pair;
        grid-stride loop. Float64, no fast math, canonical CPU resolution order.
        Sionna and custom work execute sequentially under one worker lease.
      </p>
      <GpuInspector
        execution={execution}
        full={execution?.actual === "SIONNA_ONLY"}
      />
    </section>
  );
}
