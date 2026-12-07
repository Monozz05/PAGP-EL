# Phase 10 UI audit (before refinement)

Captured 2026-12-07 12:34 UTC from the real production build (vite preview, 4173) against the GET-only evidence server (8017). Evidence: `docs/phase10/screenshots/before/` (12 screenshots at 1440×900 and 1280×720 plus `audit.json`), and `docs/phase10/performance/before-20261207T124109Z.json`.

Tool: `frontend/tools/phase10-audit.mjs` (without `--shell` it visits the six pre-Phase 10 entry points).

## Findings

| # | Area | Finding | Phase 10 resolution |
|---|---|---|---|
| A1 | Navigation | Six separate entry points (`/`, `?workspace=static/research/coverage/experiments/validation`) with four different header designs. Links between them were partial and inconsistent. | One shell: header, breadcrumb, sidebar with 10 workspaces, sub-tabs for Overview and Simulation Lab. |
| A2 | Navigation | Every tab had the same title, "WAVE TWIN · Foundation". | Per-workspace document titles. |
| A3 | Navigation | No deep links. A selected run, map, trial or reference was lost on reload. | `run`, `reference`, `frame`, `scenario`, `scene`, `camera`, `map`, `plan`, `trial`, `group`, `section`, `figure`, `table`, `view`, `tab`, `q` parameters. Legacy `?workspace=` values remain valid. |
| A4 | Landing | `/` opened the Dynamic workspace directly. No project overview existed. | `/` is the Overview with quick actions. |
| A5 | Read-only server | The Dynamic workspace sent a POST preview on load. The GET-only server answered 405, which surfaced as a raw console error. Compute buttons looked usable. | `/api/app/status` reports the mode. POST features are disabled with explanations. Research paired overlays are skipped in read-only mode. No POST is sent (tested). |
| A6 | Research | Opened on an almost empty free-space grid with no recording and no explanation. | "No recording loaded" overlay explaining how to open or compute one. Deep links to exact recordings. |
| A7 | Research | No label distinguished FULL-fallback frames from reused paths. | "FULL fallback frame — paths freshly recomputed by Sionna, not reused" badge. |
| A8 | Experiments | Plain list with excluded v1 shown alongside v2. Client-side filter worked only on the visible page of 50 trials. | Evidence roles (primary, excluded, pilot, auxiliary HOLD-4 and coverage). Server-side facet filters applied before pagination. Reproducible CSV export of every matching trial with the plan hash. |
| A9 | GPU profiler | Reachable only as a dialog from research or coverage. A chart was titled "CPU / CUDA crossover", which conflicts with the Phase 9 finding that no validated crossover rule exists. | GPU Profiler workspace. Live device-wide data is separated from historical benchmarks. Chart renamed to "CPU and CUDA operation time" with an explicit no-crossover note. |
| A10 | Validation page | Stale Phase 0 text ("Bengaluru geometry will be imported in the next milestone", "0 urban scenes", milestone scope list). | Renamed Compatibility checks. Text now states its fixture-only purpose and links to Scene Studio. |
| A11 | Coverage | Polled `/api/coverage` every 1.2 s even when idle. | Adaptive polling: 1.2 s while a job is active, 15 s idle, 5 s after an error. |
| A12 | 3D | The shadow camera covered ±235 m, so B2 (1279 m) was mostly unshadowed. | The shadow frustum scales with scene size. A user pixel-ratio cap was added. |
| A13 | Results | The 32 figures and 20 tables were reachable only inside Experiments, with no link to claims. | Results workspace: findings sections tie verbatim claims to their figures and tables, plus the claims register and limitations. |
| A14 | Preferences | No persistent preferences; quality, shadows and camera reset on every load. | Settings with seven preferences, each wired to a real effect (localStorage, under 1 KB). |
| A15 | Evidence safety | Browser specs wrote screenshots and JSON into `docs/phase9` and older phase folders. That risked overwriting sealed evidence. | All spec outputs redirected to `docs/phase10/browser/`. |
| A16 | Layout | No horizontal overflow at 1440×900 or 1280×720, but 1366×768 and 1920×1080 were untested. | Responsive spec covers 1280×720, 1366×768, 1440×900 and 1920×1080 for all ten workspaces. |

## Defects found and fixed during Phase 10 verification

- Dynamic workspace: after the shell removed the per-workspace header row, the footer auto-placed into the zero-height grid row and overlapped the top edge. It is now pinned to its own row.
- Dynamic workspace: the default view opened a cancelled partial recording. The newest completed recording is now preferred; partial recordings remain openable.
- Experiments: re-selecting the already open plan cleared its detail without reloading, which left a permanent "Reading frozen plan" state. Found by the browser suite.
- Router: hash-only navigation (the skip link) would have remounted the workspace.
- Coverage statistics displayed integer cell counts as `988.00`. Display only; values unchanged.
- Disabled job buttons in legacy workspaces looked enabled.
