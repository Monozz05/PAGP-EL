import { useRef, useState } from "react";
import { request as researchRequest } from "../research-api";
import { api, figureUrl, PRIMARY_PLAN, type LibraryItem, type LibraryKind } from "../shell/app-api";
import { useBreadcrumb } from "../shell/context";
import { href, param, setParams } from "../shell/router";
import { DataTable, ErrorMessage, Link, Loading, Notice, Pager, Panel, Status, Tabs } from "../shell/ui";
import { fmt, stateTone } from "../shell/format";
import { useLoad } from "../shell/useLoad";

type Tab = LibraryKind | "scenes" | "experiments" | "published" | "benchmarks";
const TABS: [Tab, string][] = [
  ["research", "Research recordings"],
  ["dynamic", "Dynamic recordings"],
  ["coverage", "Coverage maps"],
  ["static", "Static solves"],
  ["scenes", "Scenes"],
  ["experiments", "Experiments"],
  ["published", "Figures & tables"],
  ["benchmarks", "Benchmarks"],
];
const STATES = ["", "completed", "failed", "cancelled", "running", "queued", "paused"];
const SCENES: Record<string, string> = { "bengaluru-indiranagar-300": "B1", "bengaluru-indiranagar-1200": "B2" };

function openLink(i: LibraryItem): string | null {
  if (i.kind === "dynamic") return href("dynamic", { run: i.id });
  if (i.kind === "research") return href("research", { run: i.id });
  if (i.kind === "coverage") return href("coverage", { map: i.id });
  if (i.kind === "static" && i.scene_id && SCENES[i.scene_id]) return href("scene", { scene: i.scene_id, run: i.id });
  return null;
}
function exportLink(i: LibraryItem): [string, string] | null {
  if (i.state !== "completed") return null;
  if (i.kind === "coverage") return [`/api/coverage/${encodeURIComponent(i.id)}/export.csv`, "CSV"];
  if (i.kind === "static") return [`/api/jobs/${encodeURIComponent(i.id)}/result`, "JSON"];
  if (i.kind === "research") return [`/api/research/runs/${encodeURIComponent(i.id)}`, "Manifest"];
  if (i.kind === "dynamic") return [`/api/dynamic/runs/${encodeURIComponent(i.id)}`, "Manifest"];
  return null;
}

function Recordings({ kind }: { kind: LibraryKind }) {
  const [offset, setOffset] = useState(0);
  const [text, setText] = useState(() => param("q") ?? "");
  const [q, setQ] = useState(text);
  const [state, setState] = useState("");
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const page = useLoad(`${kind}:${offset}:${q}:${state}`, (s) => api.library(kind, offset, q, state, s));
  const search = (value: string) => {
    setText(value);
    clearTimeout(timer.current);
    // Debounced: filtering reads cached run summaries on the server, still bounded per request.
    timer.current = setTimeout(() => {
      setQ(value.trim());
      setOffset(0);
      setParams({ q: value.trim() || null });
    }, 300);
  };
  return (
    <Panel>
      <div className="lib-filters">
        <label className="wt-field">
          Search
          <input aria-label="Search recordings" value={text} onChange={(e) => search(e.target.value)} placeholder="id, scene (B1/B2), method, backend, name" />
        </label>
        <label className="wt-field">
          State
          <select
            aria-label="Filter by state"
            value={state}
            onChange={(e) => {
              setState(e.target.value);
              setOffset(0);
            }}
          >
            {STATES.map((s) => (
              <option key={s} value={s}>
                {s || "All states"}
              </option>
            ))}
          </select>
        </label>
        {page.loading && <span className="wt-muted">Loading…</span>}
      </div>
      {page.error && <ErrorMessage error={page.error} retry={page.reload} />}
      {!page.data && !page.error && <Loading />}
      {page.data && (
        <>
          <DataTable<LibraryItem>
            rows={page.data.items}
            rowKey={(i) => i.id}
            empty="No recording matches."
            columns={[
              {
                key: "id",
                label: "Recording",
                render: (i) => {
                  const to = openLink(i);
                  return to ? <Link href={to}>{i.id}</Link> : <span className="wt-mono">{i.id}</span>;
                },
              },
              { key: "scene", label: "Scene", render: (i) => i.scene_label ?? (i.scene_id ? i.scene_id : "Controlled") },
              { key: "what", label: kind === "coverage" ? "Source" : "Scenario / method", render: (i) => (kind === "coverage" ? i.source_kind ?? "—" : [i.name, i.method, i.backend].filter(Boolean).join(" · ") || "—") },
              ...(kind === "dynamic" || kind === "research"
                ? [
                    { key: "rx", label: "Receivers", numeric: true, render: (i: LibraryItem) => i.receivers ?? "—" },
                    { key: "frames", label: "Frames", numeric: true, render: (i: LibraryItem) => `${i.frames ?? "—"}/${i.expected_frames ?? "—"}` },
                  ]
                : []),
              { key: "state", label: "State", render: (i) => <Status tone={stateTone(i.state)} title={i.error ?? i.stage ?? undefined}>{i.state ?? "unknown"}</Status> },
              { key: "created", label: "Created", render: (i) => fmt.date(i.created_at) },
              {
                key: "export",
                label: "Export",
                render: (i) => {
                  const e = exportLink(i);
                  return e ? (
                    <a className="wt-link" href={e[0]} target="_blank" rel="noreferrer" aria-label={`${e[1]} of ${i.id}`}>
                      {e[1]}
                    </a>
                  ) : (
                    "—"
                  );
                },
              },
            ]}
          />
          <Pager offset={offset} limit={25} total={page.data.total} onChange={setOffset} label="recordings" />
          <p className="wt-muted">Newest first. Pages of 25 are read from top-level manifests; test, cancelled and failed recordings are listed and labelled, never hidden.</p>
        </>
      )}
    </Panel>
  );
}

function Scenes() {
  const scenes = useLoad("scenes", api.scenes);
  if (scenes.error) return <ErrorMessage error={scenes.error} retry={scenes.reload} />;
  if (!scenes.data) return <Loading />;
  return (
    <Panel>
      <DataTable
        rows={scenes.data.scenes}
        rowKey={(s) => s.id}
        columns={[
          { key: "id", label: "Scene", render: (s) => <Link href={href("scene", { scene: s.id })}>{(SCENES[s.id] ? SCENES[s.id] + " · " : "") + s.name}</Link> },
          { key: "b", label: "Buildings", numeric: true, render: (s) => String((s.statistics as { buildings?: number }).buildings ?? "—") },
          { key: "rf", label: "RF triangles", numeric: true, render: (s) => ((s.statistics as { electromagnetic_triangles?: number }).electromagnetic_triangles ?? 0).toLocaleString() },
          { key: "acq", label: "Acquired", render: (s) => fmt.date(s.acquired_at) },
          { key: "sha", label: "Scene hash", render: (s) => <span className="wt-mono" title={s.scene_sha256}>{fmt.short(s.scene_sha256)}</span> },
        ]}
      />
      <p className="wt-muted">Canonical scenes are immutable beneath their hash. Raw OpenStreetMap evidence is kept under data/raw.</p>
    </Panel>
  );
}

function Experiments() {
  const list = useLoad("experiments", api.experiments);
  const aux = useLoad("auxiliary", api.auxiliary);
  return (
    <Panel>
      {list.error && <ErrorMessage error={list.error} retry={list.reload} />}
      {list.data && (
        <DataTable
          rows={list.data.experiments}
          rowKey={(e) => e.id}
          columns={[
            { key: "id", label: "Plan", render: (e) => <Link href={href("experiments", { plan: e.id })}>{e.id}</Link> },
            { key: "role", label: "Role", render: (e) => <span className={`wt-badge ${e.role === "primary" ? "primary" : e.role === "excluded" ? "excluded" : ""}`}>{e.role}</span> },
            { key: "n", label: "Trials", numeric: true, render: (e) => `${e.completed}/${e.planned}` },
            { key: "s", label: "State", render: (e) => <Status tone={stateTone(e.state)}>{e.state}</Status> },
            { key: "note", label: "Note", render: (e) => e.role_note },
          ]}
        />
      )}
      {aux.data && (
        <ul className="lib-aux">
          {aux.data.studies.map((s) => (
            <li key={s.id}>
              <strong>{s.id}</strong> · {s.role} · {s.available ? `${s.succeeded}/${s.runs} runs succeeded` : "not found"} — {s.note}
            </li>
          ))}
        </ul>
      )}
    </Panel>
  );
}

function Published() {
  const pub = useLoad("publication", (s) => api.publication(PRIMARY_PLAN, s));
  if (pub.error) return <ErrorMessage error={pub.error} retry={pub.reload} />;
  if (!pub.data) return <Loading />;
  if (!pub.data.available) return <Notice tone="warn">{pub.data.reason}</Notice>;
  const p = pub.data;
  return (
    <div className="wt-grid-2">
      <Panel title={`${p.figures.length} figures`} eyebrow={`Sealed ${fmt.date(p.created_at)}`}>
        <DataTable
          rows={p.figures}
          rowKey={(f) => f.name}
          maxHeight={520}
          columns={[
            { key: "n", label: "Figure", render: (f) => <a className="wt-link" href={figureUrl(f.name)} target="_blank" rel="noreferrer">{f.name}</a> },
            { key: "c", label: "Category", render: (f) => f.category },
            { key: "h", label: "sha256", render: (f) => <span className="wt-mono">{fmt.short(f.sha256)}</span> },
          ]}
        />
      </Panel>
      <Panel title={`${p.tables.length} tables`} eyebrow={`Analysis ${fmt.short(p.analysis_sha256)}`}>
        <DataTable
          rows={p.tables}
          rowKey={(t) => t.name}
          maxHeight={520}
          columns={[
            { key: "n", label: "Table", render: (t) => <Link href={href("results", { view: "artifacts" })}>{t.name}</Link> },
            { key: "t", label: "Title", render: (t) => t.title },
            { key: "h", label: "sha256", render: (t) => <span className="wt-mono">{fmt.short(t.sha256)}</span> },
          ]}
        />
      </Panel>
    </div>
  );
}

function Benchmarks() {
  const kernels = useLoad("kernels", api.kernels);
  const library = useLoad("benchmarks", (s) => researchRequest("/gpu/benchmarks", undefined, s) as Promise<{ reports: { id: string; kind: string; source: string; points: unknown[] }[] }>);
  return (
    <Panel>
      {(kernels.error || library.error) && <ErrorMessage error={kernels.error ?? library.error ?? ""} />}
      <DataTable
        rows={[
          ...(kernels.data?.available ? [{ id: "phase9-kernels-a002", kind: "Phase 9 kernel microbenchmark", source: kernels.data.source, n: kernels.data.rows.length }] : []),
          ...(library.data?.reports.map((r) => ({ id: r.id, kind: r.kind, source: r.source, n: r.points.length })) ?? []),
        ]}
        rowKey={(r) => r.id}
        empty={kernels.loading || library.loading ? "Loading…" : "No benchmark reports recorded."}
        columns={[
          { key: "id", label: "Report", render: (r) => <Link href={href("gpu")}>{r.id}</Link> },
          { key: "k", label: "Kind", render: (r) => r.kind },
          { key: "n", label: "Rows", numeric: true, render: (r) => r.n },
          { key: "s", label: "Source", render: (r) => r.source },
        ]}
      />
      <p className="wt-muted">Operation-level benchmarks; not frame or application speedups.</p>
    </Panel>
  );
}

export default function Library() {
  const initial = TABS.some(([t]) => t === param("tab")) ? (param("tab") as Tab) : "research";
  const [tab, setTabState] = useState<Tab>(initial);
  useBreadcrumb(TABS.find(([t]) => t === tab)?.[1]);
  const setTab = (t: Tab) => {
    setTabState(t);
    setParams({ tab: t, q: null });
  };
  return (
    <div className="wt-page">
      <header className="wt-page-head">
        <div>
          <p className="wt-eyebrow">Local evidence</p>
          <h1>Project Library</h1>
          <p>Every stored scene, recording, map, experiment and published artifact, read in bounded pages. Opening an item never starts a computation.</p>
        </div>
      </header>
      <Tabs<Tab> label="Library sections" value={tab} onChange={setTab} options={TABS} />
      <div className="lib-body">
        {(tab === "research" || tab === "dynamic" || tab === "coverage" || tab === "static") && <Recordings key={tab} kind={tab} />}
        {tab === "scenes" && <Scenes />}
        {tab === "experiments" && <Experiments />}
        {tab === "published" && <Published />}
        {tab === "benchmarks" && <Benchmarks />}
      </div>
    </div>
  );
}
