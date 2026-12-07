import { useState } from "react";
import { api, figureUrl, PRIMARY_PLAN, type Claim } from "../shell/app-api";
import { ShellToolbar, useBreadcrumb } from "../shell/context";
import { claimTone } from "../shell/evidence";
import { href, param, setParams } from "../shell/router";
import { Collapsible, DataTable, ErrorMessage, Link, Loading, Notice, Panel, Status, Tabs } from "../shell/ui";
import { fmt } from "../shell/format";
import { useLoad } from "../shell/useLoad";

type Section = { id: string; title: string; summary: string; claims: string[]; figures: string[]; tables: string[] };
/** Findings grouped for reading; the claim text and status always come verbatim from the register. */
const SECTIONS: Section[] = [
  { id: "execution", title: "Execution and reproducibility", summary: "What was run, how trials were grouped and what was excluded.", claims: ["C1"], figures: ["02-evaluation-workflow", "01-b1-b2-geometry"], tables: ["T00-trial-accounting", "T01-experiment-groups", "T02-environment", "T03-scenes", "T04-methods"] },
  { id: "accuracy", title: "Electromagnetic accuracy against FULL", summary: "REFIT and DISTANCE against the paired full recomputation on identical scenarios.", claims: ["C2", "C3"], figures: ["03-reflection-geometry", "04-distance-refit-coefficients", "08-all-path-channel", "09-power-error"], tables: ["T05-accuracy", "T06-paired-ratios"] },
  { id: "discovery", title: "Path loss, restoration and discovery", summary: "Whether reuse misses restored or new paths, and what DISCOVER recovers.", claims: ["C4", "C5", "C6"], figures: ["05-los-obstruction-timeline", "06-reflection-birth-timeline", "07-path-recall", "12-candidate-search"], tables: ["T09-discovery"] },
  { id: "scheduling", title: "ADAPT against ROUND_ROBIN", summary: "The frozen scheduler at equal count budgets, including the negative urban B6 result.", claims: ["C7", "C8"], figures: ["11-budget-p9-scheduling-1", "11-budget-p9-scheduling-0", "13-service-fairness", "24-ablations"], tables: ["T07-scheduling-missing-paths", "T08-scheduling"] },
  { id: "backend", title: "CPU and custom CUDA", summary: "Output equivalence, operation-level kernel time and complete-process time are separate questions.", claims: ["C9", "C10", "C11", "C20"], figures: ["16-backend-complete-process", "15-kernel-microbenchmark", "19-observed-crossover-points"], tables: ["T10-cpu-cuda-end-to-end", "T12-kernel-benchmark"] },
  { id: "cost", title: "Cost, FULL fallback and scalability", summary: "Complete-process time against FULL, B1/B2 and receiver scaling, and where the grazing guard forced FULL.", claims: ["C12", "C13"], figures: ["10-observed-pareto", "14-full-calls", "17-receiver-population", "18-b1-b2-scene-cost", "20-frame-time-distribution", "21-initialization-and-frames", "22-runtime-decomposition", "23-sampled-gpu-memory"], tables: ["T11-speed-vs-full", "T13-scalability", "T14-runtime-decomposition", "T18-full-fallback"] },
  { id: "heldout", title: "Held-out movement", summary: "New trajectories on existing geography; not held-out cities.", claims: ["C5", "C17"], figures: ["25-heldout-family-0", "25-heldout-family-1", "25-heldout-family-2", "25-heldout-family-3"], tables: ["T15-held-out"] },
  { id: "auxiliary", title: "Auxiliary studies: HOLD-4 and native coverage", summary: "Channel-only holding and native RadioMapSolver maps, separate from point-link inference.", claims: ["C14", "C15", "C16"], figures: ["S1-hold4-channel-nmse", "26-coverage-runtime-resolution", "27-coverage-runtime-sampling"], tables: ["T16-hold4", "T17-coverage", "T19-coverage-seed-spread"] },
  { id: "scope", title: "Not evaluated", summary: "Questions the evidence does not answer.", claims: ["C17", "C18", "C19"], figures: [], tables: [] },
];
type View = "findings" | "claims" | "artifacts" | "limitations";

function ClaimRow({ c }: { c: Claim }) {
  return (
    <li className="res-claim">
      <div>
        <span className="wt-mono">{c.id}</span>
        <Status tone={claimTone(c.status)}>{c.status}</Status>
      </div>
      <strong>{c.claim}</strong>
      <p>{c.evidence}</p>
    </li>
  );
}

function Figure({ name, title }: { name: string; title?: string }) {
  return (
    <figure className="wt-figure res-figure">
      <img src={figureUrl(name)} alt={`Published figure ${name}${title ? `: ${title}` : ""}`} loading="lazy" />
      <figcaption>
        {name}
        {title ? ` · ${title}` : ""}
      </figcaption>
    </figure>
  );
}

function Table({ name }: { name: string }) {
  const table = useLoad(`table:${name}`, (s) => api.table(PRIMARY_PLAN, name, s));
  if (table.error) return <ErrorMessage error={table.error} retry={table.reload} />;
  if (!table.data) return <Loading>Reading {name}…</Loading>;
  const t = table.data;
  return (
    <div className="res-table" aria-label={`Published table ${name}`}>
      <h4>
        {t.name} · {t.title}
      </h4>
      <DataTable
        rows={t.rows.map((r, i) => ({ r, i }))}
        rowKey={(x) => String(x.i)}
        maxHeight={380}
        columns={t.header.map((h, j) => ({ key: `${j}`, label: h, render: (x: { r: string[] }) => x.r[j] ?? "" }))}
      />
      {t.note && <p className="wt-muted">{t.note}</p>}
      <p className="wt-muted wt-mono">sha256 {fmt.short(t.sha256)}</p>
    </div>
  );
}

function SectionView({ section, claims }: { section: Section; claims: Claim[] }) {
  const [figure, setFigure] = useState(() => (param("figure") && section.figures.includes(param("figure")!) ? param("figure")! : section.figures[0] ?? ""));
  const [table, setTable] = useState(() => (param("table") && section.tables.includes(param("table")!) ? param("table")! : section.tables[0] ?? ""));
  const found = section.claims.map((id) => claims.find((c) => c.id === id)).filter((c): c is Claim => !!c);
  return (
    <Panel title={section.title} eyebrow="Finding" id={`res-${section.id}`}>
      <p>{section.summary}</p>
      <ul className="res-claims">
        {found.map((c) => (
          <ClaimRow key={c.id} c={c} />
        ))}
      </ul>
      {(section.figures.length > 0 || section.tables.length > 0) && (
        <div className="res-evidence">
          {section.figures.length > 0 && (
            <div>
              <label className="wt-field">
                Figure
                <select
                  aria-label="Section figure"
                  value={figure}
                  onChange={(e) => {
                    setFigure(e.target.value);
                    setParams({ figure: e.target.value });
                  }}
                >
                  {section.figures.map((f) => (
                    <option key={f}>{f}</option>
                  ))}
                </select>
              </label>
              {figure && <Figure name={figure} />}
            </div>
          )}
          {section.tables.length > 0 && (
            <div>
              <label className="wt-field">
                Table
                <select
                  aria-label="Section table"
                  value={table}
                  onChange={(e) => {
                    setTable(e.target.value);
                    setParams({ table: e.target.value });
                  }}
                >
                  {section.tables.map((t) => (
                    <option key={t}>{t}</option>
                  ))}
                </select>
              </label>
              {table && <Table name={table} />}
            </div>
          )}
        </div>
      )}
    </Panel>
  );
}

export default function Results() {
  const [view, setViewState] = useState<View>(() => (["findings", "claims", "artifacts", "limitations"].includes(param("view") ?? "") ? (param("view") as View) : "findings"));
  const [sectionId, setSectionId] = useState(() => (SECTIONS.some((s) => s.id === param("section")) ? param("section")! : "accuracy"));
  const claims = useLoad("claims", api.claims);
  const publication = useLoad("publication", (s) => api.publication(PRIMARY_PLAN, s));
  const [artifact, setArtifact] = useState("");
  const section = SECTIONS.find((s) => s.id === sectionId)!;
  useBreadcrumb(view === "findings" ? section.title : view === "claims" ? "Claims register" : view === "artifacts" ? "Figures and tables" : "Limitations");
  const setView = (v: View) => {
    setViewState(v);
    setParams({ view: v, figure: null, table: null });
  };
  const pub = publication.data && publication.data.available ? publication.data : null;
  return (
    <div className="wt-page res">
      <ShellToolbar>
        <span className="wt-badge primary" title="Frozen primary plan; figures and tables are sealed and read-only">
          {PRIMARY_PLAN} · sealed
        </span>
        <Link href={href("experiments", { plan: PRIMARY_PLAN })} className="wt-btn">
          Trials
        </Link>
      </ShellToolbar>
      <header className="wt-page-head">
        <div>
          <p className="wt-eyebrow">Phase 9 final evaluation</p>
          <h1>Results & Analytics</h1>
          <p>
            Findings from the frozen 418-trial matrix. FULL is a finite-budget numerical reference, not field truth. Statistical units are scenario realizations or run
            repetitions, never correlated frames.
          </p>
        </div>
        <Tabs<View>
          label="Results views"
          value={view}
          onChange={setView}
          options={[
            ["findings", "Findings"],
            ["claims", "Claims register"],
            ["artifacts", "All figures & tables"],
            ["limitations", "Limitations"],
          ]}
        />
      </header>
      {claims.error && <ErrorMessage error={claims.error} retry={claims.reload} />}
      {publication.error && <ErrorMessage error={publication.error} retry={publication.reload} />}
      {view === "findings" && (
        <div className="res-layout">
          <nav className="res-nav" aria-label="Findings">
            {SECTIONS.map((s) => (
              <button
                key={s.id}
                aria-current={s.id === sectionId ? "true" : undefined}
                className={s.id === sectionId ? "active" : ""}
                onClick={() => {
                  setSectionId(s.id);
                  setParams({ section: s.id, figure: null, table: null });
                }}
              >
                {s.title}
                <span>
                  {s.claims
                    .map((id) => claims.data?.claims.find((c) => c.id === id))
                    .filter(Boolean)
                    .map((c) => (
                      <i key={c!.id} className={`res-dot wt-${claimTone(c!.status)}`} title={`${c!.id}: ${c!.status}`} aria-hidden="true" />
                    ))}
                </span>
              </button>
            ))}
          </nav>
          {claims.data ? <SectionView key={section.id} section={section} claims={claims.data.claims} /> : !claims.error && <Loading>Reading claims register…</Loading>}
        </div>
      )}
      {view === "claims" && claims.data && (
        <Panel title="Claims register" eyebrow={`${claims.data.source} · sha256 ${fmt.short(claims.data.sha256)}`}>
          <p className="wt-muted">Quoted verbatim. Supported holds within the tested conditions stated; Conditional holds in some tested families only.</p>
          <ul className="res-claims">
            {claims.data.claims.map((c) => (
              <ClaimRow key={c.id} c={c} />
            ))}
          </ul>
        </Panel>
      )}
      {view === "artifacts" && (
        <div className="wt-grid-2">
          <Panel title="Published figures" eyebrow={pub ? `${pub.figures.length} figures · analysis ${fmt.short(pub.analysis_sha256)}` : "Publication"}>
            {!pub && !publication.error && <Loading />}
            {publication.data && !publication.data.available && <Notice tone="warn">{publication.data.reason}</Notice>}
            {pub && (
              <>
                <label className="wt-field">
                  Figure
                  <select aria-label="Published figure (all)" value={artifact || pub.figures[0]?.name} onChange={(e) => setArtifact(e.target.value)}>
                    {pub.figures.map((f) => (
                      <option key={f.name} value={f.name}>
                        {f.category} · {f.name}
                      </option>
                    ))}
                  </select>
                </label>
                <Figure name={artifact || pub.figures[0]?.name} title={pub.figures.find((f) => f.name === (artifact || pub.figures[0]?.name))?.title} />
                <p className="wt-muted">
                  Sealed {fmt.date(pub.created_at)}. {pub.note}
                </p>
              </>
            )}
          </Panel>
          <Panel title="Published tables" eyebrow={pub ? `${pub.tables.length} tables` : "Publication"}>
            {pub && (
              <ul className="res-tables">
                {pub.tables.map((t) => (
                  <li key={t.name}>
                    <Collapsible title={`${t.name} · ${t.title}`}>
                      <Table name={t.name} />
                    </Collapsible>
                  </li>
                ))}
              </ul>
            )}
          </Panel>
        </div>
      )}
      {view === "limitations" && (
        <Panel title="Limitations" eyebrow="docs/phase9/LIMITATIONS.md">
          <ul className="res-limits">
            <li>FULL is a finite-budget Sionna numerical reference, neither field measurement nor proof of complete path enumeration. Precision, recall, births and restorations are relative to FULL (C18).</li>
            <li>Supported domain: LOS plus one static planar reflection, vertical isotropic antennas, the 1 mm matching gate and the cos(incidence) ≥ 0.2 grazing guard.</li>
            <li>Every B2 multi-receiver workload, and the B1 4-receiver geometry cells, hit the grazing guard on every frame; their scalability results describe FULL cost, not incremental reuse (C12, T18).</li>
            <li>Principal families have five realizations; many cells have n=1. Bootstrap intervals are exploratory, not significance tests. Frames within a run are correlated.</li>
            <li>Held-out runs change movement on existing geography; no unseen city was tested (C17). No literature review was performed, so no novelty is claimed (C19).</li>
            <li>Timings are workstation observations (laptop RTX 3060, Windows) without isolation or thermal control. Complete-process time includes Python import, Sionna initialization and scene load (~32–43 s of a ~40–56 s B2 run).</li>
            <li>Kernel ratios exclude one-time CUDA context creation (2.5 s) and NVRTC (0.29 s) and do not transfer to frames (C10, C11). No validated crossover or AUTO backend rule exists (C20).</li>
            <li>Coverage maps are native noncoherent matched-receiver cell averages: not point channels, not incremental, not custom-CUDA accelerated. Zero cells do not prove absence; seeds give timing repeats only (C15, C16).</li>
            <li>Not implemented in WAVE TWIN: multibounce, diffraction, diffuse scattering, Doppler, moving-reflector reuse, interference or network simulation.</li>
          </ul>
        </Panel>
      )}
    </div>
  );
}
