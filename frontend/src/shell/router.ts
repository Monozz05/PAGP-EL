import { useSyncExternalStore } from "react";

/** Logical workspaces of the unified application. Legacy `?workspace=` values stay valid. */
export type WorkspaceId =
  | "overview"
  | "demos"
  | "scene"
  | "dynamic"
  | "research"
  | "coverage"
  | "comparison"
  | "experiments"
  | "results"
  | "gpu"
  | "library"
  | "settings"
  | "validation";

const ALIASES: Record<string, WorkspaceId> = {
  static: "scene",
  scene: "scene",
  studio: "scene",
  simulation: "dynamic",
  analytics: "results",
};
const KNOWN = new Set<WorkspaceId>([
  "overview",
  "demos",
  "scene",
  "dynamic",
  "research",
  "coverage",
  "comparison",
  "experiments",
  "results",
  "gpu",
  "library",
  "settings",
  "validation",
]);

export type Route = { workspace: WorkspaceId; params: URLSearchParams; nonce: number };

export function parseWorkspace(search: string): WorkspaceId {
  const raw = new URLSearchParams(search).get("workspace") ?? "overview";
  const value = ALIASES[raw] ?? raw;
  return KNOWN.has(value as WorkspaceId) ? (value as WorkspaceId) : "overview";
}

let nonce = 0;
let cached: Route | null = null;
let cachedKey = "";
const listeners = new Set<() => void>();
function emit() {
  for (const l of listeners) l();
}
let lastSearch = typeof window !== "undefined" ? location.search : "";
if (typeof window !== "undefined") window.addEventListener("popstate", () => {
  // Back/forward to another workspace or deep link remounts it; a hash-only change (skip link) does not.
  if (location.search === lastSearch) return;
  lastSearch = location.search;
  nonce++;
  emit();
});

function snapshot(): Route {
  const key = location.search + "#" + nonce;
  if (!cached || key !== cachedKey) {
    cachedKey = key;
    cached = { workspace: parseWorkspace(location.search), params: new URLSearchParams(location.search), nonce };
  }
  return cached;
}

/** Full navigation: changes workspace or deep link and remounts the target workspace. */
export function navigate(href: string, options: { replace?: boolean } = {}) {
  const url = new URL(href, location.href);
  if (url.origin !== location.origin) {
    location.href = url.href;
    return;
  }
  history[options.replace ? "replaceState" : "pushState"](null, "", url.pathname + url.search + url.hash);
  lastSearch = location.search;
  nonce++;
  emit();
}

/**
 * Record in-workspace state (selected run, map, trial…) in the URL without remounting.
 * `null` removes a parameter. The workspace parameter is always preserved.
 */
export function setParams(updates: Record<string, string | number | null | undefined>) {
  const params = new URLSearchParams(location.search);
  for (const [k, v] of Object.entries(updates)) {
    if (v == null || v === "") params.delete(k);
    else params.set(k, String(v));
  }
  const next = "?" + params.toString();
  if (next !== location.search) {
    history.replaceState(null, "", location.pathname + next + location.hash);
    lastSearch = location.search;
    emit();
  }
}

export function param(name: string): string | null {
  return new URLSearchParams(location.search).get(name);
}

export function href(workspace: WorkspaceId, params: Record<string, string | number | null | undefined> = {}) {
  const p = new URLSearchParams();
  if (workspace !== "overview") p.set("workspace", workspace);
  for (const [k, v] of Object.entries(params)) if (v != null && v !== "") p.set(k, String(v));
  const s = p.toString();
  return "/" + (s ? "?" + s : "");
}

export function useRoute(): Route {
  return useSyncExternalStore(
    (l) => {
      listeners.add(l);
      return () => listeners.delete(l);
    },
    snapshot,
    snapshot,
  );
}

/** Anchor click handler that keeps navigation inside the single-page shell. */
export function linkClick(event: React.MouseEvent<HTMLAnchorElement>) {
  const a = event.currentTarget;
  if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || a.target === "_blank") return;
  const url = new URL(a.href, location.href);
  if (url.origin !== location.origin || url.pathname.startsWith("/api/")) return;
  event.preventDefault();
  navigate(url.href);
}
