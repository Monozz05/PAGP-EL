import { createContext, useContext, useEffect, useRef, type ReactNode } from "react";
import { createPortal } from "react-dom";
import type { AppStatus } from "./app-api";

export type Connection = { state: "connecting" | "online" | "offline"; status: AppStatus | null; error: string | null };
export type ShellApi = {
  connection: Connection;
  readOnly: boolean;
  immersive: boolean;
  setImmersive: (v: boolean) => void;
  setContext: (label: string | null) => void;
  toolbar: HTMLElement | null;
  refreshStatus: () => void;
};

export const ShellContext = createContext<ShellApi>({
  connection: { state: "connecting", status: null, error: null },
  readOnly: false,
  immersive: false,
  setImmersive: () => {},
  setContext: () => {},
  toolbar: null,
  refreshStatus: () => {},
});

export const useShell = () => useContext(ShellContext);

/** Render workspace-specific controls in the shell's context-sensitive toolbar. */
export function ShellToolbar({ children }: { children: ReactNode }) {
  const { toolbar } = useShell();
  return toolbar ? createPortal(children, toolbar) : null;
}

/** Publish a breadcrumb context label (scene, recording…) for the shell header. */
export function useBreadcrumb(label: string | null | undefined) {
  const { setContext } = useShell();
  useEffect(() => {
    setContext(label ?? null);
    return () => setContext(null);
  }, [label, setContext]);
}

/**
 * Collapse workspace side panels while immersive mode is active, restoring the user's
 * previous panel choice when it ends.
 */
export function useImmersivePanels(panels: { set: (open: boolean) => void; open: boolean }[]) {
  const { immersive } = useShell();
  const saved = useRef<boolean[] | null>(null);
  useEffect(() => {
    if (immersive && saved.current === null) {
      saved.current = panels.map((p) => p.open);
      panels.forEach((p) => p.set(false));
    } else if (!immersive && saved.current !== null) {
      const previous = saved.current;
      panels.forEach((p, i) => p.set(previous[i] ?? true));
      saved.current = null;
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- panel setters are stable state setters
  }, [immersive]);
}
