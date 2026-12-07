import type { DeviceTelemetry } from "../generated/DeviceTelemetry";
import { api, getJson, PRIMARY_PLAN, type Claim, type LibraryItem } from "../shell/app-api";
import { useShell } from "../shell/context";
import { href } from "../shell/router";
import { ErrorMessage, Icon, Link, Loading, Metric, Notice, Panel, Status } from "../shell/ui";
import { fmt, stateTone } from "../shell/format";
import { useLoad } from "../shell/useLoad";
import { claimTone } from "../shell/evidence";

const ACTIONS: { title: string; text: string; to: string; icon: string }[] = [
  { title: "Explore B1", text: "332 × 331 m Indiranagar scene: buildings, materials and provenance", to: href("scene"), icon: "city" },
  { title: "Explore B2 aerial", text: "1.28 km scene from above (visual chunks never change RF geometry)", to: href("scene", { scene: "bengaluru-indiranagar-1200", camera: "top" }), icon: "city" },
  { title: "Replay a dynamic recording", text: "Exact recorded frames on B2 roads; computation and playback are separate", to: href("dynamic", { run: "p8-b2-intersection-recorded" }), icon: "radio" },
  { title: "Inspect incremental methods", text: "REFIT, DISCOVER, ADAPT paths and FULL fallback per frame", to: href("research"), icon: "radio" },
  { title: "Coverage maps", text: "Native Sionna radio maps (noncoherent cell averages)", to: href("coverage"), icon: "coverage" },
  { title: "Final results", text: "Findings, claims register, 32 figures and 20 tables", to: href("results"), icon: "chart" },
  { title: "GPU Profiler", text: "Device sensors, kernel microbenchmark and its limits", to: href("gpu"), icon: "chip" },
  { title: "Guided demonstrations", text: "Eleven examples, each opening a real recording", to: href("demos"), icon: "demo" },
];
// Separate kinds of evidence that must not be conflated (claims quoted verbatim from the register).
const EVIDENCE: [string, string][] = [
  ["C9", "Output equivalence (CPU vs custom CUDA)"],
  ["C10", "Kernel microbenchmark speed"],
  ["C11", "Complete application latency"],
  ["C7", "ADAPT against ROUND_ROBIN"],
  ["C12", "B2 multi-receiver incremental reuse"],
];

function Recent({ kind, title, open }: { kind: "research" | "dynamic" | "coverage"; title: string; open: (i: LibraryItem) => string }) {
  const page = useLoad(kind, (s) => api.library(kind, 0, "", "", s));
  return (
    <Panel title={title} actions={<Link href={href("library", { tab: kind })}>All {page.data?.total ?? ""}</Link>}>
      {page.error && <ErrorMessage error={page.error} retry={page.reload} />}
      {page.loading && !page.data && <Loading />}
      <ul className="ov-list">
        {page.data?.items.slice(0, 5).map((i) => (
          <li key={i.id}>
            <Link href={open(i)}>{i.id}</Link>
            <span>
              {[i.scene_label, i.method, i.backend, i.name].filter(Boolean).join(" · ")}
            </span>
            <Status tone={stateTone(i.state)}>{i.state ?? "unknown"}</Status>
          </li>
        ))}
      </ul>
    </Panel>
  );
}

export default function Overview() {
  const { connection, readOnly } = useShell();
  const overview = useLoad("overview", api.overview);
  const scenes = useLoad("scenes", api.scenes);
  const claims = useLoad("claims", api.claims);
  const experiments = useLoad("experiments", api.experiments);
  const telemetry = useLoad("telemetry", (s) => getJson<DeviceTelemetry>("/api/research/gpu/telemetry", s));
  const primary = experiments.data?.experiments.find((e) => e.id === PRIMARY_PLAN);
  const claim = (id: string): Claim | undefined => claims.data?.claims.find((c) => c.id === id);
  const counts = overview.data?.counts;
  return (
    <div className="wt-page ov">
      <header className="wt-page-head">
        <div>
          <p className="wt-eyebrow">Local urban wireless digital twin</p>
          <h1>WAVE TWIN</h1>
          <p>
            Ray-traced radio propagation (Sionna RT, full recomputation as the numerical reference) and incremental path-tracking methods on two real Bengaluru
            scenes, with a frozen 418-trial evaluation. Everything runs locally; no cloud services.
          </p>
        </div>
        <Status tone={connection.state === "offline" ? "bad" : readOnly ? "warn" : connection.state === "online" ? "ok" : "neutral"} title={connection.status?.mode_detail}>
          {connection.state === "offline" ? "API offline" : readOnly ? "Read-only evidence mode" : connection.state === "online" ? "Simulation API" : "Connecting"}
        </Status>
      </header>
      {readOnly && (
        <Notice tone="warn" title="Read-only evidence server">
          Recordings, maps, experiments and results can be inspected. Starting simulations, saving scenarios and per-frame paired comparisons need the normal API (see{" "}
          <Link href={href("settings")}>Settings → Launch</Link>).
        </Notice>
      )}
      <section aria-label="Quick actions" className="ov-actions">
        {ACTIONS.map((a) => (
          <Link key={a.title} href={a.to} className="wt-card-link">
            <Icon name={a.icon} size={20} />
            <strong>{a.title}</strong>
            <p>{a.text}</p>
          </Link>
        ))}
      </section>
      <div className="wt-grid-2">
        <Panel title="Scenes" eyebrow="Canonical geometry">
          {scenes.error && <ErrorMessage error={scenes.error} retry={scenes.reload} />}
          {scenes.loading && !scenes.data && <Loading />}
          <div className="ov-scenes">
            {scenes.data?.scenes.map((s) => {
              const st = s.statistics as { buildings: number; roads: number; electromagnetic_triangles: number; visual_triangles: number; dimensions_m: number[]; tagged_heights: number; levels_heights: number; default_heights: number };
              const label = s.id === "bengaluru-indiranagar-300" ? "B1" : s.id === "bengaluru-indiranagar-1200" ? "B2" : s.id;
              return (
                <Link key={s.id} href={href("scene", { scene: s.id })} className="wt-card-link">
                  <strong>
                    {label} · {s.name}
                  </strong>
                  <p>
                    {st.dimensions_m[0].toFixed(0)} × {st.dimensions_m[1].toFixed(0)} m · {st.buildings.toLocaleString()} buildings · {st.roads.toLocaleString()} roads
                  </p>
                  <p>
                    {st.electromagnetic_triangles.toLocaleString()} RF triangles · {st.visual_triangles.toLocaleString()} visual-only triangles
                  </p>
                  <p>
                    Heights: {st.tagged_heights} tagged, {st.levels_heights} from levels, {st.default_heights} default (estimated)
                  </p>
                </Link>
              );
            })}
          </div>
        </Panel>
        <Panel title="Evaluation evidence" eyebrow="Phase 9 · frozen" actions={<Link href={href("results")}>Open results</Link>}>
          <div className="wt-metrics">
            <Metric label="Primary trials" value={primary ? `${primary.completed}/${primary.planned}` : "—"} note={primary ? `${PRIMARY_PLAN} · ${primary.state}` : undefined} />
            <Metric label="Figures / tables" value={overview.data?.publication ? `${overview.data.publication.figures} / ${overview.data.publication.tables}` : "—"} note="Sealed publication manifest" />
            <Metric label="Claims" value={claims.data ? claims.data.claims.length : "—"} note="Register with stated scope" />
          </div>
          {claims.error && <ErrorMessage error={claims.error} retry={claims.reload} />}
          <ul className="ov-claims">
            {EVIDENCE.map(([id, label]) => {
              const c = claim(id);
              return (
                <li key={id}>
                  <div>
                    <strong>{label}</strong>
                    {c && <Status tone={claimTone(c.status)}>{c.status}</Status>}
                  </div>
                  <p>{c ? c.evidence : claims.loading ? "Loading…" : "Unavailable"}</p>
                </li>
              );
            })}
          </ul>
          <p className="wt-muted">FULL is a finite-budget numerical reference, not field truth. No physical-world accuracy, unseen-city generalization or novelty was evaluated.</p>
        </Panel>
      </div>
      <div className="wt-grid">
        <Recent kind="research" title="Recent research recordings" open={(i) => href("research", { run: i.id })} />
        <Recent kind="dynamic" title="Recent dynamic recordings" open={(i) => href("dynamic", { run: i.id })} />
        <Recent kind="coverage" title="Recent coverage maps" open={(i) => href("coverage", { map: i.id })} />
      </div>
      <div className="wt-grid">
        <Panel title="Stored evidence" eyebrow="Local data">
          {overview.error && <ErrorMessage error={overview.error} retry={overview.reload} />}
          <div className="wt-metrics">
            <Metric label="Research" value={counts?.research ?? "—"} />
            <Metric label="Dynamic" value={counts?.dynamic ?? "—"} />
            <Metric label="Coverage" value={counts?.coverage ?? "—"} />
            <Metric label="Static" value={counts?.static ?? "—"} />
          </div>
          <p className="wt-muted">Counts of recording folders with a readable manifest, including test and cancelled runs.</p>
        </Panel>
        <Panel title="Hardware" eyebrow="Device-wide sample">
          {telemetry.error && <p className="wt-muted">GPU telemetry unavailable: {telemetry.error}</p>}
          {telemetry.data && (
            <dl className="wt-kv">
              <dt>Device</dt>
              <dd>{telemetry.data.device ?? "Unavailable"}</dd>
              <dt>Driver</dt>
              <dd>{telemetry.data.driver ?? "Unavailable"}</dd>
              <dt>Memory in use</dt>
              <dd>
                {telemetry.data.memory_used_mb == null ? "Unavailable" : `${telemetry.data.memory_used_mb.toFixed(0)} / ${telemetry.data.memory_total_mb?.toFixed(0) ?? "?"} MiB`}
              </dd>
              <dt>Sampled</dt>
              <dd>{fmt.date(telemetry.data.sampled_at)}</dd>
            </dl>
          )}
          <p className="wt-muted">One sample when this page opened; whole-device values, not attributable to WAVE TWIN. Live sampling is in the GPU Profiler.</p>
        </Panel>
        <Panel title="Environment" eyebrow="Local API process">
          {overview.data && (
            <dl className="wt-kv">
              <dt>Python</dt>
              <dd>{overview.data.environment.python}</dd>
              <dt>Platform</dt>
              <dd>{overview.data.environment.platform}</dd>
              {Object.entries(overview.data.environment.packages)
                .slice(0, 6)
                .map(([k, v]) => (
                  <div key={k} style={{ display: "contents" }}>
                    <dt>{k}</dt>
                    <dd>{v}</dd>
                  </div>
                ))}
            </dl>
          )}
          <p className="wt-muted">
            The API never initializes CUDA; solvers run in leased worker processes. <Link href={href("settings")}>Full environment</Link>
          </p>
        </Panel>
      </div>
    </div>
  );
}
