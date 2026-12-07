import { api } from "../shell/app-api";
import { useShell } from "../shell/context";
import { DEFAULTS, resetPreferences, setPreferences, usePreferences, type Preferences } from "../preferences";
import { Button, ErrorMessage, Loading, Notice, Panel, Status } from "../shell/ui";
import { useLoad } from "../shell/useLoad";

type Field = {
  key: keyof Preferences;
  label: string;
  effect: string;
  options: readonly (string | number | boolean)[];
  text?: (v: string | number | boolean) => string;
};
const FIELDS: Field[] = [
  { key: "quality", label: "Default rendering quality", effect: "Initial preset in Scene Studio and Simulation Lab: visual facade detail, shadow resolution and pixel ratio. Can still be changed per view.", options: ["Performance", "Balanced", "Ultra"] },
  { key: "shadows", label: "Shadows", effect: "Initial shadow state in Scene Studio and Dynamic scenarios.", options: [true, false], text: (v) => (v ? "On" : "Off") },
  {
    key: "pixelRatioCap",
    label: "Pixel-ratio cap",
    effect: "Upper bound on the device-pixel ratio of every 3D city view; applies immediately. Lower values reduce GPU load on high-DPI displays.",
    options: ["preset", "1", "1.25", "1.5"],
    text: (v) => (v === "preset" ? "Use preset (1, 1.5 or 2)" : `At most ${v}×`),
  },
  { key: "defaultCamera", label: "Default camera", effect: "Initial camera in Scene Studio and Simulation Lab unless a link specifies one.", options: ["Perspective", "Top-down"] },
  { key: "playbackSpeed", label: "Default playback speed", effect: "Initial replay speed of recorded frames. Playback never recomputes physics.", options: [0.5, 1, 2, 4], text: (v) => `${v}×` },
  { key: "entityLabels", label: "Entity labels", effect: "Transmitter, receiver and vehicle labels in Simulation Lab views opened after the change.", options: [true, false], text: (v) => (v ? "Shown" : "Hidden") },
  { key: "sidebarCollapsed", label: "Navigation sidebar", effect: "Collapsed to icons or expanded; same as the header toggle.", options: [false, true], text: (v) => (v ? "Collapsed" : "Expanded") },
];

export default function Settings() {
  const prefs = usePreferences();
  const { connection, readOnly, refreshStatus } = useShell();
  const overview = useLoad("overview", api.overview);
  const changed = FIELDS.filter((f) => prefs[f.key] !== DEFAULTS[f.key]).length;
  const limits = connection.status?.limits ?? overview.data?.limits;
  return (
    <div className="wt-page settings">
      <header className="wt-page-head">
        <div>
          <p className="wt-eyebrow">Local preferences</p>
          <h1>Settings</h1>
          <p>Interface and rendering preferences are stored only in this browser (a few hundred bytes). They never change solver settings, RF geometry or recorded results.</p>
        </div>
      </header>
      <div className="wt-grid-2">
        <Panel
          title="Rendering and interface"
          eyebrow={changed ? `${changed} changed from defaults` : "Defaults"}
          actions={
            <Button onClick={resetPreferences} disabled={!changed}>
              Reset to defaults
            </Button>
          }
        >
          <div className="set-fields">
            {FIELDS.map((f) => (
              <label key={f.key} className="wt-field set-field">
                {f.label}
                <select
                  aria-label={f.label}
                  value={String(prefs[f.key])}
                  onChange={(e) => {
                    const raw = e.target.value;
                    const value = f.options.find((o) => String(o) === raw);
                    if (value !== undefined) setPreferences({ [f.key]: value } as Partial<Preferences>);
                  }}
                >
                  {f.options.map((o) => (
                    <option key={String(o)} value={String(o)}>
                      {f.text ? f.text(o) : String(o)}
                    </option>
                  ))}
                </select>
                <small>{f.effect}</small>
              </label>
            ))}
          </div>
          <p className="wt-muted">Performance presets change rendering only, never physics. Saved immediately.</p>
        </Panel>
        <div className="set-side">
          <Panel
            title="Backend connection"
            actions={
              <Button variant="ghost" onClick={refreshStatus}>
                Refresh
              </Button>
            }
          >
            <p>
              <Status tone={connection.state === "offline" ? "bad" : readOnly ? "warn" : connection.state === "online" ? "ok" : "neutral"}>
                {connection.state === "offline" ? "Offline" : readOnly ? "Read-only evidence server" : connection.state === "online" ? "Simulation API" : "Connecting"}
              </Status>
            </p>
            <p className="wt-muted">{connection.status?.mode_detail ?? connection.error ?? ""}</p>
            {connection.status && (
              <dl className="wt-kv">
                <dt>Application</dt>
                <dd>
                  {connection.status.application} {connection.status.version}
                </dd>
                <dt>CUDA in API process</dt>
                <dd>{connection.status.gpu_initialized_in_api ? "Initialized" : "Never initialized (workers only)"}</dd>
                <dt>Active jobs</dt>
                <dd>
                  {Object.entries(connection.status.active_runs)
                    .map(([k, v]) => `${k}: ${v == null ? "unavailable" : v.length}`)
                    .join(" · ")}
                </dd>
              </dl>
            )}
          </Panel>
          <Panel title="Launch" eyebrow="Windows PowerShell · local only">
            <p>From the project folder:</p>
            <pre className="set-code">{`.\\scripts\\launch.ps1                 # read-only evidence (API 8017, UI 4173)
.\\scripts\\launch.ps1 -Mode Simulation # normal API 8010, dev UI 5174
.\\scripts\\launch.ps1 -Status          # show what is running
.\\scripts\\launch.ps1 -Stop            # stop only processes it started`}</pre>
            <p className="wt-muted">
              The launcher never stops other applications and never changes the execution policy. Simulation mode refuses to start while a CLI supervisor runs or any
              recorded run or experiment is nonterminal, because API startup recovery would rewrite them. See docs/phase10/APPLICATION_GUIDE.md.
            </p>
          </Panel>
        </div>
      </div>
      <div className="wt-grid-2">
        <Panel title="Application limits" eyebrow="Contract boundaries">
          {!limits ? (
            <Loading />
          ) : (
            <dl className="wt-kv">
              {Object.entries(limits).map(([k, v]) => (
                <div key={k} style={{ display: "contents" }}>
                  <dt>{k.replaceAll("_", " ")}</dt>
                  <dd>{typeof v === "number" ? v.toLocaleString() : v}</dd>
                </div>
              ))}
            </dl>
          )}
          <Notice>The 64-receiver / 16-vehicle cap is an application safety boundary, not a measured GPU maximum.</Notice>
        </Panel>
        <Panel title="Environment" eyebrow="API process">
          {overview.error && <ErrorMessage error={overview.error} retry={overview.reload} />}
          {overview.data && (
            <dl className="wt-kv">
              <dt>Python</dt>
              <dd>{overview.data.environment.python}</dd>
              <dt>Platform</dt>
              <dd>{overview.data.environment.platform}</dd>
              <dt>Processor</dt>
              <dd>{overview.data.environment.processor ?? "Unavailable"}</dd>
              {Object.entries(overview.data.environment.packages).map(([k, v]) => (
                <div key={k} style={{ display: "contents" }}>
                  <dt>{k}</dt>
                  <dd>{v}</dd>
                </div>
              ))}
            </dl>
          )}
          <p className="wt-muted">Pinned versions; dependencies are not upgraded by the application.</p>
        </Panel>
      </div>
    </div>
  );
}
