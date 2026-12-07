# WAVE TWIN application guide (Phase 10)

WAVE TWIN runs entirely on this computer: a Python API plus a browser interface. No accounts, cloud services or tokens are used.

## Starting

Run from the project folder in Windows PowerShell. The launcher never changes the execution policy and never stops programs it did not start.

| Command | Result |
|---|---|
| `.\scripts\launch.ps1` | **Evidence mode**: GET-only server on 8017 and the production UI on <http://127.0.0.1:4173/>. Builds the UI if `frontend/dist` is missing (`-Build` forces a rebuild). |
| `.\scripts\launch.ps1 -Mode Simulation` | **Simulation mode**: normal API on 8010, where jobs run in leased GPU worker processes, and the dev UI on <http://127.0.0.1:5174/>. |
| `.\scripts\launch.ps1 -Status` | Shows who listens on 8017/4173/8010/5174 and what the launcher started. |
| `.\scripts\launch.ps1 -Stop` | Stops only the processes recorded in `.wave-twin/launch.json`, after verifying each PID's command line. |
| `-Open` | Also opens the browser. |

If script execution is blocked by policy, you can run `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\launch.ps1`, which applies only to that one process. The launcher never makes this change itself.

### Launcher safeguards

- A port held by a non-WAVE TWIN program is reported, and the launch stops.
- A matching WAVE TWIN server already on the port is reused rather than duplicated.
- Simulation mode refuses to start in two cases. First, any Python process looks like a CLI supervisor or another normal API (`wave_twin …` or `scripts/phaseN_…`). Second, `scripts/phase10_preflight.py` finds a nonterminal run or experiment, because startup recovery would rewrite it. This preserves the single-owner rule for recording roots and the GPU lease.
- Logs go to `.wave-twin/logs/`.

### Manual equivalents

- Evidence API: `.venv\Scripts\python.exe scripts\phase8_readonly_server.py`
- Normal API: `.venv\Scripts\python.exe -m wave_twin serve --port 8010`
- UI: from `frontend`, run `npm run dev` (5174, proxies to 8010), or `npm run preview -- --port 4173` with `WAVE_TWIN_API=http://127.0.0.1:8017`.

## Modes

The header badge shows the mode reported by `/api/app/status`.
- **Read-only evidence**: everything recorded can be inspected. These actions are disabled, with explanations: static solves, dynamic/research computation, coverage generation, scenario saving and the per-frame paired overlay (computed by POST).
- **Simulation API**: all actions are available. Scientific jobs run in separate leased worker processes; the API process never initializes CUDA.
- **API offline**: a banner explains the problem and offers Retry. No placeholder data is shown.

## Workspaces

| Workspace | URL | Purpose |
|---|---|---|
| Overview | `/` | Scenes, evaluation evidence (verbatim claims C7, C9–C12), recent recordings, hardware sample, environment and quick actions. The Demonstrations sub-tab holds 11 guided examples. |
| Scene Studio | `?workspace=scene&scene=…&camera=top\|street&run=…` | B1/B2 city, object inspector, provenance, static full-recomputation solves and paths. |
| Simulation Lab | `?workspace=dynamic&run=…` and `?workspace=research&run=…&reference=…&frame=…` | Dynamic scenarios (FULL at every timestamp) and incremental methods (REFIT, DISCOVER, ADAPT, ROUND_ROBIN). Computation and playback are separate: playback never recomputes. |
| Coverage Analysis | `?workspace=coverage&map=…` | Native Sionna RadioMapSolver maps: noncoherent cell averages, not incremental. |
| Method Comparison | `?workspace=comparison&group=…&run=…&reference=…` | Recordings grouped by identical scenario hash. Pairs follow strict FULL pairing; labelled differences are allowed only where the research rules allow them. |
| Experiments | `?workspace=experiments&plan=…&trial=…` | Frozen Phase 9 plans with roles, server-side facet filters, trial inspector and reproducible CSV export. Read-only: no rerun or delete. |
| Results & Analytics | `?workspace=results&view=findings\|claims\|artifacts\|limitations&section=…` | Findings linked to verbatim claims, the 32 sealed figures and the 20 tables. |
| GPU Profiler | `?workspace=gpu` | Live device-wide sensors (5 s, only while open), the Phase 9 kernel microbenchmark, historical Phase 6/8 reports and a schematic. No crossover threshold; AUTO is unavailable. |
| Project Library | `?workspace=library&tab=…&q=…` | Bounded pages (25) of all recordings, scenes, experiments, published artifacts and benchmarks. Search and state filter; open and export links. |
| Settings | `?workspace=settings` | Rendering and interface preferences, connection, limits, environment and launch commands. |
| Compatibility checks | `?workspace=validation` | Phase 0 CUDA/NumPy and Sionna free-space fixtures (test fixtures only). |

Legacy URLs still work: `?workspace=static`, `?workspace=studio` and `?workspace=simulation`. Unknown values open the Overview.

## Preferences

Stored in this browser only (`localStorage` key `wave-twin.preferences.v1`, under 1 KB).

| Preference | Effect |
|---|---|
| Default rendering quality | Initial preset in Scene Studio and Simulation Lab |
| Shadows | Initial shadow state in Scene Studio and Dynamic |
| Pixel-ratio cap | Applies immediately to every 3D city view |
| Default camera | Initial camera unless a link specifies one |
| Default playback speed | Initial replay speed |
| Entity labels | Radio entity labels in Simulation Lab views |
| Navigation sidebar | Collapsed or expanded |

None of them alters solver settings, RF geometry or results. Reset to defaults is in Settings.

## Application API (read-only, `/api/app`)

| Endpoint | Content |
|---|---|
| `/status` | Mode, active runs, limits, `gpu_initialized_in_api: false` |
| `/overview` | Counts, publication manifest summary, environment |
| `/claims` | Parsed claims register with its sha256 |
| `/kernels` | Phase 9 microbenchmark medians. Zero-work rows have no ratio. |
| `/auxiliary` | HOLD-4 and coverage studies, kernel attempts |
| `/library` | `kind`, `offset`, `limit ≤ 50`, `q`, `state`. Summaries are cached by mtime. |
| `/comparison-groups` | Research recordings grouped by scenario hash, `limit ≤ 20` by default, max 50 |

Experiment detail (`/api/experiments/{id}`) accepts the following filters, applied before pagination: `variant`, `backend`, `scene`, `group`, `split`, `receivers`, `repeat`, `q`. The response includes `filtered_total`, `facets` and `role`.

## Limits

Shown in Settings and served by `/api/app/status`:

- 64 receivers and 16 vehicles per point link. This is an application contract cap, not a measured GPU limit.
- Coverage: 2,000,000 transmitter-cells and 4,000,000 total samples.
- Grazing guard: cos(incidence) ≥ 0.2.
- Path-matching gate: 1 mm.
- AUTO backend: unavailable.
