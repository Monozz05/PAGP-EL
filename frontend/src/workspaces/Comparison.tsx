import { useState } from "react";
import { api, type LibraryItem } from "../shell/app-api";
import { pairing } from "../shell/evidence";
import { ShellToolbar, useBreadcrumb, useShell } from "../shell/context";
import { href, param, setParams } from "../shell/router";
import { DataTable, Empty, ErrorMessage, Link, Loading, Notice, Pager, Panel, Status } from "../shell/ui";
import { fmt, stateTone } from "../shell/format";
import { useLoad } from "../shell/useLoad";

export default function Comparison() {
  const { readOnly } = useShell();
  const [offset, setOffset] = useState(0);
  const [q, setQ] = useState("");
  const [group, setGroup] = useState(() => param("group") ?? "");
  const [methodId, setMethodId] = useState(() => param("run") ?? "");
  const [referenceId, setReferenceId] = useState(() => param("reference") ?? "");
  const groups = useLoad(`groups:${offset}:${q}`, (s) => api.groups(offset, q, s));
  // A deep-linked group may be on another page: resolve it by its hash.
  const linked = useLoad(group ? `group:${group}` : null, (s) => api.groups(0, group, s));
  const current = groups.data?.groups.find((g) => g.scenario_sha256 === group) ?? linked.data?.groups.find((g) => g.scenario_sha256 === group);
  useBreadcrumb(current ? `${current.scene_label ?? "Controlled"} · ${current.scenario_id ?? current.name}` : null);
  const method = current?.runs.find((r) => r.id === methodId);
  const reference = current?.runs.find((r) => r.id === referenceId);
  const pair = pairing(method, reference);
  const choose = (hash: string) => {
    setGroup(hash);
    setMethodId("");
    setReferenceId("");
    setParams({ group: hash, run: null, reference: null });
  };
  const pick = (role: "run" | "reference", id: string) => {
    if (role === "run") setMethodId(id);
    else setReferenceId(id);
    setParams({ [role]: id });
  };
  return (
    <div className="wt-page cmp">
      <ShellToolbar>
        <span className="wt-badge">Recorded evidence · no new computation</span>
      </ShellToolbar>
      <header className="wt-page-head">
        <div>
          <p className="wt-eyebrow">Paired evaluation</p>
          <h1>Method Comparison</h1>
          <p>
            Recordings are grouped by identical scenario hash (same geometry, motion, clock and seed). Choose a method recording and a compatible reference; strict
            FULL pairing is the default. Statistical paired results are in <Link href={href("results", { section: "accuracy" })}>Results</Link>.
          </p>
        </div>
      </header>
      <div className="cmp-layout">
        <Panel title="Scenario groups" eyebrow={groups.data ? `${groups.data.total} with ≥ 2 recordings` : "Research recordings"}>
          <label className="wt-field">
            Search scenario, method or recording
            <input
              aria-label="Search scenario groups"
              value={q}
              placeholder="e.g. urban, ADAPT, B2"
              onChange={(e) => {
                setQ(e.target.value);
                setOffset(0);
              }}
            />
          </label>
          {groups.error && <ErrorMessage error={groups.error} retry={groups.reload} />}
          {groups.loading && !groups.data && <Loading>Grouping recordings…</Loading>}
          <ul className="cmp-groups">
            {groups.data?.groups.map((g) => (
              <li key={g.scenario_sha256}>
                <button className={g.scenario_sha256 === group ? "active" : ""} aria-pressed={g.scenario_sha256 === group} onClick={() => choose(g.scenario_sha256)}>
                  <strong>{g.name ?? g.scenario_id}</strong>
                  <span>
                    {g.scene_label ?? "Controlled"} · {g.runs.length} recordings · {g.methods.join(", ")}
                  </span>
                  {!g.has_full && <em>No completed FULL reference</em>}
                </button>
              </li>
            ))}
          </ul>
          {groups.data && <Pager offset={offset} limit={20} total={groups.data.total} onChange={setOffset} label="groups" />}
          {groups.data && <p className="wt-muted">{groups.data.singletons} scenario hashes have a single recording and cannot be paired.</p>}
        </Panel>
        <div className="cmp-detail">
          {!current ? (
            linked.loading ? (
              <Loading />
            ) : (
              <Empty title="Select a scenario group">Only recordings of the identical scenario can be paired.</Empty>
            )
          ) : (
            <>
              <Panel title={current.name ?? current.scenario_id ?? "Scenario"} eyebrow={`${current.scene_label ?? "Controlled scene"} · scenario ${fmt.short(current.scenario_sha256)}`}>
                <DataTable
                  rows={current.runs}
                  rowKey={(r) => r.id}
                  maxHeight={360}
                  columns={[
                    {
                      key: "m",
                      label: "Method",
                      render: (r) => (
                        <label className="cmp-pick">
                          <input type="radio" name="method" aria-label={`Method recording ${r.id}`} checked={methodId === r.id} onChange={() => pick("run", r.id)} />
                          Method
                        </label>
                      ),
                    },
                    {
                      key: "r",
                      label: "Reference",
                      render: (r) => (
                        <label className="cmp-pick">
                          <input type="radio" name="reference" aria-label={`Reference recording ${r.id}`} checked={referenceId === r.id} onChange={() => pick("reference", r.id)} />
                          Reference
                        </label>
                      ),
                    },
                    { key: "id", label: "Recording", render: (r) => <span className="wt-mono">{r.id}</span> },
                    { key: "method", label: "Method / backend", render: (r) => `${r.method ?? "—"} · ${r.backend ?? "pre-Phase 6 (CPU)"}` },
                    { key: "rx", label: "Receivers", numeric: true, render: (r) => r.receivers ?? "—" },
                    { key: "f", label: "Frames", numeric: true, render: (r) => `${r.frames ?? "—"}/${r.expected_frames ?? "—"}` },
                    { key: "s", label: "State", render: (r) => <Status tone={stateTone(r.state)}>{r.state ?? "unknown"}</Status> },
                  ]}
                />
              </Panel>
              <Panel title="Selected pair">
                {pair.ok ? (
                  <Status tone={pair.kind.startsWith("Strict") ? "ok" : "warn"}>{pair.kind}</Status>
                ) : (
                  <Status tone={method && reference ? "bad" : "neutral"}>{pair.kind || (method && reference ? "Not comparable" : "Incomplete selection")}</Status>
                )}
                <p>{pair.reason}</p>
                {method && reference && (
                  <table className="cmp-side">
                    <thead>
                      <tr>
                        <th />
                        <th>Method recording</th>
                        <th>Reference recording</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(
                        [
                          ["Recording", (r: LibraryItem) => r.id],
                          ["Method", (r: LibraryItem) => r.method ?? "—"],
                          ["Method configuration", (r: LibraryItem) => fmt.short(r.method_sha256)],
                          ["Backend", (r: LibraryItem) => r.backend ?? "pre-Phase 6 (CPU)"],
                          ["Frames", (r: LibraryItem) => `${r.frames ?? "—"}/${r.expected_frames ?? "—"}`],
                          ["Worker wall total", (r: LibraryItem) => (r.worker_wall_s == null ? "Not recorded" : `${r.worker_wall_s.toFixed(2)} s`)],
                          ["Created", (r: LibraryItem) => fmt.date(r.created_at)],
                        ] as const
                      ).map(([label, f]) => (
                        <tr key={label}>
                          <th scope="row">{label}</th>
                          <td>{f(method)}</td>
                          <td>{f(reference)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
                <p className="wt-muted">
                  Worker wall totals are single recordings on a non-isolated workstation, including GPU imports and initialization. No ratio is shown: paired statistics
                  across repeats are in Results (tables T10 and T11).
                </p>
                {pair.ok && (
                  <div className="wt-row">
                    <Link href={href("research", { run: method!.id, reference: readOnly ? null : reference!.id, frame: 0 })} className="wt-btn wt-btn-primary">
                      {readOnly ? "Open method recording" : "Open per-frame overlay"}
                    </Link>
                    {readOnly && <span className="wt-muted">The per-frame overlay is computed by a POST request and needs the normal API.</span>}
                  </div>
                )}
              </Panel>
            </>
          )}
          <Notice title="Where the final answers are">
            Accuracy against FULL: <Link href={href("results", { section: "accuracy" })}>T05/T06</Link>. ADAPT against ROUND_ROBIN:{" "}
            <Link href={href("results", { section: "scheduling" })}>T07/T08</Link>. CPU against CUDA: <Link href={href("results", { section: "backend" })}>T10/T12</Link>.
            Speed against FULL: <Link href={href("results", { section: "cost" })}>T11</Link>.
          </Notice>
        </div>
      </div>
    </div>
  );
}
