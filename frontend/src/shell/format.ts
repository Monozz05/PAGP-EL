import type { Tone } from "./ui";

/** Display formatting that never invents values: missing numbers read "Unavailable". */
export const fmt = {
  num: (v: number | null | undefined, digits = 2) => (v == null || !Number.isFinite(v) ? "Unavailable" : v.toFixed(digits)),
  exp: (v: number | null | undefined, digits = 2) => (v == null || !Number.isFinite(v) ? "Unavailable" : v.toExponential(digits)),
  date: (v: string | null | undefined) => (v ? new Date(v).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" }) : "—"),
  short: (sha: string | null | undefined) => (sha ? sha.slice(0, 10) + "…" : "—"),
};

export function stateTone(state: string | null | undefined): Tone {
  if (!state) return "neutral";
  if (state === "completed" || state === "passed") return "ok";
  if (["failed", "invalid-artifact", "unreadable"].includes(state)) return "bad";
  if (state === "cancelled" || state === "stopped-on-failure") return "warn";
  if (["running", "pending", "queued", "paused", "initializing"].includes(state)) return "info";
  return "neutral";
}
