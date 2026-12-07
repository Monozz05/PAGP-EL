# Experimental framework
Planned protocol · No experiment results exist in Phase 0

## Validation ladder

1. Analytic free-space SISO reference: length, absolute delay, inverse-square gain and carrier phase. Phase 0 executes this at 3.5 GHz and distances 10, 20 and 40 m.
2. Finite planar reflector: image-method point, path length, polarization/Fresnel coefficient and occlusion. Include grazing/edge/degenerate cases.
3. Motion fixtures: a receiver crossing a LOS boundary and a translating blocker; compare full recomputation at every fixed simulation timestamp.
4. Real Bengaluru scenes: compact, medium and large cached extracts; record exact bounds, triangulation, source data, heights/material assumptions and checksum.
5. Controlled method comparisons only after geometry and coefficient tests pass.

A visually plausible line is not validation. The current custom GPU kernel checks only segment length against NumPy, not radio propagation.

## Planned experiment families

Phase 1 completed controlled static validation, a small sampling pilot, and browser/worker responsiveness measurements. See [phase1](phase1/REPORT.md). These do not implement the full framework below; no incremental comparison or research speedup is claimed.

Phase 2 adds eight deterministic 17-frame FULL pilots, three controlled analytical checks, five urban demonstration configurations, lifecycle/partial replay tests and separate rendering/solver timings. See [phase2](phase2/REPORT.md). These are short validation/demo workloads; held-out evaluation, multiple seeds, scale studies, coverage and method comparisons remain future work.

| Family | Variables | Outcomes |
|---|---|---|
| Static convergence | Path depth, ray/sample budget, seed, material/height sensitivity | Reference stability, discovered topology, channel/power metrics |
| Receiver motion | Speeds, turns, trajectories, receiver count | Reuse, missed births, channel error, per-frame latency |
| Moving blockers | Vehicle size/material/pose and crossings | LOS/NLOS transitions, invalid reuse, detection lag |
| Scene scaling | Geometric complexity, area, receivers and paths | Latency, peak memory, throughput, failure limits |
| Budget trade-off | Refresh interval, discovery allocation, adaptive thresholds | Accuracy/latency curves with identical total budgets |
| Ablations | Refit, coefficient updates, discovery, scheduling, CPU/GPU | Contribution of each component and overhead |
| Display contention | Browser closed/idle/navigation/replay and graphics adapter | Solver latency and rendering frame times independently |

## Reproducible execution

Each run stores a validated configuration, scene and trajectory hashes, solver/method versions, seed, hardware/driver, precision, enabled interactions, ray budget, initialization/JIT/warm-up costs and raw per-frame records. Deterministic mode is explicit: the installed Sionna implementation notes that seed alone does not ensure deterministic candidate generation.

Reference runs must match every physical setting and trajectory timestamp. Count total work including full-refresh frames, transfers, discovery, serialization and scheduling; distinguish compute-only from end-to-end timings. Do not compare a single-receiver incremental method to a multi-receiver reference and call the difference speedup.

Begin with short pilots and record their actual costs before scaling. Use development scenes/trajectories for tuning, then freeze parameters and evaluate held-out routes, blocker timings and at least one held-out geographic area. Use paired runs and report distributions, sample counts and uncertainty across independent runs/routes, not falsely independent correlated frames.

Use at least three seeds in initial stochastic pilots and expand repetitions based on observed variance. Keep initialization and warm-up visible; report both steady-state and amortized total latency. Preserve failures/timeouts/outages rather than dropping them from speed or accuracy summaries.

Future exports: run manifest JSON, per-frame numeric arrays/Parquet, summary CSV, plot source/configuration and labeled figures. No experiment manager or statistical summary should fabricate a run when evidence is absent.

## Phase 0 evidence

The initial Phase 0 tests were compatibility and software correctness checks, not the experiment families above. Actual outcomes and limitations are recorded in ENVIRONMENT.md and docs/initialization. Physical measurements, calibration and novelty evaluation remain future work.


## Phase 3 pilot evidence

Ten fixed controlled/urban scenarios, K=4 paired FULL/REFIT/DISTANCE recordings, three no-refresh birth/restoration studies, one same-seed FULL repeat and two seed observations produced 36 runs / 612 frames. See phase3/MEASUREMENTS.md and phase3/validation-20261206T164652Z/validation.json. These are short correctness pilots, not a large-scale ablation or general performance claim.

## Phase 4 pilot evidence

[67 runs / 1,139 frames](phase4/validation-20261206T181430Z/validation.json) cover five controlled birth/restoration cases, coplanar seam, two-receiver motion, urban LOS, adverse urban grazing and development/held-out urban reflections. FULL, REFIT off/K4, DISCOVER exhaustive/filtered/K4 and bounded budgets 0/1/8 are included. Two scenarios have three alternating main-method repeats. No held-out parameter tuning was performed. The held-out trajectory shares the same urban scene and is not an independent-city test. Event recovery, accuracy, per-component costs and variability are in [measurements](phase4/MEASUREMENTS.md); negative cases remain visible. This is a manageable pilot, not a publication-scale ablation or physical validation.


## Phase 5 frozen pilot

The plan in phase5/validation-20261206T190810Z/frozen-plan.json precedes all held-out execution and stores policy, source, scenario/config identities and method order. Nine scenarios, 79 runs, 1,343 frames, two primary-method workers on the multi-receiver controlled/urban workloads, B=0/1/6/24 where specified, and four safe ablations. New held-out obstruction timing and urban routes/seed use the existing geography. Per-frame paired metrics, current and next-frame offline risk association, service diagnostics and measured mean/median/p95/variability are retained. No retuning followed held-out outcomes. Measurements and limits: phase5/MEASUREMENTS.md; auxiliary batch/HOLD evidence: phase5/SELECTIVE_SIONNA.md.


## Phase 6 continuation

Phase 6 main pilot: 98 recordings / 1,666 frames across eight prior controlled/urban/held-out scenarios, plus 18 free-space recordings / 306 frames. Same-method CPU/CUDA equality covers 816 frames; original/vectorized CPU equality covers 136. Microbenchmarks cover 0/1/8/32/128/257/512 segments, synthetic and real urban geometry, and four block sizes with seven measured repeats. Profiles cover 1/3/8 receivers. Raw inputs/configuration hashes, timings, failures, plots and caveats live under docs/phase6. No ADAPT retuning or publication-scale inference.


## Phase 7 continuation

Phase 7 includes controlled free-space sample/seed convergence, an independently checked finite reflection map, controlled vehicle shadow/recovery, multiple transmitters, 10/5/2/1/0.5 m urban maps, several heights and actual recorded urban vehicle snapshots. Invalid exploratory source placements are explicitly excluded. Immutable identities and raw outputs are linked in phase7/MEASUREMENTS.md.

## Phase 8 scale pilot

Saved B2 workloads pair FULL with unchanged REFIT, DISCOVER, ROUND_ROBIN and ADAPT using CPU/CUDA visibility backends. A matched B1/B2 4-receiver/2-vehicle case isolates geometry size; B2 16/32/64 receivers with eight vehicles measures population scaling. An explicitly separate LOS-only ablation avoids misrepresenting conservative reflective fallback as incremental reuse. Timestamped scripts record configurations, immutable outputs and offline comparisons; see phase8/REPORT.md. Native spatial maps vary resolution, sampling, height, transmitter count and locked dynamic state. This is a feasibility pilot, not final statistical or field validation.
