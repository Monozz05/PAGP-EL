import Ajv2020 from "ajv/dist/2020";
import type { RiskPolicy } from "./generated/RiskPolicy";
import type { SchedulerHistory } from "./generated/SchedulerHistory";
import policySchema from "./generated/RiskPolicy.schema.json";
import historySchema from "./generated/SchedulerHistory.schema.json";
import { request } from "./research-api";
const ajv = new Ajv2020({ strict: false, strictNumbers: true });
const validPolicy = ajv.compile<RiskPolicy>(policySchema);
const validHistory = ajv.compile<SchedulerHistory>(historySchema);
export async function getPolicy() {
  const p = await request("/policies/frozen");
  if (!validPolicy(p)) throw new Error("Invalid scheduling policy");
  return p;
}
export async function getHistory(
  run: string,
  reference: string,
  signal?: AbortSignal,
) {
  const h = await request(
    `/runs/${encodeURIComponent(run)}/scheduler-history${reference ? "?reference=" + encodeURIComponent(reference) : ""}`,
    undefined,
    signal,
  );
  if (
    !validHistory(h) ||
    h.run_id !== run ||
    h.reference_run_id !== (reference || null)
  )
    throw new Error("Invalid recorded chart summary");
  return h;
}
export function riskColor(score: number | null) {
  return score === null
    ? "#8795a1"
    : score < 0.2
      ? "#8fc7ff"
      : score < 0.4
        ? "#e5c86a"
        : "#d799f0";
}
export function riskLabel(score: number | null) {
  return score === null
    ? "Unavailable (search skipped)"
    : score < 0.2
      ? "Low heuristic risk"
      : score < 0.4
        ? "Moderate heuristic risk"
        : "High heuristic risk";
}
