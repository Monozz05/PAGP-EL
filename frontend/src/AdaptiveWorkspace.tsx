import { useEffect, useRef, useState } from "react";
import type { RiskPolicy } from "./generated/RiskPolicy";
import type { ResearchFrame } from "./generated/ResearchFrame";
import type { ResearchRun } from "./generated/ResearchRun";
import type { SchedulerHistory } from "./generated/SchedulerHistory";
import { enuToRender } from "./coordinates";
import { getHistory, riskColor, riskLabel } from "./adaptive";

export function PolicyControls({
  policy,
  onChange,
  frozen,
}: {
  policy: RiskPolicy;
  onChange: (p: RiskPolicy) => void;
  frozen: RiskPolicy;
}) {
  const set = (key: keyof RiskPolicy, value: number | boolean) =>
    onChange({ ...policy, name: "custom-observable-policy", [key]: value });
  return (
    <details className="adaptive-policy">
      <summary>Adaptive policy and advanced controls</summary>
      <button onClick={() => onChange(structuredClone(frozen))}>
        Restore frozen Phase 5 policy
      </button>
      <p className="research-note">
        {policy.name}. Observable heuristic, not an error probability. Mandatory
        safeguards always apply.
      </p>
      <label>
        <input
          type="checkbox"
          checked={policy.discretionary_refresh}
          onChange={(e) => set("discretionary_refresh", e.target.checked)}
        />{" "}
        Sustained-risk quality refresh
      </label>
      {(
        [
          "max_refresh_age",
          "high_risk_threshold",
          "high_risk_frames",
          "refresh_cooldown",
          "minimum_service",
          "maximum_allocation",
        ] as const
      ).map((key) => (
        <label key={key}>
          {key.replaceAll("_", " ")}
          <input
            aria-label={key}
            type="number"
            min={
              key === "high_risk_threshold" || key === "refresh_cooldown"
                ? 0
                : 1
            }
            max={
              key === "high_risk_threshold"
                ? 1
                : key === "maximum_allocation"
                  ? 20000
                  : 240
            }
            step={key === "high_risk_threshold" ? 0.05 : 1}
            value={policy[key]}
            onChange={(e) => set(key, Number(e.target.value))}
          />
        </label>
      ))}
      <details>
        <summary>Feature weights and scales</summary>
        {Object.entries(policy.weights).map(([key, value]) => (
          <label key={key}>
            {key} weight
            <input
              aria-label={`${key} weight`}
              type="number"
              min={0}
              step={0.25}
              value={value}
              onChange={(e) =>
                onChange({
                  ...policy,
                  name: "custom-observable-policy",
                  weights: { ...policy.weights, [key]: Number(e.target.value) },
                })
              }
            />
          </label>
        ))}
        {(
          [
            "motion_scale_m",
            "full_motion_scale_m",
            "obstacle_scale_m",
            "obstacle_radius_m",
            "boundary_scale_m",
            "service_age_scale_frames",
          ] as const
        ).map((key) => (
          <label key={key}>
            {key.replaceAll("_", " ")}
            <input
              aria-label={key}
              type="number"
              min={0.01}
              step={0.1}
              value={policy[key]}
              onChange={(e) => set(key, Number(e.target.value))}
            />
          </label>
        ))}
      </details>
    </details>
  );
}

export function RiskMarkers({
  frame,
  selected,
  onSelect,
}: {
  frame: ResearchFrame;
  selected: string | null;
  onSelect: (id: string) => void;
}) {
  return (
    <group>
      {frame.scheduler?.receivers.map((r) => {
        const e = frame.frame.entities.find((e) => e.id === r.receiver_id);
        if (!e) return null;
        return (
          <mesh
            key={r.receiver_id}
            position={enuToRender(e.position_m)}
            rotation={[-Math.PI / 2, 0, 0]}
            onClick={(event) => {
              event.stopPropagation();
              onSelect(r.receiver_id);
            }}
          >
            <ringGeometry
              args={[
                selected === r.receiver_id ? 0.65 : 0.75,
                selected === r.receiver_id ? 1.4 : 1.2,
                32,
              ]}
            />
            <meshBasicMaterial
              color={riskColor(r.score)}
              transparent
              opacity={0.9}
              depthTest={false}
            />
          </mesh>
        );
      })}
    </group>
  );
}

export function SchedulerInspector({
  frame,
  selected,
  onSelect,
  expanded,
  onExpanded,
}: {
  frame: ResearchFrame;
  selected: string | null;
  onSelect: (id: string) => void;
  expanded: boolean;
  onExpanded: (v: boolean) => void;
}) {
  const s = frame.scheduler;
  if (!s) return null;
  const r =
    s.receivers.find((r) => r.receiver_id === selected) ?? s.receivers[0];
  return (
    <details
      className="scheduler-inspector"
      data-testid="scheduler-inspector"
      open={expanded}
      onToggle={(e) => onExpanded(e.currentTarget.open)}
    >
      <summary>Scheduler inspector</summary>
      <p className="research-note">
        Heuristic scheduling risk, not RF power or confidence.
      </p>
      <label>
        Inspect receiver
        <select
          aria-label="Scheduler receiver"
          value={r?.receiver_id ?? ""}
          onChange={(e) => onSelect(e.target.value)}
        >
          {s.receivers.map((r) => (
            <option key={r.receiver_id}>{r.receiver_id}</option>
          ))}
        </select>
      </label>
      {r && (
        <>
          <p className="risk-score" style={{ color: riskColor(r.score) }}>
            {r.score?.toFixed(3) ?? "Unavailable"} / {riskLabel(r.score)}
          </p>
          <table className="scheduler-table">
            <thead>
              <tr>
                <th>Feature</th>
                <th>Value</th>
                <th>Contribution</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(r.features).map(([k, v]) => (
                <tr key={k}>
                  <td>{k}</td>
                  <td>{v.toFixed(3)}</td>
                  <td>{r.contributions[k]?.toFixed(3)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {Object.entries(r.missing_reasons).map(([k, v]) => (
            <p key={k}>
              {k}: {v}
            </p>
          ))}
          <dl>
            <dt>Requested / allocated / executed</dt>
            <dd>
              {r.requested} / {r.allocated} / {r.executed}
            </dd>
            <dt>Current candidates deferred / cycle remaining</dt>
            <dd>
              {r.deferred} / {r.cycle_remaining}
            </dd>
            <dt>Service age / oldest deferred age</dt>
            <dd>
              {r.service_age_before} / {r.oldest_deferred_age_frames} frames
            </dd>
            <dt>Cycle start / completed cycles</dt>
            <dd>
              {r.cycle_started_frame} / {r.completed_cycles}
            </dd>
            <dt>Minimum service</dt>
            <dd>
              {r.minimum_satisfied
                ? "Satisfied or no eligible work"
                : "Not satisfied this frame"}
            </dd>
            <dt>Scheduling reason</dt>
            <dd>{r.scheduling_reason}</dd>
            <dt>Current active-path validation</dt>
            <dd>
              {frame.path_audits
                .filter((a) => a.receiver_id === r.receiver_id)
                .map((a) => a.validation_status + ": " + a.validation_reason)
                .join("; ") ||
                "No active paths. Rejected candidate diagnostics remain frame-wide."}
            </dd>
            <dt>Most recent FULL</dt>
            <dd>
              {frame.path_audits[0]?.last_full_refresh_frame ??
                "Unavailable: no active path audit"}
            </dd>
          </dl>
        </>
      )}
      <h2>Allocation by receiver</h2>
      <table className="scheduler-table">
        <thead>
          <tr>
            <th>Receiver</th>
            <th>Executed</th>
            <th>Deferred</th>
          </tr>
        </thead>
        <tbody>
          {s.receivers.map((r) => (
            <tr key={r.receiver_id}>
              <td>{r.receiver_id}</td>
              <td>{r.executed}</td>
              <td>{r.deferred}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>
        Budget {s.used_budget} / {s.candidate_budget}; unused {s.unused_budget}.
        Maximum observed service gap {s.maximum_observed_service_gap} frames.
      </p>
      {s.insufficient_minimum_budget && (
        <p className="research-rejection">
          Insufficient budget for all minimum allocations; rotating oldest
          service first.
        </p>
      )}
      <p>
        Refresh: {s.refresh_kind} / {s.refresh_reasons.join("; ") || "none"}
      </p>
      <p>
        Cooldown {s.cooldown_remaining}; high-risk streak {s.high_risk_streak}.
      </p>
      <details>
        <summary>Mandatory work outside budget</summary>
        {s.budget_overrun_reasons.map((reason) => (
          <p key={reason}>{reason}</p>
        ))}
      </details>
      <p className="research-note">{s.semantics}</p>
      <small>Frozen/configured policy {s.policy_sha256.slice(0, 16)}</small>
    </details>
  );
}

function Plot({
  label,
  values,
  unit,
  ymax,
}: {
  label: string;
  values: (number | null)[];
  unit: string;
  ymax?: number;
}) {
  const max =
    ymax ?? Math.max(...values.filter((v): v is number => v !== null), 1e-12);
  return (
    <figure className="adaptive-chart">
      <figcaption>{label}</figcaption>
      <svg viewBox="0 0 260 85" role="img" aria-label={label}>
        <path d="M28 8 V65 H252" fill="none" stroke="#57717e" />
        {values.map((v, i) =>
          v === null ? null : (
            <circle
              key={i}
              cx={30 + (i * 215) / Math.max(1, values.length - 1)}
              cy={65 - (v / max) * 53}
              r={2.5}
              fill="#8fc7ff"
            >
              <title>{`Frame ${i}: ${v.toPrecision(4)} ${unit}`}</title>
            </circle>
          ),
        )}
        <text x={1} y={12}>
          {max.toPrecision(2)}
        </text>
        <text x={1} y={67}>
          0
        </text>
        <text x={90} y={81}>
          Frame / {unit}
        </text>
      </svg>
    </figure>
  );
}

export function AdaptiveCharts({
  run,
  reference,
}: {
  run: ResearchRun;
  reference: string;
}) {
  const [data, setData] = useState<SchedulerHistory | null>(null),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const controller = useRef<AbortController | null>(null);
  useEffect(() => () => controller.current?.abort(), []);
  const shown =
    data?.run_id === run.id && data.reference_run_id === (reference || null)
      ? data
      : null;
  const load = async () => {
    controller.current?.abort();
    const current = new AbortController();
    controller.current = current;
    setBusy(true);
    setError("");
    try {
      setData(await getHistory(run.id, reference, current.signal));
    } catch (e) {
      if (!current.signal.aborted) setError(String(e));
    } finally {
      setBusy(false);
    }
  };
  return (
    <details className="adaptive-charts">
      <summary>Measured history and accuracy-cost charts</summary>
      <button
        disabled={
          busy || !["completed", "cancelled", "failed"].includes(run.state)
        }
        onClick={() => void load()}
      >
        {busy ? "Reading recorded metrics..." : "Load recorded charts"}
      </button>
      <p className="research-note">
        Explicit bounded read, up to 240 frames. Initial frame includes JIT.
        Dots are measured frames, not a fitted model.
      </p>
      {error && <p role="alert">{error}</p>}
      {shown && (
        <div data-testid="adaptive-charts">
          <p className="research-note">{shown.interpretation}</p>
          <Plot
            label="Frame execution time"
            values={shown.points.map((p) =>
              p.frame_time_s.value === null
                ? null
                : p.frame_time_s.value * 1000,
            )}
            unit="ms"
          />
          <Plot
            label="Path recall"
            values={shown.points.map((p) => p.path_recall.value)}
            unit="fraction"
            ymax={1}
          />
          <Plot
            label="FULL refresh events"
            values={shown.points.map((p) => p.full_calls)}
            unit="calls"
            ymax={1}
          />
          {[
            ...new Set(
              shown.points.flatMap((p) =>
                p.receivers.map((r) => r.receiver_id),
              ),
            ),
          ].map((id) => (
            <div key={id}>
              <h3>{id}</h3>
              <Plot
                label={`${id} risk history`}
                values={shown.points.map(
                  (p) =>
                    p.receivers.find((r) => r.receiver_id === id)?.risk ?? null,
                )}
                unit="heuristic"
                ymax={1}
              />
              <Plot
                label={`${id} candidate allocation`}
                values={shown.points.map(
                  (p) =>
                    p.receivers.find((r) => r.receiver_id === id)?.allocation ??
                    null,
                )}
                unit="attempts"
              />
              <Plot
                label={`${id} discovery backlog`}
                values={shown.points.map(
                  (p) =>
                    p.receivers.find((r) => r.receiver_id === id)?.deferred ??
                    null,
                )}
                unit="candidates"
              />
            </div>
          ))}
          <figure className="adaptive-chart" data-testid="accuracy-cost">
            <figcaption>Accuracy versus measured cost</figcaption>
            <svg
              viewBox="0 0 260 130"
              role="img"
              aria-label="Accuracy versus measured cost"
            >
              <path d="M35 10 V100 H250" fill="none" stroke="#57717e" />
              {shown.points.map((p, i) => {
                const x = p.frame_time_s.value,
                  y = p.channel_nmse.value;
                if (x === null || y === null) return null;
                const mx = Math.max(
                    ...shown.points.map((p) => p.frame_time_s.value ?? 0),
                    1e-12,
                  ),
                  my = Math.max(
                    ...shown.points.map((p) => p.channel_nmse.value ?? 0),
                    1e-12,
                  );
                return (
                  <circle
                    key={i}
                    cx={35 + (x / mx) * 205}
                    cy={100 - (y / my) * 85}
                    r={3}
                    fill={p.full_calls ? "#e5c86a" : "#8fc7ff"}
                  >
                    <title>{`Frame ${i}: ${(x * 1000).toFixed(2)} ms, channel NMSE ${y.toExponential(3)}`}</title>
                  </circle>
                );
              })}
              <text x={30} y={110}>
                0
              </text>
              <text x={208} y={110}>
                {(
                  Math.max(
                    ...shown.points.map((p) => p.frame_time_s.value ?? 0),
                  ) * 1000
                ).toPrecision(3)}
              </text>
              <text x={1} y={23} style={{ fontSize: 6 }}>
                {Math.max(
                  ...shown.points.map((p) => p.channel_nmse.value ?? 0),
                ).toExponential(2)}
              </text>
              <text x={45} y={125}>
                Measured frame wall time (ms)
              </text>
              <text x={40} y={9}>
                Channel NMSE (linear, auto scale)
              </text>
            </svg>
            <p className="research-note">
              Hover for exact values. Gold: FULL refresh. Missing comparison or
              zero reference energy leaves undefined metrics unplotted.
            </p>
          </figure>
        </div>
      )}
    </details>
  );
}
