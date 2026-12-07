# Phase 4 milestone report

**Phase 4 is implemented and verified for the declared supported model.** DISCOVER independently recovers LOS and single-static-reflection births/restorations, with conservative filtering, explicit bounded search and actual workstation inspection. No Phase 5 implementation was started. No Git/GitHub operations, previous-project access, dependency upgrades or fabricated research outputs were used. Local completion: 7 December 2026 (Asia/Calcutta); artifact names retain UTC timestamps.

1. **Implementation summary.** Added independent surface/candidate search, bounded restoration history, discovery accounting, event metrics, schema 4.0, CLI/API controls, generated frontend contracts and DISCOVER workstation controls/diagnostics. Existing FULL/REFIT/DISTANCE and static/dynamic workflows remain available. [Implementation](IMPLEMENTATION.md).

2. **Baseline reproduction.** Twelve fresh leased recordings / 204 frames reproduce planar reuse, 13 missing newly available LOS path-frames, six missing reflected path-frames and the adverse urban case's 17 FULL calls with zero reuse. Original Phase 3 evidence remains unchanged. [Baseline](baseline-20261206T175955Z/baseline.json).

3. **LOS discovery.** Each configured pair is reconstructed directly from current authoritative endpoints, independently checked against static/moving RF triangles, then assigned verified free-space physics and canonical identity. First observation, restoration and continuation are distinct; continuing paths are deduplicated rather than counted as discoveries.

4. **Reflected-path discovery.** Enumerates static canonical connected planar surfaces; image-source intersection, finite membership, sidedness/reflection law, both segment visibility tests and the existing float64 slab/polarization coefficient are required. Newly available moving-reflector paths are outside the candidate model. No second coefficient implementation or empirical correction was added.

5. **Exhaustive reference.** Deterministic CPU enumeration is implemented independently of FULL recordings. Exhaustive and filtered output topology sets agree in 102 recorded frame pairs, plus randomized controlled/urban CPU checks. This is supported geometric-model validation, not a claim of complete physical multipath.

6. **Filtering/prioritization.** Vectorized image-point/AABB and sidedness conditions reject safe impossibilities while retaining uncertain cases for the scalar validator. Bounded mode ranks by image path length, with stable transmitter/receiver/surface tie-breaks. Ranking is explicitly geometric, not verified received power. Urban development reduces 1,219 surfaces to 23 reflection attempts per searched frame.

7. **Budget semantics.** Global reflection-reconstruction attempts per frame; LOS does not consume the budget. Exhaustive/filtered ignore the stored numeric limit. Bounded 0/1/8 variants record omitted candidates and incomplete-search status. No budget is described as a wall-clock guarantee. Budget 0 intentionally fails to recover finite-face entry (ten missed path-frames).

8. **Grazing root cause.** A 132-case angle/scale/orientation/material diagnostic identifies Sionna's coordinate-scaled backward-ray offsets as the dominant point shift in controlled cases, with smaller float32 residuals. The installed offset function predicts the displacement without changing installed code or fitting production results. [Grazing findings and source hashes](GRAZING.md).

9. **Validated angle range.** Production remains cos(theta)>=0.2 (approximately <=78.463 degrees), within the previously tested model/coordinate domain. The original 160 strict reflection probes, 35 slab checks and 24 free-space checks pass again; 40 grazing cases remain diagnostic. The angle bound alone is not a universal coordinate-scale accuracy guarantee. No grazing expansion or weakened 1 mm/EM gate is claimed.

10. **Fallback behavior.** Initial/periodic/explicit refresh, cached unsupported geometry, uncertainty, unsupported visible search candidates and capacity limits retain FULL fallback. At most one FULL call per frame. Discarded incremental attempts are timed and labeled; they are excluded from output discovery/reuse. The original urban grazing case still uses 17 FULL calls/17 frames.

11. **Cache/deduplication.** Canonical endpoint/surface/version IDs preserve seams and distinguish unrelated structures. Accepted candidates enter the active cache. Bounded observed history distinguishes restoration, with explicit expiry/eviction limitations. Scene/config changes cannot silently reuse stale cache data. Static visibility arrays are cached following baseline profiling evidence.

12. **Controlled recovery.** Receiver-emergence LOS, vehicle-cleared initial LOS, restored LOS, finite-face reflection entry and restored reflection all recover at the first corresponding FULL frame, with one initialization FULL and no subsequent FULL in filtered no-refresh runs. Misses fall from 4/13/6/10/5 REFIT path-frames respectively to zero. Seam and two-receiver checks pass.

13. **Actual urban results.** Unchanged Indiranagar development geometry yields matching supported active paths. The frozen held-out trajectory recovers one new reflection at zero-frame delay, eliminating seven REFIT misses. It is held-out motion on the same geography, not an independent city. The adverse original grazing workload remains in the report.

14. **FULL/REFIT/DISCOVER comparison.** Primary matrix: **67 recordings, 1,139 frames, 52 paired comparisons**. FULL, REFIT off/K4, DISCOVER exhaustive/filtered/K4 and bounded budgets 0/1/8 are represented. Three alternating main-method repeats cover finite entry and urban development. FULL pairing is strict by default; explicit REFIT comparison is labeled a difference from an incomplete method. [Measurements](MEASUREMENTS.md).

15. **Accuracy/events.** Filtered no-refresh recovery cases have zero missing/additional paths and event recall/precision 1.0 where defined. Urban development matched coefficient NMSE is 9.224e-10; held-out is 5.142e-9, with 0.1405/0.1313 mm maximum reflection-point discrepancies. All-path channel and power errors accompany matched-only metrics. Unrecovered episodes and zero denominators retain null reasons. There were no unmatched discoveries in this matrix; future unmatched outputs must not automatically be labeled invalid. [Definitions](METRICS.md).

16. **Computation breakdown.** Urban filtered steady medians include 15.697 ms candidate visibility, 7.013 ms reconstruction/finite membership, 0.487 ms candidate coefficients and 0.354 ms filtering; search subtotal is 25.054 ms and end-to-end is 44.414 ms. Initialization, FULL solve/extraction, cache, serialization, persistence and discarded work are recorded separately. Nested scopes are not summed twice.

17. **Variability.** Repeated urban steady median/p95: FULL 180.568/248.561 ms, REFIT 24.290/28.626 ms, exhaustive DISCOVER 310.679/348.123 ms, filtered DISCOVER 44.414/48.386 ms. Filtered per-worker medians 44.823/43.833/44.627 ms; IQR 3.635 ms. Exhaustive discovery is slower than FULL here, and filtering is not faster on the one-surface workload. These are descriptive correlated pilot samples, not general speedup estimates.

18. **CPU bottlenecks.** Baseline cProfile identified repeated static visibility-array construction. The separate discovery profile identifies segment/triangle visibility and finite-face reconstruction/least-squares work as dominant; small NumPy calls contribute overhead. Authoritative state validation and persistence remain material costs. [Profiles and breakdown](MEASUREMENTS.md).

19. **Future CUDA recommendations.** First batch segment/AABB/triangle visibility and image/finite-face tests, then compare CPU vectorization and CUDA including setup, transfer, synchronization and launch costs. Preserve conservative uncertainty/endpoint semantics. The measured small coefficient/ranking costs do not justify forcing GPU acceleration into them. No custom incremental CUDA or ADAPT scheduler was implemented.

20. **Tests and commands.** [Final software checks](verification-20261206T184219Z/verification.json): **127 Python tests, 31 frontend tests**, Ruff, pip consistency, TypeScript, ESLint and production build all exit 0. [Full Chrome regression](browser-full-regression-passed.json): **16/16 passed**. [Final discovery visual/video recheck](browser-all-tests.json): **2/2 passed** after inspector text fixes, including native video decode. [CLI execution and both comparison modes](cli-20261206T184253Z/verification.json): all three commands exit 0, 17 genuine DISCOVER frames, reference guard active. Existing HTTPX deprecation, large-renderer-chunk and terminal-colour warnings remain non-failing. Exact commands appear below and in JSON logs.

21. **Visual/playback evidence.** Fifteen actual screenshots and a short genuine WebGL playback clip were captured and inspected. Reflections align with canonical faces; rejected rays are dashed diagnostics; one active colour legend is used; long fallback reasons wrap. Latest active-DISCOVER orbit measurement is about 162 FPS on AMD ANGLE, with 6.9 ms p95 callback interval and 131 ms tested control interaction; these are renderer measurements, separate from NVIDIA solver throughput. [Screenshots, decoded playback and raw renderer data](SCREENSHOTS.md).

22. **Inventory/preservation.** Pre-change checkpoint `backups/before-phase4-20261206T175917Z/source.zip` contains 205 hash-verified files. [Changed/created source inventory](INVENTORY.md) and [preservation verification](preservation-verification.json) document the final state. All 1,597 pre-Phase-4 geographic/data/evidence files in the preservation manifest remain byte-identical. Earlier schemas/recordings remain readable without rewriting their hashes.

23. **Limitations and failures.** No remaining blocker for the scoped Phase 4 milestone. Grazing expansion, moving-reflector discovery/reuse, multibounce, diffraction, scattering, Doppler, coverage, scene expansion, adaptive scheduling, custom incremental CUDA, physical calibration and publication-scale studies remain unimplemented/unverified. New moving-reflector births can be absent from the static search. Budget/history/diagnostic limits are explicit. Earlier grazing serialization/coordinate failures and an eight-run pilot reporting failure are preserved. Browser verification exposed and fixed a Windows transient manifest-read race that could stop the supervisor; bounded reads, persistent-failure queue resilience and regression tests were added. A library initial-load race was fixed. Missing optional FFmpeg was resolved using native Chrome capture; no dependency installation was necessary. Initial browser failures remain in `browser-discovery-initial.json`, `browser-regression-initial.json` and their retained failure directories. No failed measurement is counted as a passing scientific probe.

24. **Local reproduction.** Use the commands below with fresh identities/paths, the existing pinned environment and no competing API supervisor on a CLI recording root. The application runs without paid APIs, external imagery or tokens. Raw scene geometry and the earlier project are untouched.

25. **Recommended next phase.** Phase 5 should validate adaptive search/refresh decisions against these frozen CPU/FULL references, then investigate batched visibility/finite-face acceleration based on measured costs. Preserve adverse grazing, low-budget and held-out cases. **Stop here: Phase 5 was not started.**

## Exact reproduction commands

PowerShell, from the project directory. Start the API:

```powershell
Set-Location -LiteralPath 'C:\Users\Manjo\Desktop\7thSemEL2'
.venv\Scripts\python.exe -m wave_twin serve --port 8010
```

In a second terminal:

```powershell
Set-Location -LiteralPath 'C:\Users\Manjo\Desktop\7thSemEL2'
npm.cmd run dev -- --port 5174 --strictPort
```

Open `http://127.0.0.1:5174/?workspace=research`. Choose DISCOVER or an existing recording; select exhaustive, filtered or bounded search. Use Candidate search diagnostics to inspect one attempted surface/path. Choose a matching FULL or explicitly labeled REFIT recording in the inspector. Load older recordings retrieves another bounded library page. Static/dynamic workspaces remain linked.

With the API stopped for CLI recording creation (fresh IDs; do not overwrite existing evidence):

```powershell
.venv\Scripts\python.exe -m wave_twin research --scenario p4-reflection-entry --method FULL --run-id review-p4-full
.venv\Scripts\python.exe -m wave_twin research --scenario p4-reflection-entry --method DISCOVER --search-mode filtered --refresh-interval 0 --run-id review-p4-discover
.venv\Scripts\python.exe -m wave_twin research --scenario p4-reflection-entry --method DISCOVER --search-mode bounded --candidate-budget 0 --refresh-interval 0 --run-id review-p4-budget0
.venv\Scripts\python.exe -m wave_twin research --scenario p4-reflection-entry --method REFIT --refresh-interval 0 --run-id review-p4-refit
.venv\Scripts\python.exe -m wave_twin compare --reference review-p4-full --method-run review-p4-discover --frame 7 --output .runtime\review-p4-full-comparison.json
.venv\Scripts\python.exe -m wave_twin compare --reference review-p4-refit --reference-kind REFIT --method-run review-p4-discover --frame 7 --output .runtime\review-p4-refit-comparison.json
.venv\Scripts\python.exe scripts\phase4_baseline.py
.venv\Scripts\python.exe scripts\phase4_grazing.py
.venv\Scripts\python.exe scripts\phase4_validate.py
.venv\Scripts\python.exe scripts\phase4_analyze.py docs\phase4\validation-20261206T181430Z
.venv\Scripts\python.exe scripts\phase4_cli_check.py
```

The analysis command regenerates derived summaries/profile only; raw recordings remain immutable. Substitute the new validation directory to analyze a new matrix. For a fresh copy of the unchanged Phase 3 physics probe under Phase 4 without modifying old evidence:

```powershell
@'
from pathlib import Path
p = Path('scripts/phase3_physics.py')
source = p.read_text(encoding='utf-8').replace("'docs/phase3'", "'docs/phase4'").replace('"docs/phase3"', '"docs/phase4"')
exec(compile(source, str(p), 'exec'), {'__name__': '__main__', '__file__': str(p.resolve())})
'@ | .venv\Scripts\python.exe -
```

Software/browser verification (browser harness owns QA ports 8017/4173 and shuts them down):

```powershell
$env:PYTEST_DEBUG_TEMPROOT = 'C:\Users\Manjo\Desktop\7thSemEL2\.runtime\pytest'
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m ruff check src tests
.venv\Scripts\python.exe -m pip check
npm.cmd run typecheck
npm.cmd run lint
npm.cmd test
npm.cmd run build
.venv\Scripts\python.exe scripts\verify.py
npm.cmd run test:browser --workspace frontend
npm.cmd run test:browser --workspace frontend -- discovery.spec.ts
```

All CUDA work uses dedicated workers and the existing GPU lease. The final metadata-only doctor output is not itself a GPU probe; actual CUDA evidence is in the leased baseline/physics/matrix/CLI/browser recordings. No unrelated service on ports 8000/5173 was stopped.
