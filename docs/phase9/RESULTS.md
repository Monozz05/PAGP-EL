# Phase 9 final results

**Sources (all checksum-bound):**

- Matrix analysis: `processed/matrix-20261207T105135Z/results.json`, sha256 `ca3e10a7…69da495a` (as published in `data/experiments/p9-final-v2/analysis-pointer.json`).
- Auxiliary analysis: `processed/auxiliary-20261207T110238Z/{hold,coverage}.json`.
- Kernel benchmark: `kernels-20261207T110333Z/results.json`, from attempt a002.
- Tables: `tables/final-20261207T1140Z` (T00–T19, in MD/CSV/LaTeX).
- Figures: listed in `publication/p9-final-v2.json`.

All comparisons are numerical agreement with a paired finite-budget FULL Sionna solve, not field validation. Statistical units are run-level realizations; frames are never treated as samples.

The interim snapshots `processed/interim-00{1..4}` remain immutable development evidence. Their counts (for example, 272 trials and 46 CPU/CUDA pairs in interim-004) are superseded by the totals below.

## Execution accounting (T00)

| Plan | Planned | Completed (sealed and verified) | Failed | Retried | Frames | Inference use |
|---|---:|---:|---:|---:|---:|---|
| p9-final-v2 | 418 | 418 | 0 | 0 | 9,026 | final |
| p9-final-v1 | 418 | 11 (+1 cancelled) | — | — | — | excluded: timing instrumentation |
| p9-timing-pilot-v1 | 9 | 9 | 0 | 0 | — | planning only |
| p9-hold-v1 (auxiliary) | 10 | 10 | 0 | 0 | 170 | separate channel-only baseline |
| p9-coverage-v1 (auxiliary) | 27 | 27 | 0 | 0 | — | separate capability study |
| kernel benchmark | 1 | a002 completed | a001 (failed before measurement, preserved) | 1 | — | microbenchmark only |

## E01 – static stability

- Setup: REFIT on unchanged geometry, 3 scenes, 17 frames each.
- Run channel NMSE: 6.6e-10 (planar reflection), 4.8e-9 (free space) and 5.5e-9 (B1 urban).
- Paths: 0 missing and 0 additional.
- Maximum reflection-point error: 63 µm, inside the unchanged 1 mm gate.

## E02 – EM coefficient accuracy: REFIT vs DISTANCE on identical supported paths

| Family | n | DISTANCE NMSE mean | REFIT NMSE mean | Paired DISTANCE/REFIT geometric mean [bootstrap 95%] |
|---|---:|---:|---:|---|
| planar reflection | 5 | 3.10e-4 | 4.03e-9 | 8.14e4 [5.47e4, 1.31e5] |
| B1 urban | 5 | 5.69e-3 | 1.96e-8 | 2.90e5 [2.67e5, 3.19e5] |
| free space (LOS only) | 1 | 2.60e-9 | 2.79e-9 | 0.93 (no CI, n=1) |

- Both methods share the same paths: recall and precision are 1 and there are 0 missing paths.
- The difference is in the coefficient model. DISTANCE's maximum power error is 0.12–0.18 dB; REFIT's is ≤ 2.3e-5 dB.
- In LOS-only free space the methods are numerically equivalent (the ratio is 0.93). REFIT is not better there.

## E03/E04 – obstruction restoration and newly available reflections (T09)

- REFIT, which by design does not search, misses every restoration and birth:
  - obstruction-0: 35 missing path-frames, NMSE 0.57;
  - obstruction-1: 36 missing, NMSE 0.63;
  - discovery-0: 42 missing, NMSE 0.056.
- DISCOVER (filtered, exhaustive or bounded b1) recovers all 5/5 episodes per family with 0 frames' delay. Its NMSE stays at 3–6e-9.
- Bounded DISCOVER-b1 used 42 reconstruction attempts against 80 for exhaustive on discovery-0, with identical outputs.
- discovery-1 and discovery-2 (n=1 each) had no reference events, so they provide no discovery evidence.

## E05 – ADAPT vs ROUND_ROBIN at equal reflection-attempt budget (T06–T08)

Missing reference path-frames, summed over 5 exact realizations:

| Family | Budget | ADAPT | RR | ADAPT worse / better / tie | Channel NMSE ratio ADAPT/RR [bootstrap] |
|---|---:|---:|---:|---|---|
| scheduling-0 (planar) | 1, 6, 24 | 0 | 0 | 0 / 0 / 5 each | 1 [1, 1] |
| scheduling-1 (B1 urban) | 1 | 15 | 15 | 0 / 0 / 5 | 1 [1, 1] |
| scheduling-1 | **6** | **14** | **6** | **2 / 0 / 3** | **12.3 [1, 918]** |
| scheduling-1 | 24 | 2 | 6 | 0 / 2 / 3 | 0.019 [3.4e-4, 1] |
| p5 historical reproductions (development) | 6 | 4 and 4 | 1 and 1 | — | 3.97 and 4.00 (n=1) |

- **The urban B6 negative result is preserved.** Frozen ADAPT missed more reference paths than round-robin. Both Phase 5 historical cases reproduce exactly (4 against 1).
- At B24, ADAPT missed fewer paths. At B1 the two methods tie.
- Neither method dominates. The intervals are exploratory at n=5. Complete-process time ratios ADAPT/RR are within 0.98–1.12.
- Ablations (E09): `ADAPT-no-age-b6` and `ADAPT-no-quality-b6` produce outputs identical to ADAPT-b6 (NMSE 4.90e-4 each). The age weight and discretionary quality refresh did not change any decision in these cases.
- Context on the same realizations (not equal-budget comparisons):
  - DISCOVER-b6: 0 missing and 1 FULL call.
  - REFIT: 35 missing.
  - HOLD-4: see the HOLD-4 section below.

## E10 – held-out movement on existing geography (T15)

These scenarios were frozen before inspection and nothing was retuned. They test movement on known geography, not an unseen city.

| Family (41 frames) | REFIT | DISCOVER-b6 | RR-b6 | ADAPT-b6 |
|---|---|---|---|---|
| heldout-0 (planar, 3 receivers) | 0 missing, NMSE 1.1e-9 | 0, 1.1e-9 | 0, 1.0e-9 | 0, 1.0e-9 |
| heldout-1 (obstruction) | **125 missing, NMSE 0.86** | 0, 4.8e-9 | 0, 4.3e-9 | 0, 4.3e-9 |
| heldout-2 (B1 urban, 3 receivers) | 6, 2.8e-5 | 4, 6.7e-6 | 6, 2.8e-5 | **2**, 2.0e-5 |
| heldout-3 (B2, 16 receivers) | — | — | — | 0 missing, but FULL on every frame |

- On heldout-2, ADAPT-b6 missed fewer paths than RR-b6: 2 against 6, better in 2 of 5 realizations. The channel NMSE ratio is 0.91 [0.65, 1.14].
- heldout-2 is the opposite direction from scheduling-1 B6. Both directions are reported; neither generalizes.
- heldout-3 shows no incremental behavior: all 205 frames per method fell back to FULL (see E07/E08).

## E06 – same-method CPU vs custom CUDA (T10)

- Equivalence:
  - 80 exact pairs covering 1,640 frames;
  - **0 pairs with any scientific-output mismatch** (paths, coefficients, links, audits, diagnostics, accounting, discovery and scheduler decisions);
  - 1,495 frames had custom-kernel work, and there were 0 zero-work pairs.
- Complete-process CPU/CUDA geometric means range from 0.83 to 1.03 across 20 cells. CUDA was slower in most cells. Examples:
  - scheduling-0 REFIT: 0.83 [0.80, 0.86];
  - heldout-0 ADAPT-b6: 0.83 [0.73, 0.96];
  - heldout-3 (16 receivers): 1.03 [1.00, 1.07].
- **No end-to-end CUDA speedup is supported.** The custom kernels accelerate only visibility predicates, and frame cost is dominated by FULL and process setup.

## Kernel microbenchmark (T12, figure 15)

Unchanged float64 segment/triangle predicates, block 128, 7 repetitions and 2 warm-ups. Results are the median CUDA call wall time (including transfers) compared with optimized CPU:

| Scene (triangles) | 1 segment | 8 segments | 32 segments |
|---|---:|---:|---:|
| B1 Indiranagar (2,510) | 1.35× | 6.56× | 13.1× (80,320 pairs) |
| B2 (41,406) | 3.19× | 5.14× | 7.47× (1.32 M pairs) |

- Zero-segment rows have no ratio: there was no custom work.
- There were 0 categorical mismatches.
- One-time costs are excluded from the rows: CUDA context 2.49 s and NVRTC 0.29 s.
- These are predicate microbenchmark ratios. They are not frame or application speedups.

## E07/E08 – scalability (T13, T14, T18)

- B2 workloads with more than one receiver all fell back to FULL on every frame:
  - p9-scale-r4…r64, geometry-b1/b2 (4 receivers) and heldout-3;
  - the recorded reason is `near_grazing_outside_verified_reuse_domain`, the preserved cos(incidence) ≥ 0.2 guard;
  - this is a domain-of-validity boundary of the method, not a solver failure.
- The scaling cells therefore mostly measure FULL cost. Only p9-scale-r1 used incremental reuse: 1 FULL call, process time 39.8 s against 55.9 s for FULL (n=1).
- Cost structure on B2:
  - the complete process takes ~40–56 s, of which ~32–43 s is outside the frame scopes (imports, initialization and scene load);
  - steady FULL-fallback frames take 2.0–3.8 s;
  - from 4 to 64 receivers, process time stays within 44–52 s.
- B1 vs B2 with matched central trajectories:
  - B1 takes 7.1–8.0 s and B2 takes 50.8–54.9 s;
  - the geometry, candidates and initialization all differ, so this does not isolate triangle count.
- Device-wide sampled GPU memory: 221 MB at 1 receiver and 387 MB at 64.
- The 64-receiver contract cap was respected. It is an application limit, not a measured hardware maximum.

## Accuracy-cost Pareto (figure 10; `processed/pareto-20261207T115713Z/pareto.json`)

This analysis computes empirical nondominated sets on complete-process time and run channel NMSE. Each set is taken within one exact realization and repeat, over 80 realizations with at least 3 methods; it says nothing about universal optimality.

**FULL membership is trivial.** FULL is the reference, so its error is exactly 0 and it is nondominated in 64 of 80 sets by definition. That says nothing about FULL's efficiency.

Membership fractions among non-reference methods:

- CPU methods: DISTANCE 0.73, DISCOVER-filtered 0.70, REFIT 0.55, RR-b6 0.44, DISCOVER-b6 0.44, ADAPT-b6 0.40.
- CUDA variants: almost never nondominated (ADAPT-b6/CUDA 0.12; REFIT, RR and DISCOVER/CUDA 0.00). This follows from their equal outputs and slightly higher process time.

Example, scheduling-1-0, all on CPU:

| Method | Process s | Channel NMSE |
|---|---:|---:|
| REFIT | 6.57 | 1.0e-3 |
| ADAPT-b1 | 6.68 | 1.7e-4 |
| DISCOVER-b6 | 7.20 | 2.1e-8 |
| FULL | 9.09 | 0 |

These four form the nondominated set. Cost differences between non-FULL methods are often within run-to-run timing noise on a non-isolated machine, so membership is descriptive only.

## HOLD-4 (auxiliary channel-only baseline; T16, figure S1)

HOLD-4 is evaluated against the same exact FULL pairs as the matrix, using 5 FULL calls per 17 frames. It produces no geometry or recall metrics.

| Realizations | HOLD-4 channel NMSE | HOLD-4 process s | Paired FULL process s |
|---|---|---|---|
| planar (5) | 0.24–2.02 | 4.6–5.4 | 4.0–4.7 |
| B1 urban (5) | 0.65–0.74 | 7.1–7.8 | 9.0–9.2 |

- Holding the channel produced large error: NMSE of order 1, against 1e-9 to 1e-3 for the path-producing methods.
- In the planar cases HOLD-4 was not faster than FULL.
- The HOLD-4 timings overlapped the offline matrix postprocessor and are disclosed as contended.

## Native coverage (auxiliary capability study; T17, T19, figures 26/27)

- 27 of 27 cases completed. These are native RadioMapSolver noncoherent matched-receiver cell averages. They are not incremental point links and are not accelerated by custom CUDA.
- Grids and outdoor cells:
  - B1: 40×40, 614 outdoor cells;
  - B2: 200×200, 15,822 cells;
  - B2 at 2 m: 500×500, 127,140 cells.
- Timing: B2 process time is 28–37 s, of which setup and initialization take 25–33 s and the solver 0.45–0.71 s.
- Convergence, as relative squared difference against 1 M samples:
  - B1: 3.0e-4 at 100k samples and 3.0e-5 at 500k;
  - B2: 1.7e-3 at 100k and 2.7e-4 at 500k.
  This is numerical convergence, not physical error.
- Solver seeds change the estimates by only ~1e-14 relative. The three seeds are therefore timing repeats, not independent sampling replicates.
- B2 has many zero estimates (607 positive of 15,822 cells at 100k samples). A zero estimate does not establish physical absence of signal.

## Timing validity

All timings are complete-process workstation observations. The disclosed overlaps are:

- v2 overlapped Codex development, CPU checks and a brief browser check;
- the offline matrix postprocessor (CPU) ran from 16:21:31 to 16:26:39 IST and overlapped:
  - all 10 HOLD-4 cases;
  - the first 16 coverage cases (all 11 B1 cases, the three B2 seed-12001 cases, and B2 seed-12002 at 100k and 500k samples);
- the remaining 11 coverage cases had no such overlap;
- kernel a002 (16:33:32–16:33:38 IST) started after the auxiliary analysis finished, with no other WAVE TWIN GPU work running.

No isolated-hardware or thermally controlled benchmark was performed. No speedup crossover or AUTO backend rule is inferred.
