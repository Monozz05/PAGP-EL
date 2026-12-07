import { lazy, Suspense, useEffect, useState } from 'react';
import { loadWorkspace } from './api';
import type { CameraMode, GraphicsInfo, Preset } from './Viewport';
import { ShellToolbar } from './shell/context';
import { href, linkClick } from './shell/router';

const Viewport = lazy(() => import('./Viewport'));

type Workspace = Awaited<ReturnType<typeof loadWorkspace>>;

export default function ValidationWorkspace() {
  const [workspace, setWorkspace] = useState<Workspace | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [revision, setRevision] = useState(0);
  const [leftOpen, setLeftOpen] = useState(true);
  const [rightOpen, setRightOpen] = useState(true);
  const [mode, setMode] = useState<CameraMode>('Perspective');
  const [reset, setReset] = useState(0);
  const [preset, setPreset] = useState<Preset>('Balanced');
  const [showFixture, setShowFixture] = useState(false);
  const [selected, setSelected] = useState<string | null>(null);
  const [graphics, setGraphics] = useState<GraphicsInfo | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    loadWorkspace(controller.signal).then(result => {
      setWorkspace(result); setError(null);
    }).catch((reason: unknown) => {
      if (!controller.signal.aborted) {
        setWorkspace(null);
        setError(reason instanceof Error ? reason.message : 'Local backend unavailable');
      }
    });
    return () => controller.abort();
  }, [revision]);

  const report = workspace?.compatibility.report ?? null;
  const frame = showFixture ? report?.frame ?? null : null;
  const entity = frame?.entities.find(item => item.id === selected);
  const path = frame?.paths.find(item => item.id === selected);

  return <div className="app">
    <ShellToolbar>
      <span className="wt-badge" title="Phase 0 compatibility fixtures, not urban research results">Test fixtures only</span>
      <span className="connection" role="status">{error ? 'API unavailable' : workspace ? 'Local API connected' : 'Connecting to local API'}</span>
    </ShellToolbar>

    <div className="workspace-toolbar">
      <div><h1>Compatibility checks</h1><span className="subtle">Recorded CUDA/NumPy and Sionna free-space fixtures from the foundation milestone.</span></div>
      <div className="toolbar-actions">
        <button aria-expanded={leftOpen} onClick={() => setLeftOpen(!leftOpen)}>Scene panel</button>
        <button aria-expanded={rightOpen} onClick={() => setRightOpen(!rightOpen)}>Inspector</button>
        <button onClick={() => setRevision(revision + 1)}>Refresh evidence</button>
      </div>
    </div>

    <main className={'workbench ' + (!leftOpen ? 'hide-left ' : '') + (!rightOpen ? 'hide-right' : '')}>
      {leftOpen && <aside className="scene-panel">
        <div className="panel-heading"><h2>Project</h2><span className="micro">LOCAL</span></div>
        <div className="project-card"><span className="project-symbol" aria-hidden="true">◈</span>
          <div><strong>WAVE TWIN V2</strong><p>Independent research platform</p></div>
        </div>
        <section className="panel-section">
          <h3>Urban scenes</h3>
          <p className="muted">This page shows only the free-space compatibility fixture. The B1 and B2 Bengaluru scenes, with source, license and height provenance, are in <a href={href('scene')} onClick={linkClick}>Scene Studio</a>.</p>
        </section>
        <section className="panel-section">
          <h3>Compatibility evidence</h3>
          {error && <div role="alert" className="notice error"><strong>Backend unavailable</strong><p>{error}</p>
            <p>Start the local API, then refresh.</p></div>}
          {!error && !workspace && <p className="muted">Reading local evidence…</p>}
          {workspace && !report && <div className="notice"><strong>No recorded checks</strong><p>{workspace.compatibility.unavailable_reason}</p></div>}
          {report?.checks.map(check => <div className="check" key={check.name}>
            <span className={'check-symbol ' + check.status} aria-hidden="true">{check.status === 'passed' ? '✓' : '!'}</span>
            <div><strong>{check.name === 'sionna_free_space' ? 'Sionna free-space link' : check.name === 'cuda_numpy_agreement' ? 'CUDA / NumPy agreement' : check.name}</strong>
              <span className={check.status}>{check.status}</span></div>
          </div>)}
          {report?.frame && <button className="primary full-width" onClick={() => {
            setShowFixture(!showFixture); setSelected(null);
          }}>{showFixture ? 'Close validation fixture' : 'Open validation fixture'}</button>}
          <p className="fine">Compatibility checks use explicit test fixtures. They are not urban research results.</p>
        </section>
        {frame && <section className="panel-section"><h3>Frame entities</h3>
          {frame.entities.map(item => <button key={item.id} className={'entity-row ' + (selected === item.id ? 'selected' : '')}
            onClick={() => setSelected(item.id)}><span>{item.kind === 'transmitter' ? 'TX' : 'RX'}</span>{item.id}</button>)}
          {frame.paths.map(item => <button key={item.id} className={'entity-row ' + (selected === item.id ? 'selected' : '')}
            onClick={() => setSelected(item.id)}><span>PATH</span>Computed LOS</button>)}
        </section>}
      </aside>}

      <section className="viewport-panel" aria-label="3D scene viewport">
        <div className="viewport-toolbar">
          <div className="segmented" aria-label="Camera view">
            {(['Perspective', 'Top'] as const).map(value => <button key={value}
              aria-pressed={mode === value} onClick={() => setMode(value)}>{value}</button>)}
          </div>
          <button onClick={() => setReset(reset + 1)}>Reset view</button>
          <label className="quality">Quality<select value={preset} onChange={event => setPreset(event.target.value as Preset)}>
            <option>Performance</option><option>Balanced</option><option>Ultra</option>
          </select></label>
        </div>
        <div className="canvas-wrap" data-testid="viewport" data-ready={Boolean(graphics)}>
          <Suspense fallback={<div className="graphics-failure">Loading local 3D renderer…</div>}>
            <Viewport frame={frame} mode={mode} reset={reset} preset={preset} selected={selected}
              onSelect={setSelected} onReady={setGraphics} />
          </Suspense>
          <div className="scene-badge">{frame ? 'VALIDATION FIXTURE · FREE SPACE' : 'LOCAL COORDINATE WORKSPACE'}</div>
          {!frame && <div className="empty-scene">
            <span className="empty-icon" aria-hidden="true">⌑</span>
            <h2>Compatibility coordinate workspace</h2>
            <p>This compatibility page loads no urban geometry.<br />The grid is a visual coordinate guide.</p>
            {report?.frame && <button className="primary" onClick={() => setShowFixture(true)}>Inspect computed test link</button>}
          </div>}
          <div className="navigation-hint">Drag to orbit <span>·</span> Right-drag to pan <span>·</span> Scroll to zoom</div>
        </div>
        <div className="viewport-footer">
          <span><i className="axis east" /> East <i className="axis north" /> North <i className="axis up" /> Up</span>
          <span>Meters · ENU</span><span>{graphics ? 'Renderer ready' : 'Initializing renderer'}</span>
        </div>
      </section>

      {rightOpen && <aside className="inspector-panel">
        <div className="panel-heading"><h2>Inspector</h2><span className="micro">{selected ? 'SELECTION' : 'WORKSPACE'}</span></div>
        {entity ? <section className="panel-section"><h3>{entity.kind} / {entity.id}</h3>
          <dl>{['East', 'North', 'Up'].map((axis, i) => <div key={axis}><dt>{axis}</dt><dd>{entity.position_m[i].toFixed(3)} m</dd></div>)}</dl>
          <p className="fine">Position read from the selected solver frame.</p></section>
          : path ? <section className="panel-section"><h3>Computed propagation path</h3>
            <dl><div><dt>Type</dt><dd>{path.kind.toUpperCase()}</dd></div>
              <div><dt>Delay</dt><dd>{(path.delay_s * 1e9).toFixed(4)} ns</dd></div>
              <div><dt>Path gain</dt><dd>{(20 * Math.log10(Math.hypot(path.coefficient_real, path.coefficient_imag))).toFixed(3)} dB</dd></div>
              <div><dt>Source</dt><dd>Sionna RT</dd></div></dl>
            <p className="fine">Single-path coefficient gain. This is not a city coverage result.</p></section>
          : <section className="panel-section"><h3>{frame ? 'Free-space validation' : 'Scene information'}</h3>
            <p className="muted">{frame ? 'Select a transmitter, receiver or computed path to inspect the authoritative frame.' : 'Load a scene to inspect geometry, materials and simulation entities.'}</p></section>}
        <section className="panel-section"><h3>Purpose</h3>
          <p className="muted">Confirms the local environment still reproduces the recorded foundation checks. It is retained for compatibility; research results are under Experiments and Results.</p>
        </section>
        <section className="panel-section"><h3>Scientific integrity</h3><p className="muted">No inferred results. Missing data stays unavailable. Rendering settings never change the physics.</p></section>
      </aside>}
    </main>
    <footer className="statusbar"><span>Compatibility fixture <span className="subtle">/</span> not an urban result</span>
      <span>{frame ? 'Frame 0 · Sionna RT · Test fixture' : 'No simulation running'}</span></footer>
  </div>;
}

