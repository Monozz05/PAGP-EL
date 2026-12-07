# Phase 5 measured results

Primary pilot: **79 runs / 1343 frames / 68 FULL-paired method comparisons**, nine scenarios, 17 frames per run at 0.25 s. Two independent workers for the five primary methods on controlled and urban multi-receiver workloads; other sweeps have one worker. Source/config hashes, frozen order, commands, exits and worker isolation are in [frozen plan](validation-20261206T190810Z/frozen-plan.json) and [execution](validation-20261206T190810Z/validation.json). Raw immutable frames live under data/research-runs. [Analysis](validation-20261206T190810Z/analysis.json), per-run event/schedule JSON and frame-timings.csv retain null reasons and individual observations.

The fresh pre-implementation baseline ran FULL, no-refresh REFIT and filtered DISCOVER on four representative scenarios: 12 runs / 204 frames, all passed. Phase 4 raw evidence confirmed lost births under REFIT, zero-delay recovery under filtered DISCOVER, exhaustive/filter equivalence on 102 frame pairs, CPU visibility/finite-face costs, budget-zero misses and all-frame grazing fallback. See baseline-20261206T185519Z/baseline.json; prior Phase 4 files were preserved.

## Main accuracy-cost outcome

ADAPT is not generally better. At B=6, urban development ADAPT misses four reference path-frames; ROUND_ROBIN misses one and fixed ranked DISCOVER misses zero. The held-out urban route repeats four versus one misses. These are missing path-frames, not four distinct birth events. Greater attention to motion did not reliably identify the receiver/surface whose new path mattered. No retuning followed held-out evaluation.

| Scenario | Method | Missing / additional paths | Channel NMSE | Mean steady ms | Median ms | p95 ms | FULL calls |
|---|---|---:|---:|---:|---:|---:|---:|
| p5-controlled-multi | distance-k4 | 2 / 0 | 0.00155708 | 15.358 | 9.566 | 35.616 | 5 |
| p5-controlled-multi | discover-exhaustive | 0 / 0 | 2.9348e-10 | 13.643 | 14.701 | 16.033 | 1 |
| p5-controlled-multi | discover-filtered | 0 / 0 | 2.9348e-10 | 14.073 | 14.917 | 16.150 | 1 |
| p5-controlled-multi | adapt-b24 | 0 / 0 | 2.57167e-10 | 18.065 | 16.246 | 27.348 | 2 |
| p5-controlled-multi | round-b24 | 0 / 0 | 2.57167e-10 | 16.588 | 16.361 | 23.727 | 2 |
| p5-controlled-multi | adapt-b1 | 0 / 0 | 2.57167e-10 | 15.093 | 14.016 | 21.751 | 2 |
| p5-controlled-multi | round-b1 | 0 / 0 | 2.57167e-10 | 14.513 | 13.452 | 20.533 | 2 |
| p5-controlled-multi | adapt-b6 | 0 / 0 | 2.57167e-10 | 16.493 | 16.159 | 22.222 | 2 |
| p5-controlled-multi | round-b6 | 0 / 0 | 2.57167e-10 | 17.616 | 16.466 | 24.321 | 2 |
| p5-controlled-multi | discover-b6 | 0 / 0 | 2.9348e-10 | 13.964 | 15.138 | 15.810 | 1 |
| p5-controlled-multi | refit-k4 | 2 / 0 | 0.00154337 | 15.987 | 10.104 | 36.273 | 5 |
| p5-urban-multi | refit-k4 | 3 / 0 | 0.000450252 | 61.669 | 24.427 | 178.586 | 5 |
| p5-urban-multi | discover-b6 | 0 / 0 | 9.48e-09 | 30.658 | 30.542 | 32.722 | 1 |
| p5-urban-multi | round-b6 | 1 / 0 | 0.000151364 | 45.990 | 30.301 | 117.591 | 2 |
| p5-urban-multi | adapt-b6 | 4 / 0 | 0.000600188 | 43.868 | 30.178 | 115.764 | 2 |
| p5-urban-multi | round-b1 | 4 / 0 | 0.000600188 | 36.651 | 25.548 | 71.998 | 2 |
| p5-urban-multi | adapt-b1 | 4 / 0 | 0.000600188 | 43.394 | 26.827 | 135.335 | 2 |
| p5-urban-multi | round-b24 | 1 / 0 | 0.000151364 | 51.852 | 43.206 | 85.720 | 2 |
| p5-urban-multi | adapt-b24 | 0 / 0 | 8.34786e-09 | 53.495 | 42.897 | 92.475 | 2 |
| p5-urban-multi | discover-filtered | 0 / 0 | 9.48e-09 | 70.375 | 68.955 | 83.380 | 1 |
| p5-urban-multi | discover-exhaustive | 0 / 0 | 9.48e-09 | 650.421 | 629.716 | 789.270 | 1 |
| p5-urban-multi | distance-k4 | 3 / 0 | 0.00260437 | 62.336 | 22.608 | 219.789 | 5 |
| p5-heldout-urban | refit-k4 | 4 / 0 | 9.41235e-05 | 58.689 | 25.510 | 163.109 | 5 |
| p5-heldout-urban | discover-b6 | 4 / 0 | 9.4127e-05 | 33.493 | 32.565 | 37.817 | 1 |
| p5-heldout-urban | round-b6 | 1 / 0 | 2.35588e-05 | 52.021 | 39.960 | 107.970 | 2 |
| p5-heldout-urban | adapt-b6 | 4 / 0 | 9.41261e-05 | 47.367 | 31.689 | 96.067 | 2 |

Steady means exclude frame zero/JIT but include later refreshes; a median can conceal expensive refresh frames. First-frame, import/setup and total-worker times are retained separately. Equal B is not equal cost. The measured Pareto lists in analysis.json use mean steady time and all-frame aggregate channel NMSE among the evaluated non-FULL candidates, with strict dominance and no significance inference. Linear-axis standalone plots are p5-urban-multi-accuracy-cost.png, p5-controlled-multi-accuracy-cost.png and p5-heldout-urban-accuracy-cost.png. Tiny coefficient differences can change pilot dominance; do not treat those frontiers as robust scientific rankings.

## Repeats and FULL reference cost

| Workload | Method | Steady samples | Median ms | p95 ms | SD ms | Worker medians ms |
|---|---|---:|---:|---:|---:|---|
| p5-controlled-multi | full | 32 | 36.363 | 42.219 | 2.512 | 36.298, 36.363 |
| p5-controlled-multi | refit-k4 | 32 | 10.225 | 36.294 | 11.501 | 10.104, 10.290 |
| p5-controlled-multi | discover-b6 | 32 | 14.834 | 15.820 | 2.032 | 15.138, 14.701 |
| p5-controlled-multi | round-b6 | 32 | 16.115 | 27.209 | 5.893 | 16.466, 16.105 |
| p5-controlled-multi | adapt-b6 | 32 | 15.848 | 25.939 | 5.654 | 16.159, 15.790 |
| p5-urban-multi | full | 32 | 142.089 | 194.667 | 21.484 | 143.004, 136.468 |
| p5-urban-multi | refit-k4 | 32 | 24.427 | 190.844 | 65.903 | 24.427, 24.847 |
| p5-urban-multi | discover-b6 | 32 | 30.629 | 37.469 | 4.658 | 30.542, 30.918 |
| p5-urban-multi | round-b6 | 32 | 30.138 | 141.781 | 46.672 | 30.301, 29.611 |
| p5-urban-multi | adapt-b6 | 32 | 30.192 | 139.455 | 44.738 | 30.178, 30.192 |

Native Windows, Ryzen 7 5800H, RTX 3060 Laptop 6 GiB, existing pinned stack. Methods alternated forward/reverse order. Development editing and CPU checks occurred during parts of this pilot; it is not an isolated thermal/CPU-contention benchmark. No browser or other GPU job overlapped the primary matrix. Frame samples are temporally dependent, with only two workers for repeated cells; no statistical speedup confidence interval is claimed.

## Controlled behavior, fairness and held-out evidence

All default ADAPT controlled cases have recall 1 relative to FULL and no additional paths. Finite reflection entry is discovered at reference frame 7 with zero recorded-frame delay; obstruction restoration at frame 11 is independently recovered. Heterogeneous controlled births at frames 3 and 7 are recovered immediately. Alternating motion repeatedly crosses the finite boundary without accepting stale paths. Original grazing case uses 17 FULL calls and zero search/reuse; zero error there measures solver reproducibility, not independently validated grazing coefficients.

Urban development B=6 allocates 54/21/15 reflection attempts to fast/slow/stationary receivers over 15 searched frames. Default maximum observed service age is two because the age-refresh frame interrupts search. B=1 tests explicitly report insufficient minima and rotate service; CPU tests verify a three-frame bound for continuously eligible receivers with three receivers and B=1. No sufficient-budget minimum-service violations or maximum-allocation violations occurred. Age may reach 16 for receivers with no reflection candidates or all-FULL grazing, so raw maximum age is not by itself a starvation metric. Every selected deferred identity is reconstructed at the current endpoints; real and synthetic correctness tests check this.

Urban development ADAPT B=6 has an apparent birth at frame 11 recovered by FULL at frame 12 (one-frame delay), and the frame-14 episode is unrecovered within its episode. Held-out urban has two unrecovered reference episodes under B=6. Default controlled held-out obstruction recovers both frame-9 and frame-15 LOS restorations immediately. Held-out uses new trajectories/timing/seed (19) on the existing geography, not a new city. The policy and split were frozen before these runs; primary algorithm source hashes still match the frozen plan.

## Risk association and ablations

| Workload | Variant | Channel NMSE | Mean steady ms | FULL calls |
|---|---|---:|---:|---:|
| p5-controlled-multi | adapt-identity | 2.57167e-10 | 16.382 | 2 |
| p5-controlled-multi | adapt-no-quality | 2.57167e-10 | 16.711 | 2 |
| p5-controlled-multi | adapt-no-age | 2.57167e-10 | 16.296 | 2 |
| p5-controlled-multi | adapt-uniform | 2.19075e-10 | 21.806 | 5 |
| p5-urban-multi | adapt-uniform | 0.000450252 | 70.608 | 5 |
| p5-urban-multi | adapt-no-age | 0.000600188 | 40.213 | 2 |
| p5-urban-multi | adapt-no-quality | 0.000600188 | 40.375 | 2 |
| p5-urban-multi | adapt-identity | 0.000600188 | 42.102 | 2 |

Uniform risk is identically one and also drives sustained-risk refresh: five FULL calls, so this ablation changes both allocation and quality-refresh behavior. No-age zeros age/refresh-age feature weights while retaining compulsory fair minimum service. No-quality disables sustained-risk refresh but retains maximum-age 12; defaults never reached the 0.65 sustained threshold, so that ablation has the same refresh pattern. Fixed identity ordering replaces length ranking, retaining current-state validation. None disables mandatory physics guards.

Pearson association of current score with next-frame per-link channel NMSE is 0.00390 on development urban and 0.20041 on held-out urban (42 defined link-frame pairs each). These small dependent samples and refresh confounding provide weak evidence for prediction, not calibration. Same-frame postallocation and next-frame associations, constant/empty null reasons, all per-link power errors and missed energy are retained. Do not feed these errors back into scheduling.

## Actual adaptive overhead and CPU bottlenecks

Urban ADAPT B=6 repeat 0 steady component medians (includes zero for stages not executed):

| Component | Median ms |
|---|---:|
| authoritative_state | 7.1011 |
| geometry_reconstruction | 1.0505 |
| visibility_validation | 3.8965 |
| coefficient_calculation | 1.4833 |
| scheduler_candidate_filtering | 1.2028 |
| risk_feature_extraction | 0.4719 |
| risk_score_computation | 0.1716 |
| scheduler_candidate_ranking | 0.3027 |
| receiver_prioritization_and_allocation | 0.0211 |
| search_state_maintenance | 0.0131 |
| candidate_reconstruction_and_finite_face | 1.3099 |
| candidate_visibility | 3.0092 |
| candidate_coefficients | 0.2004 |
| scheduler_history_update | 0.0146 |
| discovery_total_including_cache_insertion | 7.8168 |
| serialization_and_atomic_frame_write | 2.1249 |
| metadata_index_commit | 3.7245 |
| frame_end_to_end | 30.1779 |

These medians are not additive. Risk extraction/scoring together are about 0.644 ms by sum of component medians; ranking/allocation/continuation are smaller. Scheduler catalogue preparation is about 1.203 ms. Large all-frame means reflect FULL refresh cost rather than just risk computation. Profile evidence: profile-20261206T192329Z/worker.pstats and profile.txt, an independent 17-frame leased ADAPT recording (not pooled into latency). cProfile reports 15 scheduled searches ~0.179 s cumulative, visibility validation ~0.179 s across cached and search rays, triangle_hit ~0.127 s, reconstruct ~0.051 s, finite-face locate ~0.032 s, features ~0.012 s and score ~0.004 s. Costs overlap and profiler overhead applies. Source hashing ~0.151 s and atomic metadata writes ~0.194 s across the worker are CPU/I/O costs, not CUDA candidates.

## Priority for a separately authorized CUDA milestone

1. Batch current-state segment/AABB/triangle visibility, preserving endpoint exclusions and uncertainty; benchmark CPU vectorization first and include upload/launch/synchronization costs.
2. Batch image-point reconstruction and finite-face membership with the exact float64 reference/guard semantics; retain difficult boundary/grazing test cases.
3. Consider catalogue filtering only for larger measured batches; the present three-receiver cost is small.
4. Keep deterministic allocation, score calculation and small coefficient batches on CPU unless end-to-end measurements justify offload. Reduce repeated hashing/metadata overhead separately with immutable-input evidence, never by weakening record integrity.

No custom incremental CUDA kernels, new physics or scene expansion were implemented.
