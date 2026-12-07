import { useEffect, useState } from "react";

type FigureEntry = { name: string; title: string; category: string; sha256: string };
type TableEntry = { name: string; title: string; note: string; sha256: string };
type Publication = { available: boolean; reason?: string; status?: string; analysis_sha256?: string; created_at?: string; note?: string; figures?: FigureEntry[]; tables?: TableEntry[] };
type Table = { name: string; title: string; note: string; header: string[]; rows: string[][]; sha256: string };

/** Final figures and tables, served only when bound to the published analysis checksum. */
export default function ExperimentPublication({ identity }: { identity: string }) {
  const [publication, setPublication] = useState<Publication | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [figure, setFigure] = useState("");
  const [tableName, setTableName] = useState("");
  const [table, setTable] = useState<Table | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    fetch(`/api/experiments/${identity}/publication`, { signal: controller.signal })
      .then(async response => {
        if (!response.ok) throw new Error(`Publication API returned HTTP ${response.status}`);
        const result = await response.json() as Publication;
        if (typeof result.available !== "boolean" || (result.available && (!Array.isArray(result.figures) || !Array.isArray(result.tables)))) throw new Error("Invalid publication manifest");
        setPublication(result);
        if (result.available) { setFigure(result.figures?.[0]?.name ?? ""); setTableName(result.tables?.[0]?.name ?? ""); }
      })
      .catch((e: unknown) => { if (!controller.signal.aborted) setError(e instanceof Error ? e.message : String(e)); });
    return () => controller.abort();
  }, [identity]);
  useEffect(() => {
    if (!tableName) return;
    const controller = new AbortController();
    fetch(`/api/experiments/${identity}/publication/tables/${tableName}`, { signal: controller.signal })
      .then(async response => {
        if (!response.ok) throw new Error(`Table API returned HTTP ${response.status}`);
        const result = await response.json() as Table;
        if (!Array.isArray(result.header) || !Array.isArray(result.rows)) throw new Error("Invalid published table");
        setTable(result);
      })
      .catch((e: unknown) => { if (!controller.signal.aborted) setError(e instanceof Error ? e.message : String(e)); });
    return () => controller.abort();
  }, [identity, tableName]);
  if (error) return <section className="experiment-publication"><p role="alert">{error}</p></section>;
  if (!publication) return <section className="experiment-publication"><p>Reading final publication…</p></section>;
  if (!publication.available) return <section className="experiment-publication"><p className="experiment-note">{publication.reason}</p></section>;
  const selected = publication.figures?.find(f => f.name === figure);
  return <section className="experiment-publication" aria-label="Final figures and tables">
    <p className="experiment-eyebrow">PUBLISHED FIGURES AND TABLES · {publication.status}</p>
    <p className="experiment-note">{publication.note} Bound to analysis {publication.analysis_sha256?.slice(0, 16)}…; every file is checksum-verified when served.</p>
    <div className="experiment-title">
      <label className="experiment-filter">Figure<select aria-label="Published figure" value={figure} onChange={e => setFigure(e.target.value)}>{publication.figures?.map(f => <option key={f.name} value={f.name}>{f.category} · {f.title}</option>)}</select></label>
      <label className="experiment-filter">Table<select aria-label="Published table" value={tableName} onChange={e => setTableName(e.target.value)}>{publication.tables?.map(t => <option key={t.name} value={t.name}>{t.title}</option>)}</select></label>
    </div>
    {selected && <figure className="experiment-figure"><img src={`/api/experiments/${identity}/publication/figures/${selected.name}`} alt={selected.title} /><figcaption>{selected.title} · SHA-256 {selected.sha256.slice(0, 16)}…</figcaption></figure>}
    {table && table.name === tableName ? <><p className="experiment-note">{table.note}</p><div className="experiment-table experiment-publication-table"><table aria-label={table.title}><thead><tr>{table.header.map(h => <th key={h}>{h}</th>)}</tr></thead><tbody>{table.rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j}>{c}</td>)}</tr>)}</tbody></table></div></> : tableName && <p>Loading table…</p>}
  </section>;
}
