import type { LibraryItem } from "./app-api";

/** Status tone of a claims-register status (shape glyph plus text; never colour alone). */
export function claimTone(status: string) {
  const s = status.toLowerCase();
  if (s.startsWith("not evaluated")) return "neutral" as const;
  if (s.startsWith("contradicted") || s.startsWith("not supported")) return "bad" as const;
  if (s.startsWith("conditional") || s.includes("conditional") || s.includes("only")) return "warn" as const;
  if (s.startsWith("supported")) return "ok" as const;
  return "neutral" as const;
}

/** Same rule as the research workspace: which recording may serve as the paired reference. */
export function pairing(method: LibraryItem | undefined, reference: LibraryItem | undefined): { ok: boolean; kind: string; reason: string } {
  if (!method || !reference) return { ok: false, kind: "", reason: "Select a method recording and a reference recording." };
  if (method.id === reference.id) return { ok: false, kind: "", reason: "A recording cannot be compared with itself." };
  if (method.scenario_sha256 !== reference.scenario_sha256) return { ok: false, kind: "", reason: "Scenario hashes differ; the physical configuration, clock or seed is not identical." };
  if (method.state !== "completed" || reference.state !== "completed") return { ok: false, kind: "", reason: "Both recordings must be completed." };
  const m = method.method ?? "";
  const r = reference.method ?? "";
  if (r === "FULL") return { ok: true, kind: "Strict FULL pairing", reason: "Reference is the full-recomputation numerical reference for the identical scenario." };
  if (m === "DISCOVER" && r === "REFIT") return { ok: true, kind: "Labelled difference", reason: "REFIT is an incomplete method; differences are not errors of DISCOVER." };
  if (m === "ADAPT" && ["REFIT", "DISCOVER", "ROUND_ROBIN"].includes(r))
    return { ok: true, kind: "Labelled difference", reason: `${r} is not the reference; differences are method differences, not accuracy against FULL.` };
  if (m === r && method.backend !== reference.backend)
    return { ok: false, kind: "Backend pair", reason: "Same method on another backend: output equivalence is evaluated offline (Results, claim C9 and table T10), not by the frame overlay." };
  return { ok: false, kind: "", reason: `${r || "This method"} is not a supported reference for ${m || "this method"}. Use FULL.` };
}

