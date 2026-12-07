import { api, PRIMARY_PLAN, type LibraryKind } from "../shell/app-api";
import { useShell } from "../shell/context";
import { href } from "../shell/router";
import { Link, Loading, Notice, Status } from "../shell/ui";
import { useLoad } from "../shell/useLoad";

type Check = { kind: LibraryKind | "scene" | "experiment" | "publication"; id: string };
type Demo = { title: string; shows: string; look: string; caveat: string; to: string; checks: Check[]; needsApi?: string };
const B2 = "bengaluru-indiranagar-1200";

/** Every example opens an existing recording; none runs a simulation or substitutes data. */
const DEMOS: Demo[] = [
  {
    title: "1 · B1 Indiranagar scene",
    shows: "The 332 × 331 m canonical scene: 197 buildings, 35 roads, RF materials and provenance.",
    look: "Select a building to see its material, height source (tagged, levels or default) and stable identity.",
    caveat: "Most heights are estimated from levels or a default; they are labelled as such.",
    to: href("scene", { scene: "bengaluru-indiranagar-300" }),
    checks: [{ kind: "scene", id: "bengaluru-indiranagar-300" }],
  },
  {
    title: "2 · B2 aerial overview",
    shows: "The 1279 × 1278 m B2 scene (3,157 buildings, 41,406 RF triangles) from above.",
    look: "Visual chunks and facade detail load progressively; RF geometry is unchanged by quality settings.",
    caveat: "Large scene: first load takes several seconds and the frame rate depends on the GPU and quality preset.",
    to: href("scene", { scene: B2, camera: "top" }),
    checks: [{ kind: "scene", id: B2 }],
  },
  {
    title: "3 · B2 street level",
    shows: "The same B2 geometry from a pedestrian-height camera.",
    look: "Use the Street, Top and Perspective camera modes; Fit and Reset frame the scene.",
    caveat: "Street view is a visualization; it does not change any computed result.",
    to: href("scene", { scene: B2, camera: "street" }),
    checks: [{ kind: "scene", id: B2 }],
  },
  {
    title: "4 · Recorded static B2 solve",
    shows: "A completed full-recomputation (Sionna RT) static job on B2 with its computed paths.",
    look: "Paths keep LOS/specular labels, absolute delays and source primitives.",
    caveat: "A static numerical result, not a field measurement.",
    to: href("scene", { scene: B2, run: "p8-b2-static-verified" }),
    checks: [{ kind: "static", id: "p8-b2-static-verified" }],
  },
  {
    title: "5 · Dynamic replay at a B2 intersection",
    shows: "Recorded vehicles with mounted and stationary receivers; every frame is a full recomputation.",
    look: "Playback controls replay recorded frames; they never recompute. Interpolated motion is labelled visual-only and hides paths.",
    caveat: "Motion is reconstructed from the scenario clock, not browser time.",
    to: href("dynamic", { run: "p8-b2-intersection-recorded" }),
    checks: [{ kind: "dynamic", id: "p8-b2-intersection-recorded" }],
  },
  {
    title: "6 · LOS blockage and restoration",
    shows: "REFIT on a controlled scene where an obstacle blocks and restores the direct path.",
    look: "Step through frames: blocked paths disappear when validation fails; refresh frames are marked as FULL fallback.",
    caveat: "Controlled geometry. Reuse cannot discover new path births by itself.",
    to: href("research", { run: "p3-los-obstruction-refit-k4-20261206T164652Z", reference: "p3-los-obstruction-full-20261206T164652Z" }),
    checks: [
      { kind: "research", id: "p3-los-obstruction-refit-k4-20261206T164652Z" },
      { kind: "research", id: "p3-los-obstruction-full-20261206T164652Z" },
    ],
    needsApi: "Per-frame overlay against FULL",
  },
  {
    title: "7 · Reflection birth found by DISCOVER",
    shows: "A reflection that enters a finite wall during motion, found by the independent candidate search.",
    look: "Search diagnostics show bounded candidates; only accepted, validated candidates become active paths.",
    caveat: "Apparent births are relative to the paired FULL recording, not physical births.",
    to: href("research", { run: "p4-p4-reflection-entry-discover-k4-r0-20261206T181430Z", reference: "p4-p4-reflection-entry-full-r0-20261206T181430Z" }),
    checks: [
      { kind: "research", id: "p4-p4-reflection-entry-discover-k4-r0-20261206T181430Z" },
      { kind: "research", id: "p4-p4-reflection-entry-full-r0-20261206T181430Z" },
    ],
    needsApi: "Per-frame overlay against FULL",
  },
  {
    title: "8 · B1 urban reflections with REFIT",
    shows: "Physics-aware coefficient refitting of supported planar reflections on B1.",
    look: "Paths reused this frame against those recomputed; the grazing guard (cos ≥ 0.2) forces FULL where needed.",
    caveat: "Agreement with FULL is numerical, not physical validation.",
    to: href("research", { run: "p3-urban-reflections-refit-k4-20261206T164652Z", reference: "p3-urban-reflections-full-20261206T164652Z" }),
    checks: [
      { kind: "research", id: "p3-urban-reflections-refit-k4-20261206T164652Z" },
      { kind: "research", id: "p3-urban-reflections-full-20261206T164652Z" },
    ],
    needsApi: "Per-frame overlay against FULL",
  },
  {
    title: "9 · ADAPT scheduling on B1 urban routes",
    shows: "The frozen ADAPT scheduler with count budget B=6 (reflected reconstruction attempts; not wall time), three receivers.",
    look: "Risk is a scheduling score from observable state, not a probability or RF power. Compare with ROUND_ROBIN in Method Comparison.",
    caveat: "ADAPT is not better than ROUND_ROBIN overall; in this urban B6 family it was worse (claim C7).",
    to: href("research", { run: "p5-p5-urban-multi-adapt-b6-r0-20261206T190810Z", reference: "p5-p5-urban-multi-full-r0-20261206T190810Z" }),
    checks: [
      { kind: "research", id: "p5-p5-urban-multi-adapt-b6-r0-20261206T190810Z" },
      { kind: "research", id: "p5-p5-urban-multi-full-r0-20261206T190810Z" },
    ],
    needsApi: "Per-frame overlay against FULL",
  },
  {
    title: "10 · B2 multi-transmitter coverage map",
    shows: "Native Sionna RadioMapSolver map on B2: 5 m cells, two independently powered transmitters.",
    look: "Display settings (palette, opacity, range) never trigger recomputation; statistics come from raw linear gain.",
    caveat: "Noncoherent cell averages for an ideal matched receiver; zero estimates do not prove physical absence. Not incremental.",
    to: href("coverage", { map: "p8-coverage-multi-20261207T053548Z" }),
    checks: [{ kind: "coverage", id: "p8-coverage-multi-20261207T053548Z" }],
  },
  {
    title: "11 · Final evaluation results",
    shows: "The frozen 418-trial matrix: findings, claims register, figures and tables.",
    look: "Each finding links its claim status to the exact figure and table that support it.",
    caveat: "Kernel speedups are operation-level; complete-application CUDA latency was not reduced (C11).",
    to: href("results"),
    checks: [
      { kind: "experiment", id: PRIMARY_PLAN },
      { kind: "publication", id: PRIMARY_PLAN },
    ],
  },
];

async function exists(c: Check, signal: AbortSignal): Promise<boolean> {
  if (c.kind === "scene") return (await api.scenes(signal)).scenes.some((s) => s.id === c.id);
  if (c.kind === "experiment") return (await api.experiments(signal)).experiments.some((e) => e.id === c.id && e.completed === e.planned);
  if (c.kind === "publication") return (await api.publication(c.id, signal)).available;
  const page = await api.library(c.kind, 0, c.id, "", signal);
  return page.items.some((i) => i.id === c.id && i.state === "completed");
}

function DemoCard({ demo }: { demo: Demo }) {
  const { readOnly } = useShell();
  const check = useLoad(demo.title, async (s) => {
    const results = await Promise.all(demo.checks.map((c) => exists(c, s)));
    return results.every(Boolean);
  });
  const ok = check.data === true;
  return (
    <article className="demo-card" aria-label={demo.title}>
      <header>
        <h2>{demo.title}</h2>
        {check.loading ? (
          <Status tone="neutral">Checking</Status>
        ) : check.error ? (
          <Status tone="bad" title={check.error}>
            Check failed
          </Status>
        ) : ok ? (
          <Status tone="ok">Recording available</Status>
        ) : (
          <Status tone="bad">Missing</Status>
        )}
      </header>
      <p>{demo.shows}</p>
      <dl className="wt-kv">
        <dt>Look for</dt>
        <dd>{demo.look}</dd>
        <dt>Caveat</dt>
        <dd>{demo.caveat}</dd>
        {demo.needsApi && readOnly && (
          <>
            <dt>Read-only</dt>
            <dd>{demo.needsApi} needs the normal API; the recording itself opens.</dd>
          </>
        )}
      </dl>
      {ok ? (
        <Link href={demo.to} className="wt-btn wt-btn-primary">
          Open
        </Link>
      ) : (
        <span className="wt-muted">{check.loading ? "" : "Not opened: the referenced evidence was not found, and nothing is substituted."}</span>
      )}
    </article>
  );
}

export default function Demonstrations() {
  return (
    <div className="wt-page">
      <header className="wt-page-head">
        <div>
          <p className="wt-eyebrow">Guided tour</p>
          <h1>Demonstrations</h1>
          <p>Eleven examples that open existing recordings in the relevant workspace. Nothing here starts a simulation; each card checks that its recording is present first.</p>
        </div>
      </header>
      <Notice>Open a card, then return with the browser Back button or the Overview link. Server-side jobs, if any, are unaffected by navigation.</Notice>
      <div className="demo-grid">
        {DEMOS.length === 0 ? (
          <Loading />
        ) : (
          DEMOS.map((d) => <DemoCard key={d.title} demo={d} />)
        )}
      </div>
    </div>
  );
}
