# Phase 9 milestone report — final

Phase 9 (frozen experimental evaluation) is **complete**. Phase 10 has not started and requires new authorization.

Codex executed Phase 9 until a usage-limit interruption. Claude Code took over from the verified handover state on 2026-12-07 at 16:05 IST (10:35 UTC) and completed it without rerunning or altering any trial.

**Evidence sources:**

- Numbers come from `RESULTS.md`, the tables in `tables/final-20261207T1140Z` and the checksum-bound analysis `processed/matrix-20261207T105135Z/results.json`, sha256 `ca3e10a7…`.
- FULL is a finite-budget numerical reference, not field truth.
- Statistical units are run-level realizations.

## 1. State at handover

At the 16:01 IST check, 411 of 418 v2 trials were sealed, t0410 was running and 6 held-out trials were waiting. The HOLD-4, coverage, kernel, auxiliary-analysis and postprocess queues were armed and waiting on their predecessors. Frozen plan and fingerprints matched source.

Before any change I made two records:

- checkpoint `backups/claude-handover-phase9-20261207T1045Z` (398 files, verified);
- stat snapshot `handover-evidence-snapshot.json`, taken at about 10:39:50 UTC, while t0413 was running.

Full detail is in `HANDOVER_STATUS.md`.

## 2. Original processes

All Codex-launched processes were still alive:

- the runner (PID 4048) with its leased worker;
- the HOLD, coverage and kernel queues;
- the auxiliary analysis and the postprocessor;
- the readonly server on 8017 and the preview on 4173.

None was terminated. Each queue finished by itself. I later replaced the 8017 readonly server with my own instance; the 4173 preview (PID 14228) is still the original.

## 3–7. Execution counts

| Item | Result |
|---|---|
| Primary experiment (p9-final-v2) | **418/418** sealed and verified |
| Completed, verified frames | **9,026** |
| Failed / partial / retried in v2 | 0 / 0 / 0 (all attempts `-a001`) |
| Excluded | v1: 11 completed + 1 cancelled (timing instrumentation); pilot: 9/9, planning only |
| HOLD-4 | **10/10** (170 frames) |
| Native coverage | **27/27** |

## 8. Kernel benchmark

Attempt a001 failed in 0.08 s with a SyntaxError caused by a mis-encoded BOM. No measurement was taken, and its evidence is preserved. a002 completed at 16:33:38 IST and is the measurement: `kernels-20261207T110333Z`.

## 9–11. CPU/CUDA equivalence

- 80 matched runs covering 1,640 matched frames.
- **0 scientific-output mismatches**: paths, coefficients, links, audits, diagnostics, accounting, discovery and scheduler decisions.
- 1,495 frames had custom-kernel work; there were 0 zero-work pairs.
- The microbenchmark found 0 categorical mismatches.

## 12. Static stability (E01)

REFIT on unchanged geometry:

- NMSE ≤ 5.5e-9;
- 0 missing and 0 additional paths;
- reflection-point error ≤ 63 µm, inside the 1 mm gate.

## 13. Electromagnetic accuracy (E02)

Paired DISTANCE/REFIT NMSE geometric mean:

| Family | Ratio [bootstrap 95%] | n |
|---|---|---:|
| Planar reflection | 8.14e4 [5.47e4, 1.31e5] | 5 |
| B1 urban | 2.90e5 [2.67e5, 3.19e5] | 5 |
| Free space, LOS only | 0.93, no difference | 1 |

DISTANCE's power error is 0.12–0.18 dB, against ≤ 2.3e-5 dB for REFIT.

## 14. Path discovery (E03/E04)

- REFIT missed every restoration and birth:
  - obstruction-0: 35 missing path-frames;
  - obstruction-1: 36;
  - discovery-0: 42;
  - heldout-1: 125 (NMSE 0.86).
- DISCOVER recovered 5/5 episodes per family with 0-frame delay.
- Bounded b1 used 42 attempts against 80 exhaustive, with identical outputs (discovery-0 only).
- In heldout-2 (urban), DISCOVER-b6 left 4 missing path-frames.
- discovery-1/2 had no events, so they provide no evidence.

## 15. Adaptive vs fixed scheduling (E05)

Missing path-frames, ADAPT vs ROUND_ROBIN:

| Case | ADAPT | RR | Notes |
|---|---:|---:|---|
| Urban B6 | **14** | **6** | ADAPT worse in 2 pairs, tied in 3; NMSE ratio 12.3 [1, 918]. **Negative result preserved.** |
| Urban B24 | 2 | 6 | ratio 0.019 |
| Urban B1, planar | tie | tie | |
| heldout-2 B6 | 2 | 6 | |
| Phase 5 historical reproductions | 4 | 1 | reproduced twice |

**Neither method dominates.**

## 16. GPU kernel performance

Median call wall time against optimized CPU, transfers included:

| Scene | 1 segment | 8 segments | 32 segments |
|---|---:|---:|---:|
| B1 | 1.35× | 6.56× | 13.1× |
| B2 | 3.19× | 5.14× | 7.47× |

One-time costs are excluded: CUDA context 2.49 s and NVRTC 0.29 s.

## 17. End-to-end performance

Complete-process CPU/CUDA geometric means range from 0.83 to 1.03 across 20 cells, and CUDA was slower in most of them. **No end-to-end CUDA speedup.**

Incremental methods vs FULL (complete-process ratios):

- B1 urban without grazing fallback: 1.1–1.9;
- controlled families: ~0.9–1.2;
- all-FULL workloads: 0.85–1.08.

## 18. Receiver scalability

Every B2 workload with more than one receiver (r4–r64) fell back to FULL on every frame. The cause was the preserved cos(incidence) ≥ 0.2 grazing guard (`near_grazing_outside_verified_reuse_domain`).

- Process time stayed within 44–52 s from 4 to 64 receivers.
- Only r1 reused paths: 39.8 s against 55.9 s for FULL (n=1).
- The 64-receiver cap is an application limit, not a measured hardware maximum.

## 19. Scene scalability

With matched trajectories, B1 took 7.1–8.0 s and B2 took 50.8–54.9 s. The comparison is confounded by geometry, candidates and initialization, so it does not isolate triangle count.

## 20. CPU/GPU crossover

No validated rule. Figure 19 shows only observed points, and AUTO remains unavailable.

## 21. Initialization and fallback bottlenecks

- B2 spends ~32–43 s of a ~40–56 s process outside frame scopes (imports, Sionna/Mitsuba initialization, scene load).
- Steady FULL-fallback frames take 2.0–3.8 s.
- Grazing-guard FULL fallback dominates all B2 multi-receiver cells (T18).

## 22. Memory

Device-wide sampled GPU memory rose from 221 MB (1 receiver) to 387 MB (64 receivers). These are not isolated peaks.

## 23. Ablations (E09)

ADAPT-no-age-b6 and ADAPT-no-quality-b6 produced outputs identical to ADAPT-b6. Neither component changed any decision in the tested cases.

## 24. Held-out results (E10)

| Family | Result |
|---|---|
| heldout-0 | all methods have 0 missing paths |
| heldout-1 | REFIT 125 missing; the others 0 |
| heldout-2 | ADAPT 2, DISCOVER 4, RR 6, REFIT 6 missing |
| heldout-3 | FULL on every frame |

These runs change movement on existing geography. They are not held-out-city generalization.

## 25. Statistical findings

- Paired geometric-mean ratios with bootstrap seed 901 and 4,000 resamples, for n ≥ 5 only.
- Intervals are exploratory, not significance tests.
- Many cells have n=1.
- Frames are never treated as samples.

## 26. Accuracy-cost Pareto

Analysis: `processed/pareto-20261207T115713Z/pareto.json`, 80 within-realization nondominated sets.

- FULL membership (64/80) is trivial because its error is 0.
- Non-reference membership fractions:
  - DISTANCE 0.73;
  - DISCOVER-filtered 0.70;
  - REFIT 0.55;
  - RR-b6 and DISCOVER-b6 0.44;
  - ADAPT-b6 0.40;
  - CUDA variants ≤ 0.12.
- Membership is descriptive only, given timing noise.

## 27. Native coverage

- 27/27 completed. These are noncoherent matched-receiver cell averages, not point links and not custom-CUDA accelerated.
- Convergence, as relative squared difference against 1 M samples:
  - B1: 3.0e-4 at 100k and 3.0e-5 at 500k;
  - B2: 1.7e-3 at 100k and 2.7e-4 at 500k.
- On B2 the solver takes 0.45–0.71 s and setup 25–33 s.
- The solver-seed effect is ~1e-14, so seeds are timing repeats only.

## 28. Research claims

The full register is in `CLAIMS_REGISTER.md` (C1–C20).

| Status | Claims |
|---|---|
| Supported | C1, C2, C3 (reflected paths), C9, C10 (microbenchmark only), C15 (numerical) |
| Conditional | C5 (urban), C6 (one family), C13 |
| Contradicted | C4 (by design), C14 (HOLD-4) |
| Not supported | C7 (ADAPT > RR), C8, C11 (end-to-end CUDA), C12 (B2 incremental scaling), C16, C20 |
| Not evaluated | C17 (unseen cities), C18 (physical accuracy), C19 (novelty) |

## 29. Final figures and tables

- `publication/p9-final-v2.json`: 32 figures and 20 tables, bound to analysis sha256 `ca3e10a7…`.
- Figures are in:
  - `figures/context-v2`;
  - `figures/focused-final-20261207T1112Z`;
  - `figures/performance-final-20261207T1113Z`;
  - `figures/final-20261207T1140Z`.
- Tables: `tables/final-20261207T1140Z` (T00–T19, in MD, CSV and LaTeX).
- Superseded sets are preserved and listed in `INVENTORY.md`.

## 30. Frontend

The results workspace is complete. It shows:

- plan selection and actual progress;
- results filters with paired charts;
- the recorded 3D trial view;
- a read-only "Final figures and tables" view, served by GET-only publication endpoints;
- dynamic recording library paging, which fixed the regression where more than 30 recordings were unreachable.

The frontend was not redesigned.

## 31. Tests

| Command | Result |
|---|---|
| `.venv\Scripts\python.exe scripts/verify.py` | `verification-20261207T115402Z`: ruff, 195 pytest, pip check, typecheck, eslint, 44 vitest and build all pass. Earlier failed and partial runs (111748Z, 111904Z, 112122Z) are preserved. |
| Full Playwright suite | Attempt 1: 30/32. Fixed workspace mojibake and dynamic recording paging. Attempt 2: **32/32** (`regression/final/browser-all-tests-attempt2.json`). |
| Experiment spec after the eager-image fix | 4/4 (`regression/final/browser-experiments-final-screenshots.json`) |
| `.venv\Scripts\python.exe scripts/phase9_inventory.py` | Pass. See section 33 and `logs/inventory-run-2.log`. |

## 32. Screenshots

- `screenshots/final/` holds 18 real Playwright captures; see `SCREENSHOTS.md`.
- Interim Codex captures in `screenshots/` are preserved.
- Browser FPS is rendering only.

## 33. Preservation

The audit wrote `preservation-verification.json`. All of the following verified unchanged:

- the pre-Phase-9 checkpoint (354 files);
- the handover checkpoint (398 files);
- the historical subset (12,583 files);
- the pre-phase inventory (63,187 files).

Of the 11,671 handover evidence files, none is missing and none was altered without a recorded justification. Thirteen files changed after the handover snapshot, each listed in `handover_evidence_explained`:

- twelve Phase 9 docs that were intentionally rewritten; their interim copies are in the verified checkpoint;
- `t0413-a001/run.json`, which the runner finalized after the snapshot and which verifies against its seal.

## 34. Changed and created files

The list is in `INVENTORY.md`, with hashes in `source-inventory.json`.

- No file in `SCIENTIFIC_FILES` or `src/wave_twin/gpu/**` changed after handover. Current source still equals the implementation fingerprint in `data/experiments/p9-final-v2/plan.json`.
- `scripts/phase9_kernels.py` differs from the handover copy only because the mis-encoded BOM was restored. It now matches the a002 plan's `script_sha256`.

## 35. Limitations and blockers

See `LIMITATIONS.md`. In summary:

- no field validation;
- n=5 or n=1 cells;
- non-isolated timing with disclosed overlaps;
- grazing guard: B2 multi-receiver workloads run FULL on every frame;
- no held-out city;
- no literature review.

There are no blockers.

## 36. Launch and reproduction

See `REPRODUCIBILITY.md`. To view the results:

```powershell
.venv\Scripts\python.exe scripts/phase8_readonly_server.py   # 8017, GET-only
# frontend/: npx vite preview --port 4173 ; open http://localhost:4173/?workspace=experiments
```

## 37. Phase 10 readiness

Phase 9 is complete and verified. The evidence is sealed, published and checksum-bound, there are no running workers and the tests are green.

Any Phase 10 must start from the documented limits:

- the grazing-guard domain boundary in urban and B2 multi-receiver workloads;
- process setup that dominates complete time;
- the absence of end-to-end CUDA benefit;
- mixed ADAPT outcomes.

Phase 10 requires explicit new authorization. Nothing has been started.
