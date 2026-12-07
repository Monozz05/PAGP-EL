import { Component, lazy, Suspense, useCallback, useEffect, useMemo, useState, type ComponentType, type ReactNode } from "react";
import { api } from "./app-api";
import { ShellContext, type Connection, type ShellApi } from "./context";
import { href, linkClick, useRoute, type WorkspaceId } from "./router";
import { Button, Icon, Loading } from "./ui";
import { setPreferences, usePreferences } from "../preferences";
import "./shell.css";
import "../workspaces/workspaces.css";

type Entry = { id: WorkspaceId; label: string; icon: string; title: string; members?: WorkspaceId[] };
const NAV: Entry[] = [
  { id: "overview", label: "Overview", icon: "overview", title: "Project summary, evidence and quick start", members: ["overview", "demos"] },
  { id: "scene", label: "Scene Studio", icon: "city", title: "B1/B2 city scenes, objects, provenance and static solves" },
  { id: "dynamic", label: "Simulation Lab", icon: "radio", title: "Dynamic scenarios and incremental research methods", members: ["dynamic", "research"] },
  { id: "coverage", label: "Coverage Analysis", icon: "coverage", title: "Native Sionna radio maps" },
  { id: "comparison", label: "Method Comparison", icon: "compare", title: "Compatible paired method and backend comparisons" },
  { id: "experiments", label: "Experiments", icon: "flask", title: "Frozen Phase 9 evaluation trials (read-only)" },
  { id: "results", label: "Results & Analytics", icon: "chart", title: "Final findings, claims, figures and tables" },
  { id: "gpu", label: "GPU Profiler", icon: "chip", title: "Device sensors, kernel benchmarks and execution timing" },
  { id: "library", label: "Project Library", icon: "library", title: "Scenes, recordings, maps and published artifacts" },
  { id: "settings", label: "Settings", icon: "settings", title: "Rendering and interface preferences, environment, launch" },
];
const SUBNAV: Partial<Record<WorkspaceId, [WorkspaceId, string][]>> = {
  overview: [["overview", "Summary"], ["demos", "Demonstrations"]],
  demos: [["overview", "Summary"], ["demos", "Demonstrations"]],
  dynamic: [["dynamic", "Dynamic scenarios"], ["research", "Incremental research"]],
  research: [["dynamic", "Dynamic scenarios"], ["research", "Incremental research"]],
};
const TITLES: Record<WorkspaceId, string> = {
  overview: "Overview",
  demos: "Demonstrations",
  scene: "Scene Studio",
  dynamic: "Simulation Lab · Dynamic scenarios",
  research: "Simulation Lab · Incremental research",
  coverage: "Coverage Analysis",
  comparison: "Method Comparison",
  experiments: "Experiments",
  results: "Results & Analytics",
  gpu: "GPU Profiler",
  library: "Project Library",
  settings: "Settings",
  validation: "Compatibility checks",
};
const VIEWS: Record<WorkspaceId, ComponentType> = {
  overview: lazy(() => import("../workspaces/Overview")),
  demos: lazy(() => import("../workspaces/Demonstrations")),
  scene: lazy(() => import("../CityWorkspace")),
  dynamic: lazy(() => import("../DynamicWorkspace")),
  research: lazy(() => import("../ResearchWorkspace")),
  coverage: lazy(() => import("../CoverageWorkspace")),
  comparison: lazy(() => import("../workspaces/Comparison")),
  experiments: lazy(() => import("../ExperimentWorkspace")),
  results: lazy(() => import("../workspaces/Results")),
  gpu: lazy(() => import("../workspaces/GpuWorkspace")),
  library: lazy(() => import("../workspaces/Library")),
  settings: lazy(() => import("../workspaces/Settings")),
  validation: lazy(() => import("../ValidationWorkspace")),
};

class WorkspaceBoundary extends Component<{ children: ReactNode; name: string; onRetry: () => void }, { error: string | null }> {
  state = { error: null as string | null };
  static getDerivedStateFromError(error: Error) {
    return { error: error.message || String(error) };
  }
  render() {
    if (!this.state.error) return this.props.children;
    return (
      <div className="wt-crash" role="alert">
        <Icon name="warning" size={28} />
        <h1>{this.props.name} stopped unexpectedly</h1>
        <p>{this.state.error}</p>
        <p className="wt-muted">Other workspaces are unaffected. No scientific output was substituted. Server-side jobs continue independently of this view.</p>
        <div className="wt-row">
          <Button
            variant="primary"
            onClick={() => {
              this.setState({ error: null });
              this.props.onRetry();
            }}
          >
            Reload workspace
          </Button>
          <a className="wt-btn wt-btn-ghost" href={href("overview")} onClick={linkClick}>
            Go to Overview
          </a>
        </div>
      </div>
    );
  }
}

export default function AppShell() {
  const route = useRoute();
  const prefs = usePreferences();
  const [connection, setConnection] = useState<Connection>({ state: "connecting", status: null, error: null });
  const [context, setContext] = useState<string | null>(null);
  const [toolbar, setToolbar] = useState<HTMLElement | null>(null);
  // Immersive mode belongs to one route: changing workspace always shows navigation again.
  const routeKey = route.workspace + ":" + route.nonce;
  const [immersiveKey, setImmersiveKey] = useState<string | null>(null);
  const immersive = immersiveKey === routeKey;
  const setImmersive = useCallback((v: boolean) => setImmersiveKey(v ? routeKey : null), [routeKey]);
  const [retry, setRetry] = useState(0);
  const [poll, setPoll] = useState(0);
  const refreshStatus = useCallback(() => setPoll((p) => p + 1), []);
  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    const tick = async () => {
      try {
        const status = await api.status(controller.signal);
        setConnection({ state: "online", status, error: null });
      } catch (e) {
        if (controller.signal.aborted) return;
        setConnection((c) => ({ state: "offline", status: c.status, error: e instanceof Error ? e.message : String(e) }));
      }
      // Throttled: status is metadata only, never solver telemetry.
      if (!controller.signal.aborted) timer = setTimeout(tick, 15000);
    };
    void tick();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [poll]);
  useEffect(() => {
    document.title = `${TITLES[route.workspace]} · WAVE TWIN`;
  }, [route.workspace]);
  useEffect(() => {
    if (!immersive) return;
    const key = (e: KeyboardEvent) => {
      if (e.key === "Escape") setImmersive(false);
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [immersive, setImmersive]);
  const readOnly = connection.status?.mode === "read-only";
  const shell: ShellApi = useMemo(
    () => ({ connection, readOnly, immersive, setImmersive, setContext, toolbar, refreshStatus }),
    [connection, readOnly, immersive, setImmersive, toolbar, refreshStatus],
  );
  const View = VIEWS[route.workspace];
  const active = Object.values(connection.status?.active_runs ?? {}).reduce((n, list) => n + (list?.length ?? 0), 0);
  const collapsed = prefs.sidebarCollapsed;
  const current = NAV.find((n) => n.id === route.workspace || n.members?.includes(route.workspace));
  const sub = SUBNAV[route.workspace];
  return (
    <ShellContext.Provider value={shell}>
      <div className={`wt-app ${collapsed ? "wt-collapsed" : ""} ${immersive ? "wt-immersive" : ""}`}>
        <a className="wt-skip" href="#wt-main">
          Skip to workspace
        </a>
        <header className="wt-header">
          <button
            className="wt-icon-btn"
            aria-label={collapsed ? "Expand navigation" : "Collapse navigation"}
            aria-expanded={!collapsed}
            title={collapsed ? "Expand navigation" : "Collapse navigation"}
            onClick={() => setPreferences({ sidebarCollapsed: !collapsed })}
          >
            <Icon name={collapsed ? "expand" : "collapse"} />
          </button>
          <a className="wt-brand" href={href("overview")} onClick={linkClick} aria-label="WAVE TWIN overview">
            <svg width="26" height="26" viewBox="0 0 32 32" fill="none" stroke="currentColor" strokeWidth="2.2" aria-hidden="true">
              <path d="m2 8 7 17 7-13 7 13 7-17M9 7l7 13 7-13" />
            </svg>
            <span>
              WAVE <b>TWIN</b>
            </span>
          </a>
          <nav className="wt-breadcrumb" aria-label="Breadcrumb">
            <span>{current?.label ?? TITLES[route.workspace]}</span>
            {sub && (
              <span className="wt-subnav" role="tablist" aria-label={`${current?.label} views`}>
                {sub.map(([id, label]) => (
                  <a key={id} role="tab" aria-selected={route.workspace === id} className={route.workspace === id ? "active" : ""} href={href(id)} onClick={linkClick}>
                    {label}
                  </a>
                ))}
              </span>
            )}
            {context && (
              <>
                <i aria-hidden="true">/</i>
                <span className="wt-context" title={context}>
                  {context}
                </span>
              </>
            )}
          </nav>
          <div className="wt-toolbar" ref={setToolbar} aria-label="Workspace tools" />
          <div className="wt-header-status">
            {active > 0 && (
              <a className="wt-jobs" href={href("library")} onClick={linkClick} title="Recordings or jobs currently in a nonterminal state">
                {active} active job{active > 1 ? "s" : ""}
              </a>
            )}
            <span
              className={`wt-mode wt-${connection.state === "offline" ? "bad" : readOnly ? "warn" : connection.state === "online" ? "ok" : "neutral"}`}
              title={connection.status?.mode_detail ?? connection.error ?? "Connecting to the local API"}
              role="status"
            >
              <span aria-hidden="true">{connection.state === "offline" ? "■" : readOnly ? "▲" : "●"}</span>
              {connection.state === "offline" ? "API offline" : connection.state === "connecting" ? "Connecting" : readOnly ? "Read-only evidence" : "Simulation API"}
            </span>
            <button className="wt-icon-btn" aria-label="Immersive viewport (Esc to exit)" title="Immersive viewport (Esc to exit)" onClick={() => setImmersive(true)}>
              <Icon name="fullscreen" />
            </button>
          </div>
        </header>
        <nav className="wt-sidebar" aria-label="Workspaces">
          {NAV.map((n) => {
            const isActive = n.id === route.workspace || !!n.members?.includes(route.workspace);
            return (
              <a key={n.id} href={href(n.id)} onClick={linkClick} className={isActive ? "active" : ""} aria-current={isActive ? "page" : undefined} title={collapsed ? n.label : n.title}>
                <Icon name={n.icon} />
                <span>{n.label}</span>
              </a>
            );
          })}
          <div className="wt-sidebar-foot">
            <a href={href("validation")} onClick={linkClick} className={route.workspace === "validation" ? "active" : ""} title="Phase 0 compatibility fixtures (CUDA/NumPy and Sionna free-space checks)">
              <Icon name="check" />
              <span>Compatibility checks</span>
            </a>
            <p>Local only · no cloud services</p>
          </div>
        </nav>
        {connection.state === "offline" && (
          <div className="wt-banner wt-bad" role="alert">
            <strong>Local API unavailable.</strong> {connection.error} Recorded views cannot load until the API is running; nothing is shown in its place.
            <Button variant="ghost" onClick={refreshStatus}>
              Retry
            </Button>
          </div>
        )}
        <main className="wt-main" id="wt-main" data-workspace={route.workspace}>
          <WorkspaceBoundary key={route.workspace + ":" + route.nonce + ":" + retry} name={TITLES[route.workspace]} onRetry={() => setRetry((r) => r + 1)}>
            <Suspense fallback={<Loading>Opening {TITLES[route.workspace]}…</Loading>}>
              <View />
            </Suspense>
          </WorkspaceBoundary>
        </main>
        {immersive && (
          <button className="wt-exit-immersive" onClick={() => setImmersive(false)}>
            Exit immersive view <kbd>Esc</kbd>
          </button>
        )}
      </div>
    </ShellContext.Provider>
  );
}
