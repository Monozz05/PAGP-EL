# Phase 3 milestone report

Phase 3 implements and verifies conservative incremental ray tracing for the declared supported model. It does not establish research novelty, physical-world accuracy or a general speedup. No subsequent phase has been started. The previous project was not accessed or modified; no Git/GitHub operations or dependency upgrades were used.

1. **Implementation.** Independent electromagnetic and topology modules, REFIT/DISTANCE engine, dedicated leased worker, immutable research recordings, CLI, API, schema-generated TypeScript contracts, replay, topology inspector, rejected-path diagnostics and paired comparison workstation are implemented. Existing static/dynamic workflows are preserved.
2. **Supported physics.** SISO isotropic global vertical polarization; LOS and one static planar slab reflection; moving receivers and moving visibility obstructions. Production scenes retain 3.5 GHz. No diffraction, diffuse scattering, transmission, Doppler, moving-reflector reuse or multibounce reuse is claimed.
3. **Verified conventions.** Sionna `Paths.a` is carrier-free; exported `cir(normalize_delays=False)` coefficients include negative carrier propagation phase and absolute delay. Coefficients exclude transmit power. Finite 0.1 m slab and polarization transforms were verified against installed source and CUDA probes; see [conventions](ELECTROMAGNETICS.md).
4. **Independent formulation.** NumPy float64 image geometry, distance/delay, passive complex permittivity, finite-slab TE/TM coefficients, Cartesian Jones operator, antenna projections and carrier-baseband coefficient. No fitted correction factors. Channel response uses frequency offsets to avoid applying carrier phase twice.
5. **Analytical validation.** 160 strict reflection probes, 35 slab checks and 24 free-space checks pass. Carrier-free reflection error divided by free-space amplitude <=2e-5 (observed 1.417033e-5); slab absolute error <=2e-5 (observed 1.262424e-5). Canonical baseband phase additionally accounts for measured float32 delay representation; all assumptions and earlier failed probes are retained in [physics evidence](physics-20261206T162545Z/physics.json).
6. **Reflection geometry.** Independent image-source reconstruction and finite-face membership pass. Maximum supported probe reflection-point error is 0.238568 mm against a 1 mm gate. Forty 85-degree diagnostic cases remain outside that gate. Production reuse requires incidence cosine >=0.2; it falls back otherwise.
7. **Topology/cache.** Stable endpoint/ordered-surface/scene-version identity; connected coplanar same-object/material grouping preserves internal seams. Cache stores source provenance, last full refresh, current geometry and last validated frame. It is bounded to 5,000 entries and replaced on FULL refresh. Unknown/duplicate mappings are explicit.
8. **Visibility.** Current authoritative RF triangles and transformed vehicles, conservative AABB filtering followed by triangle tests, brute-force cross-checks, finite-face and endpoint-specific self-intersection rules. Decorative geometry cannot block radio paths.
9. **Methods.** FULL is fresh Sionna every frame. REFIT independently recomputes supported geometry and physics. DISTANCE freezes the last refresh's angular/material response while updating distance amplitude and phase; it is explicitly approximate. HOLD-K, DISCOVER and ADAPT remain planned.
10. **Fallback/refresh.** Initialization, periodic K, explicit refresh frames, optional invalidation safeguard, unsupported/ambiguous/uncertain paths and capacity handling are recorded. At most one FULL call per frame; discarded reuse attempts are excluded from output reuse counts. No-refresh mode exposes missing births.
11. **Controlled scenarios.** All scenario gates pass across unchanged/moving free space, finite planar motion/exit, LOS obstruction/restoration, reflected-segment obstruction and LOS birth. Finite reflection exits at frame 10; LOS obstruction invalidates at frame 6; reflected segment at frame 5. No-refresh misses 13 newly born LOS paths, 6 restored LOS paths and 6 reflected paths over their respective recordings. K=4 misses 0, 1 and 2 respectively; periodic refresh does not guarantee completeness.
12. **Urban scenarios.** Genuine cached Indiranagar geometry is unchanged. LOS-only and held-out receiver-motion cases use 5 FULL solves/17 frames and reuse 12 paths each. The one-reflection urban case performs 17 FULL solves with zero reuse because grazing guard fallback applies. The held-out case uses the same geography; no held-out-city claim.
13. **Accuracy.** Planar-motion matched coefficient NMSE is 2.447481e-9 for REFIT versus 2.242861e-5 for DISTANCE, with zero missing reference paths. Urban LOS REFIT NMSE is 5.153107e-8; held-out LOS is 1.394222e-7. Matched errors are accompanied by recall, unmatched energy and all-path channel/power errors. Undefined values have reasons. See [complete measurements](MEASUREMENTS.md).
14. **Solver counts.** The primary evaluation comprises 36 independently executed recordings and 612 committed frames. Each FULL reference has 17 calls. Most REFIT K=4 cases have 5; reflected obstruction has 7; urban reflections have 17. Three no-refresh REFIT cases have one call each. Separate smoke, API/browser and CLI runs are not pooled into these pilot counts.
15. **Measured time.** Steady medians include refresh overhead: planar FULL 60.154 ms vs REFIT 14.189 ms; urban LOS 209.904 vs 55.365 ms; urban reflections 258.759 vs 314.688 ms. Same-seed FULL repeat is 386.196 ms, demonstrating substantial short-run timing variability. Initialization, first-frame, per-component and total times are separately recorded. These are descriptive pilot observations, not robust speedup estimates. The retained navigation test observed approximately 164 FPS during a real static solve on AMD browser graphics, distinct from NVIDIA solver throughput. On-demand research replay intervals include idle time and are not an FPS benchmark.
16. **Comparison limitations.** Strict matching requires identical physical states/configuration/seed and topology plus 1 mm geometry agreement. Same-seed urban repetition matched in this pilot; two other seeds returned the same path counts. Neither result proves complete path discovery. No reference recording enters the incremental decision process; the worker's Python file-open guard is an additional testable safeguard, not an OS security boundary.
17. **Tests.** Latest software verification: [verification-20261206T170915Z](verification-20261206T170915Z/verification.json): **106 Python tests, 27 frontend tests**, Ruff, ESLint, TypeScript, pip consistency and production build all exit 0. Chrome: all **14 distinct browser checks pass** across the initial regression and targeted rechecks. The initial run had 13 passes and one missing-output-directory failure in an older test; fixed without weakening assertions. [Initial run](browser-initial-regression.json), [legacy recheck](browser-legacy-recheck.json), [research recheck](browser-all-tests.json). Research browser tests launch genuine REFIT jobs. Exact commands and outcomes are recorded below and in JSON evidence. Existing HTTPX deprecation and renderer bundle-size warnings remain non-failing.
18. **Visual evidence.** Twelve actual application screenshots were captured and inspected, covering FULL, method selection, reused LOS, reconstructed reflection, surface/point, topology, invalidation, refresh, paired overlay, urban replay, numerical errors and measured times. See [screenshot index](SCREENSHOTS.md). Early captures that raced scene loading were recaptured after a renderer-readiness wait. No mock results are used.
19. **Inventory/backups.** Pre-change source backup: `backups/before-phase3-20261206T161636Z/source.zip`, with 156 hash-verified files and `inventory.json`. [Current changed/created inventory](INVENTORY.md) and `inventory.json` list source changes and hashes. Existing scene data, raw OSM and Phase 1/2 evidence remain preserved; new browser regression outputs are under this phase's directory.
20. **Blockers/unverified capabilities.** No remaining blocker for the declared Phase 3 model. Conservative grazing fallback limits practical urban-reflection reuse; unsupported antennas/interactions still require FULL. No field measurements, large-scale statistical trials, complete discovery guarantee, custom incremental CUDA or advanced candidate discovery. Initial NumPy/CPU performance is not claimed optimal. NVIDIA drives the solver; browser graphics use integrated AMD on this machine. No dependency changes were required.
21. **Reproduction.** Commands below run locally without paid services, imagery or access tokens. Use fresh run IDs/evidence paths. GPU commands use the existing lease; do not run a second API supervisor against a CLI recording root while a recording is in progress.
22. **Next milestone.** Investigate controlled candidate discovery and path-birth recovery, then address grazing reflection robustness and profile the verified CPU bottlenecks. Preserve FULL pairing and independent coefficient gates before selective solving, adaptive policies or custom CUDA acceleration. Stop here pending the next phase.

## Exact local commands

PowerShell, project directory:

```powershell
Set-Location -LiteralPath 'C:\Users\Manjo\Desktop\7thSemEL2'
.venv\Scripts\python.exe -m wave_twin serve --port 8010
```

Second terminal:

```powershell
Set-Location -LiteralPath 'C:\Users\Manjo\Desktop\7thSemEL2'
npm.cmd run dev -- --port 5174 --strictPort
```

Open `http://127.0.0.1:5174/?workspace=research`. Choose a persisted recording or a scenario/method and Compute recording. Choose a matching FULL recording in the comparison inspector. Frame controls synchronize the pair. The previous static and dynamic workspaces remain linked.

Run from CLI (with no competing API supervisor for the same root):

```powershell
.venv\Scripts\python.exe -m wave_twin research --scenario p3-planar-motion --method FULL --run-id review-planar-full
.venv\Scripts\python.exe -m wave_twin research --scenario p3-planar-motion --method REFIT --refresh-interval 4 --run-id review-planar-refit
.venv\Scripts\python.exe -m wave_twin compare --reference review-planar-full --method-run review-planar-refit --frame 1 --output .runtime\review-comparison.json
.venv\Scripts\python.exe scripts\phase3_physics.py
.venv\Scripts\python.exe scripts\phase3_validate.py
.venv\Scripts\python.exe scripts\verify.py
npm.cmd run test:browser --workspace frontend
```

Individual CPU check (workspace scratch avoids Windows AppData pytest permissions):

```powershell
$env:PYTEST_DEBUG_TEMPROOT = 'C:\Users\Manjo\Desktop\7thSemEL2\.runtime\pytest'
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m ruff check src tests
.venv\Scripts\python.exe -m pip check
npm.cmd run typecheck
npm.cmd run lint
npm.cmd test
npm.cmd run build
```

The browser harness starts its own local QA API/UI on 8017/4173 and shuts them down. Do not stop unrelated services on 8000/5173. JSON evidence timestamps are UTC; the user's local timezone is Asia/Calcutta. This milestone's local completion date is 6 December 2026.
