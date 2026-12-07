# Phase 4 measurements

Primary evidence: [matrix](validation-20261206T181430Z/validation.json), [derived analysis](validation-20261206T181430Z/analysis.json), per-run comparison/event JSON beside them, and immutable `data/research-runs/p4-*-20261206T181430Z` recordings. **67 runs, 1,139 frames, 52 paired comparisons, 11 scenarios**. Each run has 17 frames at 0.25 s spacing, fixed seed/configuration and an active worker reference-recording guard. Raw requests, commands, exits, source hashes, timings and logs are retained. This is a finite-budget numerical pilot, not field validation or proof of complete multipath.

## Baseline and probes

[Fresh baseline reproduction](baseline-20261206T175955Z/baseline.json): 12 runs / 204 frames across planar motion, reflected obstruction, initially absent LOS and adverse urban reflections. No-refresh REFIT again misses 13 LOS path-frames and 6 reflected path-frames. Urban reflections again require 17 FULL solves and zero output reuse. The original Phase 3 data was not reused as algorithm input or overwritten.

[Independent physics](physics-20261206T180334Z/physics.json): 160 strict and 40 diagnostic reflection probes, 35 finite-slab and 24 free-space checks. The strict gates pass unchanged. The [132-case grazing sweep](GRAZING.md) characterizes failures and does not expand production support.

## Discovery and adverse cases

Counts below are missing **path-frames**, not unique events. Filtered DISCOVER has one initialization FULL call in each listed case. Zero-frame discovery delay means matched at the first corresponding recorded reference frame, not continuous-time physical birth detection.

| Scenario | REFIT off misses | Filtered DISCOVER misses | Independent event | Delay frames |
|---|---:|---:|---|---:|
| Receiver emerges past static wall | 4 | 0 | New LOS | 0 |
| Initially blocked LOS, vehicle leaves | 13 | 0 | New LOS | 0 |
| Vehicle blocks and restores LOS | 6 | 0 | Restored LOS | 0 |
| Reflection enters finite face | 10 | 0 | New reflection | 0 |
| Vehicle blocks and restores reflection | 5 | 0 | Restored reflection | 0 |
| Frozen held-out urban motion | 7 | 0 | New reflection | 0 |

Each event has reference-relative discovery precision and birth recall 1.0 in these no-refresh filtered runs. Cases without births/discoveries retain null ratios with reasons. There are **zero additional method paths** in the primary matrix, so there is no unmatched-discovery geometry to diagnose from this pilot. That observation must not become a rule declaring future unmatched paths invalid.

Reflection-entry budget 0 deliberately misses 10 path-frames and never recovers the observed episode; delay is null. Budgets 1 and 8 recover it with zero delay. REFIT K4 misses one frame on reflection entry and one on LOS restoration; DISCOVER K4 misses zero. On reflected restoration, a periodic FULL lands on the event and both K4 methods recover it; that FULL recovery is not counted as independent discovery. Seam traversal produces one physical reflection topology without duplicate paths. Two moving receivers are checked independently.

Exhaustive/filtered topology sets agree on all 17 frames of three repeats for each of reflection-entry and urban-development workloads (**102 frame pairs**), supplemented by randomized scalar/exhaustive CPU tests. On urban development, 1,219 static surfaces per frame reduce to 23 reconstruction attempts; across 16 searched frames, 19,504 considered, 19,136 safely filtered, 368 reflection attempts. The held-out trajectory has 359 attempts across 16 frames and one independent birth. The held-out route was frozen before the matrix and shares the same geography; it is not a held-out-city result.

Urban-development budgets 0/1/8 all match the observed active FULL paths because those paths were already cached or disappeared. All are explicitly truncated. This is not evidence that low budgets would recover future urban births. The original grazing urban case remains adverse: **17 FULL calls, zero reuse**, for both REFIT and DISCOVER; candidate search is skipped after the cached uncertainty triggers FULL.

| Filtered DISCOVER, repeat 0 | Matched coefficient NMSE | All-path channel NMSE | Maximum reflection-point discrepancy |
|---|---:|---:|---:|
| Finite reflection entry | 3.91324e-10 | 3.57069e-10 | 0.05150 mm |
| Reflected restoration | 1.22282e-9 | 1.22283e-9 | 0.02646 mm |
| Urban LOS | 1.01680e-7 | 1.01681e-7 | N/A: LOS |
| Urban development | 9.22399e-10 | 9.68538e-10 | 0.14050 mm |
| Urban held-out | 5.14208e-9 | 5.08515e-9 | 0.13125 mm |

All these runs have zero missing/additional paths; raw per-link coherent/incoherent power, delay and unmatched-energy metrics are retained. Maximum held-out matched delay difference is 6.58807e-14 s. The all-FULL grazing case's zero paired error measures solver reproducibility, **not successful independent grazing reuse**. See [metric definitions](METRICS.md) for matching and undefined-value rules.

## Repeated elapsed times

Ryzen 7 5800H, RTX 3060 Laptop 6 GiB, native Windows, pinned Sionna RT 2.2.1/Mitsuba 3.9.1/Dr.Jit 1.5.0. Each worker owns the existing lease. Main methods alternate forward/reversed order, with three workers per method on two workloads. Frame zero and process/scene initialization are excluded below; 16 subsequent frames per worker give 48 correlated samples. No browser GPU job overlapped this matrix. No thermal/power isolation or publication-scale confidence interval is claimed.

| Workload | Method | Median ms | p95 ms | IQR ms |
|---|---|---:|---:|---:|
| Reflection entry | FULL | 35.719 | 104.302 | 3.232 |
| Reflection entry | REFIT off | 6.874 | 9.234 | 0.545 |
| Reflection entry | DISCOVER exhaustive | 11.199 | 12.413 | 4.062 |
| Reflection entry | DISCOVER filtered | 11.630 | 12.741 | 4.898 |
| Urban development | FULL | 180.568 | 248.561 | 23.898 |
| Urban development | REFIT off | 24.290 | 28.626 | 2.633 |
| Urban development | DISCOVER exhaustive | 310.679 | 348.123 | 17.455 |
| Urban development | DISCOVER filtered | 44.414 | 48.386 | 3.635 |

REFIT's reflection-entry latency accompanies ten missed path-frames. Exhaustive urban discovery is slower than FULL. Filtering helps this urban workload but does not help the one-surface case. The ratio of pooled urban FULL/filtered medians is about 4.07; this describes these samples, not a general or publication-ready speedup. Filtered urban per-worker medians are 44.823/43.833/44.627 ms. Full per-worker distributions, min/max and first-frame/worker totals are retained in analysis JSON.

Single-run adverse urban grazing medians: FULL 176.549 ms, REFIT 188.230 ms, DISCOVER 178.535 ms. Held-out urban: FULL 183.184 ms, REFIT 25.103 ms (seven misses), DISCOVER 46.819 ms (zero misses). Bounded urban medians at budgets 0/1/8 are 19.859/22.747/29.709 ms; do not compare their untested future birth coverage as equivalent to unbounded search.

## Cost breakdown and future acceleration

Filtered urban setup per worker: catalogue 8.46–12.26 ms; static visibility arrays 5.56–6.41 ms; total CPU engine/surface initialization 211.89–219.80 ms (contains those subscopes); Sionna scene initialization 1.051–1.062 s; GPU-package imports 2.324–2.576 s. First frame median 585.749 ms and complete worker totals 5.048/5.296/5.322 s are separate from the steady table.

| Filtered urban component, 48 steady frames | Median ms | p95 ms |
|---|---:|---:|
| Authoritative state | 8.626 | 9.796 |
| Cached geometry reconstruction | 0.460 | 0.818 |
| Cached visibility | 1.630 | 3.035 |
| Candidate enumeration | 0.024 | 0.049 |
| Candidate filter | 0.354 | 0.437 |
| Candidate ordering | 0.018 | 0.022 |
| Candidate reconstruction + finite membership | 7.013 | 7.846 |
| Candidate visibility | 15.697 | 17.330 |
| Candidate coefficients | 0.487 | 0.991 |
| Candidate deduplication | 0.093 | 0.126 |
| Discovery total including insertion (contains candidate rows) | 25.054 | 27.781 |
| History maintenance | 0.033 | 0.049 |
| Serialization + immutable frame write | 2.579 | 3.030 |
| Metadata commit | 3.963 | 4.771 |
| End-to-end (contains preceding work) | 44.414 | 48.386 |

Disjoint-stage medians do not sum to the median total. Native FULL solve/extraction, discarded-work and refresh costs are recorded in each raw run, including K4/grazing cases; zero in the no-refresh steady case above means the stage did not execute. There is no custom kernel timing claim.

The initial [REFIT profile](p3-urban-reflections-baseline-profile.txt) identified repeated static visibility-array construction as a large avoidable CPU cost; DISCOVER caches those arrays. A separate 48-search [candidate cProfile](validation-20261206T181430Z/candidate-profile.txt) reports about 2.09 s search cumulative, 1.25 s visibility, 0.53 s reconstruction, 0.36 s finite-face location. These nested costs are **not additive**, and profiler overhead differs from recorded production timings. Triangle tests, small NumPy cross-product calls and finite-triangle least-squares checks dominate.

Recommended future work: batch segment/AABB/triangle visibility and image/finite-face checks, then benchmark CPU vectorization against a CUDA implementation including transfers, launch, setup and small-batch costs. Preserve uncertainty and endpoint rules exactly. Coefficients, ranking and deduplication are smaller costs here; forcing CUDA into them is not supported by this evidence. No custom incremental CUDA was implemented.

## Failures retained

The first matrix attempt (`validation-20261206T181213Z`) completed eight scientific recordings, then failed in postprocessing when periodic FULL frames lacked candidate-stage timing keys. The summary now supplies zero only for known stages not executed; the fresh 67-run matrix passed. Earlier grazing-probe failures are explained in [GRAZING.md](GRAZING.md). Browser failures and their fixes are documented in the milestone report; none of those measurements are pooled into the numerical pilot. Derived analysis is regenerable; raw frames and measured run indexes are immutable.
