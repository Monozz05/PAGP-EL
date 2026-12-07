import { useSyncExternalStore } from "react";

/**
 * Local interface and rendering preferences. Stored only in localStorage (a few hundred bytes);
 * never recordings or results. Rendering preferences never change solver settings or RF geometry.
 */
export type QualityPreset = "Performance" | "Balanced" | "Ultra";
export type Preferences = {
  quality: QualityPreset;
  shadows: boolean;
  /** Upper bound on the device-pixel ratio; "preset" keeps the preset value (1, 1.5 or 2). */
  pixelRatioCap: "preset" | "1" | "1.25" | "1.5";
  defaultCamera: "Perspective" | "Top-down";
  playbackSpeed: 0.5 | 1 | 2 | 4;
  entityLabels: boolean;
  sidebarCollapsed: boolean;
};

export const DEFAULTS: Preferences = {
  quality: "Balanced",
  shadows: true,
  pixelRatioCap: "preset",
  defaultCamera: "Perspective",
  playbackSpeed: 1,
  entityLabels: true,
  sidebarCollapsed: false,
};
const KEY = "wave-twin.preferences.v1";
const listeners = new Set<() => void>();
let current: Preferences = load();

function load(): Preferences {
  try {
    const raw = typeof localStorage === "undefined" ? null : localStorage.getItem(KEY);
    if (!raw) return DEFAULTS;
    return sanitize(JSON.parse(raw));
  } catch {
    return DEFAULTS;
  }
}

export function sanitize(value: unknown): Preferences {
  const v = (value && typeof value === "object" ? value : {}) as Record<string, unknown>;
  const pick = <T,>(k: keyof Preferences, allowed: readonly T[]): T =>
    (allowed.includes(v[k] as T) ? v[k] : DEFAULTS[k]) as T;
  return {
    quality: pick("quality", ["Performance", "Balanced", "Ultra"] as const),
    shadows: pick("shadows", [true, false] as const),
    pixelRatioCap: pick("pixelRatioCap", ["preset", "1", "1.25", "1.5"] as const),
    defaultCamera: pick("defaultCamera", ["Perspective", "Top-down"] as const),
    playbackSpeed: pick("playbackSpeed", [0.5, 1, 2, 4] as const),
    entityLabels: pick("entityLabels", [true, false] as const),
    sidebarCollapsed: pick("sidebarCollapsed", [true, false] as const),
  };
}

export function getPreferences(): Preferences {
  return current;
}

export function setPreferences(update: Partial<Preferences>) {
  current = sanitize({ ...current, ...update });
  try {
    localStorage.setItem(KEY, JSON.stringify(current));
  } catch {
    /* storage unavailable: preference applies for this session only */
  }
  for (const l of listeners) l();
}

export function resetPreferences() {
  try {
    localStorage.removeItem(KEY);
  } catch {
    /* ignore */
  }
  current = DEFAULTS;
  for (const l of listeners) l();
}

export function usePreferences(): Preferences {
  return useSyncExternalStore(
    (l) => {
      listeners.add(l);
      return () => listeners.delete(l);
    },
    getPreferences,
    getPreferences,
  );
}

/** Effective maximum device-pixel ratio for a quality preset after the user cap. */
export function pixelRatioFor(quality: QualityPreset, prefs: Preferences = current): number {
  const preset = quality === "Performance" ? 1 : quality === "Balanced" ? 1.5 : 2;
  return prefs.pixelRatioCap === "preset" ? preset : Math.min(preset, Number(prefs.pixelRatioCap));
}
