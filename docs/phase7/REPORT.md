# Phase 7 completion report

7 December 2026, Asia/Calcutta. Genuine native wireless coverage is implemented through the independent engine/CLI, leased asynchronous workers and the Coverage Analysis workstation. Phase 8 has not started. No Git/GitHub, previous-project modification, paid imagery/API or dependency upgrade was used.

1. **Implementation.** Dedicated coverage contracts, snapshot/storage/math modules, worker and API integrate with the existing supervisor and GPU lease. The browser consumes actual binary outputs and canonical city geometry. See [implementation](IMPLEMENTATION.md).
2. **Solver conventions.** Installed Sionna RT 2.2.1 RadioMapSolver generates noncoherent spatial cell averages, ordered [transmitter,row,column]. Native gain is dimensionless; native RSS is watts. Every solve checks shape, cell centers and power scaling.
3. **Metrics.** Linear gain, gain dB, received watts/dBm, strongest transmitter power/identity and total incoherent power. Aggregation occurs in linear units. SINR is unavailable because no interference/noise model was introduced.
4. **Receiver/antenna.** Single global-V isotropic transmit antenna; ideal polarization-matched radio-map receiver. This differs from coherent vertical-SISO point links. Existing incremental methods and their scientific gates are unchanged.
5. **Grid.** Horizontal ENU plane; row north, column east; renderer (E,U,-N). Rounded-up dimensions, effective bounds, requested-region eligibility and exact cell centers are retained. Texture orientation and discrete cell selection were checked. Ground projection is presentation only.
6. **Independent validation.** High-sample free-space relative RMSE about 0.5574% against cell-average quadrature. Corrected finite planar reflection relative RMSE about 0.1558% against independent float64 slab/field-norm quadrature. A +10 dB transmit-power change produced 9.99999855 to 10.00000151 dB RSS change. This is numerical model validation, not field calibration.
7. **Sampling.** Nine direct-only runs cover 10k/100k/500k samples and three seeds. RMSE decreases with samples; seed variation is nearly absent for deterministic source directions. Fixed ray budgets leave more zero estimates at fine resolution. Zero is not proof of no physical reception.
8. **Actual urban results.** Canonical 332 x 331 m Indiranagar geometry is unchanged. At 5 m / 1.5 m height / 500k samples, 693 of 1,976 eligible outdoor cells have positive estimates; median positive RSS is about -49.45 dBm. Denominators, masks and sampling caveats matter. See [measured table](MEASUREMENTS.md).
9. **Dynamic snapshots.** Recorded vehicle cuboids are reconstructed from validated source frames. Controlled before/during/after shadow-strip gains are 1.1871566e-7, zero LOS estimate and 1.1871566e-7. Urban vehicle effects are small: relative L1 change about 0.000458, with 1,383 changed cells. Three distinct physical geometry hashes verify the states.
10. **Resolution/height.** Actual 10/5/2/1/0.5 m urban maps and 1/1.5/5/10 m validation/urban heights were computed. The 0.5 m urban map has 662 x 664 actual cells. No texture upscaling was presented as solver accuracy.
11. **Multiple transmitters.** Actual two-transmitter native output is stored per transmitter. Selection, strongest assignment and incoherent totals are supported with stable IDs/powers. No coherent combination, scheduling, handover or throughput model is claimed.
12. **Persistence/cache.** Immutable snapshots, raw NPZ and typed binary planes, metadata, SHA-256 seals, source identities and timing/version records. Browser loads validate checksums/shapes. Cache hits return the same completed ID without recomputation; replay after restart is verified. Corruption and incompatible comparisons are rejected.
13. **Timing.** Final code separates parent snapshot preparation, worker runtime initialization, scene setup, synchronized native solver, extraction and statistics work; serialization/storage is a combined scope. Native urban solver measurements span roughly 0.25-0.35 s in the 500k-sample pilot, while complete worker runs span roughly 4.1-7.4 s. Cold initialization and workload variation are reported rather than hidden.
14. **GPU memory.** Recorded urban post-operation device-wide readings were 221 MiB; these are not peak or per-worker allocations. Resource limits bound cells, samples and transmitters. No intentional out-of-memory stress was run on the 6 GB GPU.
15. **Frontend performance.** One texture/plane, nearest-cell rendering, explicit disposal and a two-scene identity cache preserve static geometry across map changes. A recorded coverage-generation camera action took 46 ms in the final live check. Texture and orbit callback measurements are in screenshots/renderer.json; callback rates are not visible FPS. The browser uses AMD graphics, while native scientific computation uses NVIDIA CUDA.
16. **Statistics/exports.** Eligible/positive/zero/unavailable counts, positive log extrema/median/percentiles, linear mean, threshold/weak estimated areas and strongest-transmitter distribution. NPZ, coordinate CSV, discrete north-up PNG, configuration/timing/statistics JSON and compatible-map comparison JSON are available. No-data logs remain unavailable rather than fabricated low powers.
17. **Tests.** 169 Python tests and 41 frontend unit tests pass. Ruff, ESLint, TypeScript, pip consistency and production build pass. All 22 distinct browser checks have passing evidence across the full run and targeted reruns; the initial full command had two failures, which are retained and explained. Final coverage rechecks include genuine generation, cache reuse, exports and decoded native video. See [verification](VERIFICATION.md) for exact commands and exits.
18. **Visual evidence.** Sixteen requested application views plus decoded navigation inspection, WebM and numerical PNG are under screenshots/. [Screenshot index](SCREENSHOTS.md) links actual captures. Layout, city visibility, cell values, height/resolution, no-data treatment and before/during/after snapshots were visually inspected. No conceptual images were substituted.
19. **Preservation.** The verified pre-change checkpoint contains 291 source files. The original 6,142 historical evidence files and the expanded pre-Phase-7 artifact set are verified by scripts/phase7_inventory.py; see preservation-verification.json. Prior scientific data and phase reports remain unchanged. Root architecture docs are intentionally updated source.
20. **Inventory.** source-inventory.json records created/modified/unchanged source and Markdown; screenshots-inventory.json records artifact checksums. Main additions are coverage_contracts/math/storage/worker/api.py, CoverageWorkspace/Layer, coverage.ts/css/tests, GPU evaluation scripts and phase7 documentation.
21. **Limitations/blockers.** No unresolved blocker remains for the declared Phase 7 scope. There is no measured incremental spatial-map acceleration, per-cell confidence/hit count, physical-world calibration, continuous map recomputation, expanded city, new propagation model, SINR or network simulation. Source/plane and source/face degeneracies are rejected; excluded exploratory artifacts remain auditable. Historical Phase 5 negative adaptive results and Phase 6 mixed CPU/CUDA gains remain intact.
22. **Launch/reproduction.** Commands below use the existing local environment. Choose fresh IDs and keep CLI matrix execution separate from the API supervisor. Saved-map replay needs no new solver execution.
23. **Next milestone.** A separately authorized Phase 8 could investigate validated sampling-budget selection and larger independent coverage workloads, retaining zero/missing semantics and distinct point-link physics. This phase makes no novelty or spatial incremental speedup claim and does not begin that work.

```powershell
# Separate application terminals; open http://127.0.0.1:5174/?workspace=coverage
.\.venv\Scripts\python.exe -m wave_twin serve
npm.cmd run dev

# Stop the API supervisor first, or pass --root to a separate CLI recording directory.
.\.venv\Scripts\python.exe -m wave_twin coverage --config docs/phase7/urban-preview.json --run-id my-new-coverage

# Fresh timestamped validation output, GPU lease acquired inside workers
.\.venv\Scripts\python.exe scripts/phase7_probe.py
.\.venv\Scripts\python.exe scripts/phase7_evaluate.py
.\.venv\Scripts\python.exe scripts/phase7_reflection.py
.\.venv\Scripts\python.exe scripts/phase7_snapshots.py
.\.venv\Scripts\python.exe scripts/phase7_lifecycle.py
# Reproduce the analysis of this milestone's preserved recordings
.\.venv\Scripts\python.exe scripts/phase7_analyze.py
.\.venv\Scripts\python.exe scripts/verify.py
# After build/checks finish, run browser verification (do not rebuild concurrently)
npm.cmd run test:browser --workspace frontend
.\.venv\Scripts\python.exe scripts/phase7_inventory.py
```

Earlier failed naming, invalid source placement, browser capture and interrupted verification attempts are retained and excluded where appropriate. Later source changes add validation, integrity checks, timing separation and bounded rendering reuse; original scientific arrays are not rewritten to match newer code.
