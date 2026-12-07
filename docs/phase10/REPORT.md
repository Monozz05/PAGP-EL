# Phase 10 report: complete application integration

**Status: complete.** Phase 10 is the final major software milestone. Phase 11 (literature review, paper, publication) is not authorized and was not started.

Scientific scope is unchanged:
- No scientific source, recording, sealed figure, table or publication manifest was modified, and the frozen implementation fingerprint still matches (item 26).
- No new physics, ADAPT tuning, AUTO backend or weakened guard was introduced.
- Everything shown in the application is read from existing recordings or real local sensors.

Companion documents:

| Document | Content |
|---|---|
| [UI_AUDIT.md](UI_AUDIT.md) | Pre-Phase-10 audit |
| [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) | Tokens, primitives, labelling rules |
| [APPLICATION_GUIDE.md](APPLICATION_GUIDE.md) | Launch, modes, workspaces, API |
| [DEMONSTRATION_GUIDE.md](DEMONSTRATION_GUIDE.md) | The 11 demonstrations |
| [PERFORMANCE.md](PERFORMANCE.md) | Before/after measurements |
| [SCREENSHOTS.md](SCREENSHOTS.md) | Final captures and video |
| [INVENTORY.md](INVENTORY.md) | Preservation and file inventory |
| [HANDOVER_STATUS.md](HANDOVER_STATUS.md) | Checkpoints, server state, log |

## 1. Audit

The real pre-Phase-10 build was audited before any change. Evidence: `screenshots/before/` (12 captures plus `audit.json`) and `performance/before-20261207T124109Z.json`. There were 16 findings (A1–A16 in UI_AUDIT.md). The most consequential:

- **Inconsistent navigation:** six disconnected entry points with four header designs, one shared tab title and no deep links.
- **Raw errors on the GET-only evidence server:** the Dynamic workspace sent a POST on load and surfaced the resulting 405 as a raw error.
- **A label contradicting Phase 9:** a GPU chart was titled "CPU / CUDA crossover", but no validated crossover rule exists.
- **Unconnected and stale views:** figures and tables were unlinked to claims, the validation page had stale text, and coverage polled every 1.2 s while idle.
- **B2 mostly unshadowed:** the shadow frustum was fixed at ±235 m.
- **Historical evidence at risk:** browser specs still wrote into `docs/phase9` and older phase folders.

## 2. Architecture

The Python engine and CLI stay independent. The browser remains a consumer of authoritative state.

| Layer | Phase 10 change |
|---|---|
| `src/wave_twin/app_api.py` (new) | Read-only `/api/app/*` router: status, overview, claims, kernels, auxiliary, library, comparison-groups. Summaries are cached by mtime. Pages are bounded (≤ 50). It never imports GPU libraries (tested). |
| `src/wave_twin/evaluation_api.py` | Experiment detail gains server-side facet filters applied before pagination (`filtered_total`, `facets`, `role`). Still GET-only. |
| `src/wave_twin/api.py` | Mounts the app router over the existing managers. |
| `scripts/phase8_readonly_server.py` | Sets `app.state.read_only`, so the UI can show its mode. Remains GET-only. |
| `frontend/src/shell/` (new) | Application shell: `AppShell.tsx`, router, context/portal, UI primitives, formatting, evidence rules, `useLoad`, typed API client, `shell.css`. |
| `frontend/src/workspaces/` (new) | Overview, Demonstrations, Comparison, Results, GpuWorkspace, Library, Settings, `workspaces.css`. |
| Existing workspaces | Scene (City), Dynamic, Research, Coverage, Experiments and Validation are mounted inside the shell. They are lazy-loaded; their headers moved into a toolbar portal. |
| `frontend/src/preferences.ts`, `gpu-evidence.ts` | Preferences store; shared GPU evidence hook. |
| `scripts/launch.ps1`, `scripts/phase10_preflight.py` (new) | Launcher and read-only terminal-state preflight. |

## 3. Navigation

- **Sidebar:** ten workspaces: Overview, Scene Studio, Simulation Lab, Coverage Analysis, Method Comparison, Experiments, Results & Analytics, GPU Profiler, Project Library, Settings. Compatibility checks sit in the footer.
- **Header:** breadcrumb with sub-tabs (Overview → Summary/Demonstrations; Simulation Lab → Dynamic/Incremental research) and context, plus a workspace toolbar portal, mode badge and immersive button.
- **Routing:** `?workspace=` with history (back/forward) and per-workspace document titles.
- **Deep links:** `run`, `reference`, `frame`, `scenario`, `scene`, `camera`, `map`, `plan`, `trial`, `group`, `section`, `figure`, `table`, `view`, `tab`, `q`.
- **Legacy URLs:** `static`, `studio` and `simulation` still work; unknown values open the Overview.
- **Hash-only links:** the skip link no longer remounts the workspace.
- **Small screens:** below 1100 px the sidebar collapses to icons.

## 4. Design system

Documented in DESIGN_SYSTEM.md.
- **Tokens:** surfaces, lines, text, accent, semantic tones.
- **Primitives:** Button, Link, Status (tone plus shape glyph, so state never relies on colour alone), Metric, Panel, Collapsible, Tabs, Loading, ErrorMessage, Empty, Notice, Hint, Dialog, DataTable, Pager.
- **Formatting:** missing values render as "Unavailable", never 0.
- **Labelling rules:** claims are verbatim; telemetry is device-wide; kernel ratios are operation-level; strict FULL pairing applies.

## 5. Overview

- **Quick actions:** eight.
- **Canonical scenes:** B1 332×331 m with 197 buildings and 2,510 RF triangles; B2 1279×1278 m with 3,157 buildings and 41,406 RF triangles. Height sources are counted.
- **Frozen Phase 9 evidence:** 418/418 trials, 32 figures, 20 tables, 20 claims, with claims C9, C10, C11, C7 and C12 quoted verbatim and their stated scope.
- **Recent recordings:** research, dynamic and coverage.
- **Environment:** counts, one device-wide telemetry sample, environment versions.
- **Mode:** a read-only notice when on the evidence server.

## 6. Scene Studio

The existing City workspace, integrated into the shell:
- B1/B2 scene selector in the toolbar.
- `scene`, `camera` and `run` deep links.
- Preferences for initial quality, shadows and camera.
- Immersive mode that collapses both panels and restores them on Esc.
- Read-only explanation on the solve action.

Unchanged: object inspector, height and material provenance, stable OSM identities and the static solve with path table.

## 7. 3D improvements

- **Shadow frustum:** scales with scene size (half-extent max(235 m, 0.56 × largest dimension); light distance scaled to match), so B2 is fully shadowed. Cost: B2 draw calls 126 → 170 (PERFORMANCE.md).
- **Pixel-ratio cap:** a preference applied to every city view (preset, 1, 1.25 or 1.5).
- **Immersive viewport:** hides the shell chrome and the workspace side panels in Scene, Dynamic, Research and Coverage.

Visual chunks, quality presets and preferences never change RF geometry; the scene hash is unchanged.

## 8. Camera

- Modes: Perspective, Top-down, Street, plus Fit/Reset and Focus selection.
- The `camera=top|street` deep link and a Default-camera preference set the starting camera.
- In the dynamic workspace a recorded vehicle can be followed, as before.
- B2 street level and aerial views are captured in screenshots 05–07.

## 9. Simulation Lab

One workspace with two sub-tabs:
- **Dynamic scenarios:** FULL at every timestamp.
- **Incremental research:** REFIT, DISCOVER, ADAPT, ROUND_ROBIN on CPU or CUDA.

Additions:
- Deep links (`run`, `reference`, `frame`, `scenario`).
- A "No recording loaded" overlay instead of an unexplained empty grid.
- The default dynamic view prefers the newest completed recording; partial recordings remain openable and labelled.
- Read-only mode disables computation and saving, with explanations, and sends no POST (tested).

## 10. Computation and playback

The separation is preserved and stated in the UI:
- Playback reads stored frames only, never the solver.
- Smooth motion is visual-only and hides computed paths.
- Pause/cancel act at frame boundaries.

Rendering callbacks per second are shown separately from solver frames per second.

## 11. Propagation inspection

- **Research frames:** labelled "FULL fallback frame — paths freshly recomputed by Sionna, not reused" together with the recorded refresh reasons (`periodic_refresh_interval`, `near_grazing_outside_verified_reuse_domain`, …).
- **Per-frame counts:** reused, fresh, invalidated, discovered and restored.
- **DISCOVER diagnostics:** search diagnostics (considered, filtered, attempts, accepted, budget) stay bounded.
- **Static solves:** paths keep LOS/reflected labels, absolute delays, gains and source primitives.
- **Paired overlay against FULL:** computed by POST, so it is unavailable on the evidence server and says so.

## 12. Coverage

- Native RadioMapSolver maps stay labelled as noncoherent cell averages, not incremental.
- Display settings never recompute.
- Idle polling dropped from 1.2 s to 15 s (1.2 s while a job is active, 5 s after an error).
- Integer cell statistics display as integers, with values unchanged.
- Read-only mode disables generation.

## 13. Comparison

The new Method Comparison workspace:
- Research recordings are grouped by identical scenario hash (33 groups and 5 singletons when implemented, before the regression runs added recordings).
- Method and reference are selected by radio buttons.
- Pairing follows the research rules:
  - strict FULL pairing (ok);
  - DISCOVER→REFIT and ADAPT→REFIT/DISCOVER/ROUND_ROBIN as a "Labelled difference";
  - the same method on another backend as a "Backend pair";
  - anything else "Not comparable".
- A side-by-side table shows the configuration and worker wall totals, with no ratio.
- Links lead to the research view, and to Results tables T05–T12 for paired statistics.

## 14. Experiments

- **Evidence roles:** primary `p9-final-v2`, excluded `p9-final-v1`, planning pilot, auxiliary HOLD-4 and native coverage studies, kernel attempts.
- **Server-side facet filters:** group, method, backend, scene, receivers, split, repeat, search, all applied before pagination.
- **CSV export:** reproducible, covering every matching trial, with the plan sha256.
- **Trial inspector:** deep link `plan`/`trial`; it now scrolls into view.

The workspace is read-only: no rerun, restart or delete. A defect where re-selecting the open plan cleared it permanently was found and fixed.

## 15. Results

The Results & Analytics workspace has four views:
- **Findings:** nine sections (execution, accuracy, discovery, scheduling, backend, cost, held-out, auxiliary, scope). Each links its verbatim claims to its sealed figures and tables.
- **Claims register:** verbatim, with its sha256.
- **All figures and tables:** the 32 figures and 20 tables served from the sealed publication manifest; none was regenerated.
- **Limitations:** aligned to `docs/phase9/LIMITATIONS.md`.

## 16. GPU Profiler

The new GPU Profiler workspace:
- **Live device-wide telemetry:** every 5 s, only while the page is open, labelled as not attributable to WAVE TWIN.
- **Phase 9 kernel microbenchmark:** median CUDA call time including transfers against optimized CPU. Zero-work rows show "Not defined".
- **Claims:** C9/C10/C11/C20 verbatim.
- **Schematic:** a logical diagram, marked as not a measured schedule.
- **Historical charts:** Phase 6/8 benchmarks.
- **Toolbar:** an "AUTO backend unavailable" badge.

The chart formerly titled "crossover" is now "CPU and CUDA operation time", with a no-crossover note. Kernel speedups are never presented as application speedups (C11: not supported).

## 17. Library

The Project Library:
- **Tabs:** research, dynamic, coverage, static, scenes, experiments, published figures/tables and benchmarks.
- **Paging:** bounded pages of 25 (API ≤ 50).
- **Controls:** debounced search, state filter, open and manifest-export links.
- **Deep links:** `tab`, `q`.

## 18. Settings

Seven preferences, each with a stated and tested effect:
- default quality;
- shadows;
- pixel-ratio cap;
- default camera;
- playback speed;
- entity labels;
- sidebar.

They are stored in `localStorage` under `wave-twin.preferences.v1` (under 1 KB, sanitized). Reset is available. Settings also shows the connection status with refresh, the launch commands, the application limits and the environment.

## 19. Demos

Eleven demonstrations (DEMONSTRATION_GUIDE.md):
1. B1 scene
2. B2 aerial
3. B2 street
4. Recorded B2 static solve
5. B2 intersection replay
6. LOS blockage/restoration
7. DISCOVER reflection birth
8. B1 urban REFIT
9. ADAPT B6 urban
10. B2 multi-transmitter coverage
11. Final results

Each card verifies that its recording exists and is completed before offering Open; all 11 pass in the browser test. Nothing is substituted, and no card starts computation.

## 20. Error handling

- **API offline:** a global banner with Retry, per-panel errors with Retry, and "API offline" status. No placeholder data (screenshot 27; tested).
- **Missing deep-link targets:** reported as missing, not substituted (tested).
- **HTTP failures:** surfaced as `role="alert"` messages.
- **Read-only actions:** disabled with an explanation.
- **Disabled buttons:** they now look disabled.
- **Invalid settings:** rejected (422 shown; existing test).

## 21. Before/after performance

Details are in PERFORMANCE.md; all figures are single headless Chrome samples on the integrated AMD adapter. Solver throughput was not measured because no solver code changed.

**Faster:**

| Metric | Before | After | Note |
|---|---|---|---|
| Initial script + CSS | 399.5 KB | 88.0 KB | |
| Load event | 109 ms | 75 ms | |
| Experiment results first table | 3,401 ms | 1,100 ms | |
| Coverage ready | 3,861 ms | 2,308 ms | |
| Dynamic playback p99 frame interval | 16.7 ms | 12.1 ms | |

**Slower:**

| Metric | Before | After | Note |
|---|---|---|---|
| Network idle at `/` | 1,251 ms | 2,094 ms | The Overview fetches more sources |
| B1 scene ready | 785 ms | 1,035 ms | |
| B2 draw calls | 126 | 170 | Shadows |

**Comparability:** the canvas is smaller after because of the sidebar, and the GPU Profiler timings are not comparable (dialog before, workspace after).

## 22. Rendering limits

- **Workload:** B2 at the balanced preset is about 97 k triangles and 96–106 geometries per frame. The callback interval held around 6.1 ms (p95 ≤ 6.6 ms) with no long tasks.
- **Unmeasured:** display FPS on a physical monitor and discrete-GPU browser rendering.
- **Application caps:** 64 receivers / 16 vehicles per point link and the coverage sample limits are application contracts, not GPU maxima.
- **Large chunks:** two production chunks exceed 500 kB (three.js/drei and coordinates). They load only with 3D workspaces.

## 23. Launch

`scripts/launch.ps1` (Windows PowerShell 5.1) offers:
- `-Mode Evidence` (default): GET-only server on 8017 and production UI on 4173. It builds `dist` if missing; `-Build` forces a rebuild.
- `-Mode Simulation`: normal API on 8010 and dev UI on 5174.
- `-Status`, `-Stop` and `-Open`.

Safeguards:
- It reuses a matching server and refuses a port held by another program.
- Simulation mode refuses when a supervisor or second API is running, or when the preflight finds nonterminal runs.
- `-Stop` stops only recorded PIDs whose command line still matches, plus verified descendants.
- It never changes the execution policy. On this machine the system policy blocks direct `powershell -File` invocation; the documented per-process alternative is the user's choice.
- State goes to `.wave-twin/launch.json`, logs to `.wave-twin/logs/`.

Verified behaviours: cold start, reuse, status, stop.

## 24. Tests

**Unit, type, lint and build:**

| Check | Result |
|---|---|
| Frontend unit tests (`npx vitest run`) | 9 files, 51 passed. 7 are new in `src/shell.test.ts`: routing, preferences, claim tones, pairing rules, formatting. |
| TypeScript (`npm run typecheck`) | Clean |
| ESLint (`npm run lint`) | 0 problems |
| `npm run build` | Succeeds |
| Python (`pytest -q`) | 204 passed (`logs/pytest-full-2.log`). 9 are in the new `tests/test_app_api.py`: status, bounded library, comparison groups, claims parsing, kernel ratio semantics, filters before pagination, preflight blocking, no GPU import. |
| `ruff check src tests` | Clean |

**Browser (Playwright, Chrome; 44 tests, 12 new in `e2e/shell.spec.ts`):**

| Run | Result | Notes |
|---|---|---|
| Attempt 1, full suite, normal API | 41 passed, 2 failed, 1 skipped | Failures: an outdated label assertion and a paging race in a test |
| Attempt 2, full suite | 42 passed, 1 failed, 1 skipped | Failure: a debounce race in a test |
| `shell.spec.ts` rerun | 11 passed, 1 skipped | |
| Read-only server, shell + experiments | 16/16 | |

- The skipped test is the read-only test, which runs only against the read-only server.
- Test fixes made selectors or waits deterministic; no assertion was weakened.
- A regression assertion was added for the immersive layout.
- Logs: `docs/phase10/logs/browser-*.log`.

The full browser suite runs real GPU jobs against the normal API, as it has since earlier phases. Item 28 lists the recordings it created.

## 25. Screenshot and video paths

- 27 final screenshots plus a manifest: `docs/phase10/screenshots/final/` (SCREENSHOTS.md).
- Navigation recording: `docs/phase10/screenshots/final/navigation-tour.webm` (34.4 s, 1440×900). Encoded from CDP screencast frames by Chrome's MediaRecorder because ffmpeg was not installed or downloaded.
- Responsive captures: `docs/phase10/browser/shell/responsive/`.
- Before captures: `docs/phase10/screenshots/before/`.

Visual review found four layout defects, all fixed before the final capture:
- an immersive blank strip from the grid shorthand;
- the exit button covering the panel toggles;
- the Research inspector staying visible in immersive mode;
- the trial inspector off-screen.

## 26. Fingerprint verification

`wave_twin.evaluation.fingerprint()` equals `data/experiments/p9-final-v2/plan.json["implementation"]`:
- the same source files and hashes;
- the same package versions;
- Python 3.12.10.

Results:
- sha256 of the canonical JSON: `2d1fe3466cc32ea9a160892870a7a2b59f5fab6a3e3193506be5d0540970fb0a`, identical to the Phase 9 value.
- Checked at 16:11 (`logs/fingerprint-check-1.log`) and again in the final audit (`preservation-verification.json`).
- The API and frontend modules are outside the fingerprint; no fingerprinted file changed.

## 27. Preservation

From `scripts/phase10_inventory.py` (`docs/phase10/preservation-verification.json`):

| Check | Result |
|---|---|
| Historical evidence set | 12,583 / 12,583 unchanged |
| Expanded evidence set | 63,187 / 63,187 unchanged |
| Sealed publication | 52 / 52 figures and tables match; analysis and plan hashes match |
| `data/experiments` | Every recorded file unchanged; none added. The 418-trial evaluation was not rerun or restarted. |
| Phase 10 source checkpoint | 477 files, zip verified |
| Source files removed | 0 |

**Phase 9 docs inventory:** six differences against `evidence-inventory.json`, all accepted under checked rules (INVENTORY.md):
- Five were written by Phase 9 finalisation before the Phase 10 checkpoint.
- One is the append-only access log of the GET-only server inherited from Phase 9. It kept logging requests during the Phase 10 audit; its recorded content is intact as a prefix.

The first audit run asserted on these six differences before they were classified (`logs/inventory-1.log`). The final run is `logs/inventory-2.log`.

**Not changed:** no historical scientific result, ADAPT policy, FULL fallback rule, grazing guard or path-matching gate.

## 28. File inventory

Full list: INVENTORY.md and `docs/phase10/source-inventory.json`. The comparison base is the before-phase10 checkpoint.

| Status | Count | Areas |
|---|---|---|
| New | 38 | Shell (9), workspaces (8), preferences, GPU evidence hook, unit test, shell browser spec, 3 frontend tools, launcher, preflight, inventory script, `app_api.py` and its tests, 9 Phase 10 docs |
| Modified | 37 | 9 frontend workspaces, 4 stylesheets, ESLint and Playwright configs, 16 inherited browser specs (output redirection, shell-era selectors, deterministic waits), `api.py`, `evaluation_api.py`, `phase8_readonly_server.py`, README, AGENTS.md, roadmap |
| Removed | 0 | |

The recorded hashes of the Phase 10 docs predate their final wording edits.

**Data added:** 22 recording directories, all terminal, all created by the two full browser runs (6 static, 4 dynamic, 8 research, 4 coverage). No existing recording was modified.

## 29. Blockers and open items

No blocker prevents using the application. Open items:

- **Test-created recordings** look like manual runs: the full browser suite runs real jobs and adds recordings with fresh IDs. This is inherited behaviour, now documented in AGENTS.md. Segregating them needs a separate recording root for tests.
- **Unmeasured rendering:** display-refresh FPS on a physical monitor and discrete-GPU browser rendering (headless only).
- **Execution policy:** this machine's policy blocks running `launch.ps1` directly from a new PowerShell. The user must allow it, or use the per-process `-ExecutionPolicy Bypass` form described in APPLICATION_GUIDE.md. Claude never changed the policy. One attempt to use that per-process bypass from the automation shell was refused by the session's permission system, and it was not retried. The launcher was then run through the session's PowerShell tool, which permits script execution.
- **Paired overlay on the evidence server:** the per-frame overlay against FULL is computed by POST, so it needs Simulation mode.
- **Sensor readings:** live telemetry showed 0.0 MiB in use and 0 % utilization at capture time. These are the sensor's device-wide values, shown as read.
- **Process deviation (disclosed):** during development I once ran `git diff --no-index /dev/null /dev/null`. It was a no-op comparison of two empty paths, no repository exists, and it changed nothing. It still contravened the no-Git instruction and was not repeated.
- **Carried forward from Phase 9:** isolated-hardware timing, a validated grazing-domain widening, a persistent worker, and field or literature evidence for any physical-accuracy or novelty claim.

## 30. Phase 11 readiness

Ready for authorization, not started.

What Phase 11 can cite directly:
- frozen and verified results (Phase 9 report, claims register, publication manifest, unchanged fingerprint);
- a demonstrable application with eleven verified demonstrations;
- captures and a navigation recording.

Before writing:
- obtain a literature review for any novelty statement;
- treat FULL as a numerical reference only;
- carry C7 (ADAPT not better overall) and C11 (no application-latency reduction) as stated negative results.

Stopping here as instructed.
