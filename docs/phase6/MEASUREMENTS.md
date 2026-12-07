# Phase 6 measured results

All values below come from local recorded execution. This is a numerical/performance pilot, not physical-world validation, publication-scale evaluation or a novelty claim. No dependencies were upgraded. Browser QA was excluded from the main matrix, but development, software tests and offline analysis overlapped some cells. Thermal/power state and CPU load were not experimentally isolated; small ratios should not be treated as significant improvements.

## Evidence and comparison scope

| Evidence | Work executed |
|---|---|
| `smoke-20261206T195113Z` | Fresh Phase 5 controlled/urban ADAPT reproduction before custom implementation: 2 recordings / 34 frames |
| `kernels-20261206T195543Z` | Initial CUDA numerical smoke sweep |
| `kernels-20261206T195849Z` | 56 workload/block cells, 7 measured repeats and 2 warm-ups per cell; real 2,510-triangle urban geometry and explicitly synthetic 129-triangle geometry |
| `pipeline-smoke-20261206T195654Z` | 4 recordings; 34 matched CPU/CUDA frames, no categorical/numerical differences |
| `pipeline-20261206T200048Z` | 98 recordings / 1,666 frames; 40 matched CPU/CUDA pairs / 680 frames; 8 original/vectorized CPU pairs / 136 frames |
| `pipeline-20261206T201329Z` | Stationary and moving free space: 18 recordings / 306 frames; 8 matched pairs / 136 frames |
| `profiles-20261206T201239Z` | Current scalar reference, filtered DISCOVER, 1/3/8 receiver urban profiles |
| `reliability-20261206T201042Z` | 3 repetitions of 265 edge/random segments against 260 synthetic triangles; every one of 5,975 scalar-positive pairs preserved each time; strict/fallback/capacity/unavailable-device injection; real pause/resume/cancel/restart |
| `restart-20261206T201535Z` | Owned CUDA process termination, supervisor recovery of checksummed partial frames, successful fresh CUDA worker |

Main and free-space matrices yield **816 same-method CPU/CUDA frame pairs with zero differences** in active paths, reflection geometry, delays, complex coefficients, link summaries, cache/accounting, discovery diagnostics/provenance, scheduler allocations and FULL decisions. Source run IDs and measured times are deliberately excluded from semantic equality; physical/method/state hashes must agree. The 136 original/vectorized CPU frame pairs also agree. FULL remains a separate Sionna numerical reference. Independent CPU/EM tolerances were not weakened.

The main matrix includes FULL, REFIT K4, DISCOVER bounded B6, ROUND_ROBIN B6 and frozen ADAPT B6. Controlled stationary reflection, finite-face entry, moving obstruction, heterogeneous receivers, actual urban development, designated held-out obstruction/urban routes and adverse grazing are retained. Two workers per primary method/backend cover controlled and urban multi-receiver workloads, with reversed backend order on alternating scenarios/repeats. New free-space runs supplement these cases. Free-space and all-FULL grazing may execute zero custom visibility pairs; their timing ratios are not labeled custom CUDA speedup.

## Profiling and kernel selection

Phase 5's actual leased cProfile showed 0.179 s in visibility, 0.127 s in triangle tests, 0.051 s in reconstruction and 0.037 s in coefficients across a 17-frame urban ADAPT run. Scheduler feature/score functions were about 0.012/0.004 s. Hashing (0.151 s) and metadata writes were material. These are nested profile scopes, not additive costs.

Fresh 17-frame filtered DISCOVER profiles confirm scaling:

| Receivers | Engine cumulative s | Visibility cumulative s | Triangle tests cumulative s | Reconstruction cumulative s |
|---:|---:|---:|---:|---:|
| 1 | 1.099 | 0.329 | 0.256 | 0.125 |
| 3 | 2.054 | 0.903 | 0.718 | 0.328 |
| 8 | 4.969 | 2.456 | 1.958 | 0.887 |

At eight receivers, scalar triangle-test self time is 0.168 s versus 1.958 s cumulative; small NumPy cross/axis operations account for much of the difference. Finite-face location is 0.575 s inside reconstruction. Import/JIT/FULL initialization is significant and is reported separately. `profiles-*/summary.json` records self/cumulative timings and call counts; frame records retain enumeration/filtering/ranking, finite membership, visibility, coefficients, cache/dedup, FULL and persistence timing scopes.

Priority decisions:

1. **Visibility implemented:** largest repeated numerical cost; independent segment/triangle pairs, moderate branch divergence, persistent static inputs, byte flags, low semantic risk when exact reference resolution is retained.
2. **Reflection reconstruction/finite membership retained on CPU:** meaningful next target, but the present B6 production pipeline attempts few reflections and finite-boundary/connected-face handling still needs conservative CPU resolution. The first integrated CUDA stage already shows limited end-to-end gains. A second dispatch plus scalar finite-face resolution is not assumed beneficial; batching accepted geometry across the pipeline should precede a new kernel. No CUDA reflection implementation is claimed.
3. **Candidate filtering retained on vectorized NumPy:** Phase 5 urban filtering/queue preparation and ranking are roughly 1.2/0.3 ms per frame; filter-only cost is smaller. This is substantially less than visibility and interacts with deterministic receiver scheduling. No heuristic pruning or changed budgets were introduced.
4. **Coefficients, distance/delay and risk/scheduling retained:** few accepted paths, independently validated complex physics and small scheduling costs. Porting these individually would add launch/transfer boundaries without demonstrated complete-pipeline benefit.
5. **Compaction/BVH deferred:** initial implementation transfers one byte/pair and applies exact canonical host resolution. Spatial-index and device compaction alternatives remain unverified; the measured transfer/resolution costs identify them as future work, not completed optimizations. No redundant demonstration kernel is counted as the Phase 6 contribution.

## CUDA microbenchmarks

RTX 3060 Laptop, float64, NVRTC C++17, no fast math, `--fmad=false`. Block sizes 64/128/256/512 were measured; 128 remains a reasonable small-batch default, not an optimal universal configuration. Each launch uses a grid-stride loop and at most 65,535 blocks. Raw samples include allocation, completed CUDA-event H2D/kernel/D2H timings and completed operation wall time. Compilation-or-cache load and CUDA context initialization are separate. The compiler cache was not deliberately cleared, so cache-load measurements are not claimed as fresh compilation times.

Real urban geometry, 128-thread medians:

| Segments | Pair work items | Vectorized CPU predicates ms | CUDA complete predicates ms | Kernel event ms | H2D+D2H ms |
|---:|---:|---:|---:|---:|---:|
| 1 | 2,510 | 0.247 | 0.178 | 0.042 | 0.084 |
| 8 | 20,080 | 1.586 | 0.260 | 0.086 | 0.095 |
| 32 | 80,320 | 5.769 | 0.511 | 0.213 | 0.147 |
| 128 | 321,280 | 22.857 | 4.340 | 3.196 | 0.849 |
| 257 | 645,070 | 43.118 | 7.892 | 6.363 | 1.119 |
| 512 | 1,285,120 | 100.128 | 14.896 | 12.631 | 1.747 |

Both predicate-stage columns exclude shared scalar obstruction/endpoint resolution. They must not be presented as full simulation speedups. Empty batches are exercised but have no useful-computation speedup ratio. Synthetic geometry figures are labeled computational fixtures. Larger float64 pair populations show increasing kernel cost; no unmeasured float32 throughput benefit is claimed. Block-size order and CPU/GPU microbenchmark order were fixed; seven repetitions are descriptive, not randomized confidence intervals.

## Complete pipeline and negative findings

Complete frame means include the first FULL and every subsequent refresh, scheduling, reconstruction, coefficient work, serialization and the first metadata commit. Worker process wall duration and initialization are also exported. Urban development, repeat 0:

| Method | Original scalar CPU ms | Vectorized CPU ms | CUDA hybrid ms | Vectorized CPU/CUDA ratio |
|---|---:|---:|---:|---:|
| REFIT K4 | 116.619 | 93.574 | 104.248 | 0.898× |
| DISCOVER B6 | 61.166 | 62.193 | 58.843 | 1.057× |
| ROUND_ROBIN B6 | 72.388 | 73.728 | 69.431 | 1.062× |
| ADAPT B6 | 70.962 | 81.411 | 70.466 | 1.155× |

Repeat 1 ADAPT: 72.108 ms vectorized CPU versus 68.773 ms CUDA (1.048×). ROUND_ROBIN repeat 1 is slower on CUDA (72.365 versus 73.943 ms; 0.979×). Held-out urban ROUND_ROBIN is also slower (81.339 versus 90.589 ms; 0.898×). Thus microbenchmark throughput gains do not imply a consistent application speedup. The original CPU reference is competitive: ADAPT repeat-0 CUDA is only about 1.007× its scalar CPU mean. Calling the vectorized implementation “optimized” does not mean it wins every small workload; all original timings remain visible.

Urban ADAPT repeat-0 per-frame mean custom kernel time is 0.848 ms, transfers 1.765 ms; CPU reference resolution and other research/persistence work remain outside those subscopes. Static-plus-buffer live custom memory is about 185,836 bytes (0.177 MiB) for the actual urban pipeline, additional to Sionna allocations. The microbenchmark's largest urban buffer representation is about 1.42 MiB. The private pool and device-wide telemetry are distinct; they are not interchangeable process peak memory measurements.

The B6 scientific negative result is unchanged: ADAPT misses four reference path-frames versus ROUND_ROBIN's one on both development and held-out urban routes. Held-out channel NMSE remains 9.412612982e-5 versus 2.355875509e-5, identically on CPU and CUDA. Grazing still triggers 17 FULL solves and no independent custom visibility work. Geometry/visibility acceleration does not fix a method's missed births or supported-model limits.

No AUTO threshold is justified: at the predicate level CUDA helped the measured nonempty urban batches, but complete-pipeline ratios vary by method, fallback frequency, setup and CPU resolution costs. CPU remains the UI default; explicit CUDA strict mode is available. Further batched resolution and fair isolated repeated experiments are more useful than claiming a universal crossover.

JSON summaries, complete per-frame comparisons, `frame-times.csv`, original CPU equivalence and standalone plots are alongside each matrix. Plots include CPU/CUDA operation time, speedup, transfer/kernel components, buffer memory, numerical discrepancies, complete frame distributions, accuracy-cost, FULL impact and measured runtime stages. Zero-error plots mean agreement in the tested domain, not proof for all floating-point inputs or physical-world accuracy.
