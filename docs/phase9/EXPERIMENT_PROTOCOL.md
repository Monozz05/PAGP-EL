# Phase 9 experimental protocol

The frozen protocol text below was written before final execution and is unchanged. Deviations and execution notes recorded after execution are appended at the end.

The scientific implementation remains the accepted Phase 8 implementation. Frozen plans bind source/dependency fingerprints, full physical scenarios, solver settings, method/backend configurations, ordering seed, frequency offsets and replication identities. New algorithms, grazing expansion, ADAPT retuning and new physics are excluded. Source correctness fixes would require separate fingerprints, explicit exclusions and reruns.

## Research questions and prospective criteria

- RQ1: Does supported topology reconstruction retain the established 1 mm geometry agreement? Report invalidation, unmatched paths and mandatory fallback alongside matched accuracy.
- RQ2: Does REFIT reduce coefficient error relative to DISTANCE on identical supported paths? Compare paired scenario-level error, not a geometry/discovery change.
- RQ3: Does independent discovery recover finite-face entry and obstruction restoration sooner than no-refresh REFIT? Include exhaustive and bounded search and report missing episodes.
- RQ4: Does frozen ADAPT improve error versus actual cost over equal-budget ROUND_ROBIN? Budgets 1, 6 and 24 include the known adverse B6 case; no superiority is presumed.
- RQ5: Is identical-method CUDA faster than optimized CPU including setup, transfers, scalar resolution and FULL? Separate predicate microbenchmarks from complete workers and retain slowdowns.
- RQ6: How do B1/B2, 1-64 receivers and validated vehicle populations affect cost, accuracy and memory? Geometry comparisons do not isolate triangle count alone.
- RQ7: How much time is spent in initialization, mandatory FULL and remaining CPU stages? Only nonoverlapping scopes may be summed; conditional no-fallback results are secondary.
- RQ8: Which tested restrictions prevent generalization? Include limited geography, sampling, modeled materials, grazing, missing paths and operational failures.

## Design and separation

All Phase 3-8 scenarios and their previous seeds are development/pilot evidence. New realizations perturb declared receiver configurations and trajectory timing using reproducible seeds, with geometric validation before execution. Principal physics, obstruction, scheduling and hardware comparisons target five paired physical realizations. Static/edge/seam probes are numerical checks; repeated frames are not independent samples. Scaling includes descriptive cells and explicit repeated identical-workload timings. New longer held-out movement/configuration realizations use the same existing geography; they are not held-out cities. No held-out result will be inspected before its methods/scenarios are frozen.

Methods are randomized within matched scenario blocks using ordering seed 9009. A paired FULL numerical reference uses the same physical configuration and solver seed; it is not field truth or complete-path ground truth. FULL is always Sionna CUDA even when the independent visibility-backend field is CPU. No reference output is passed to an evaluated worker. HOLD-4 remains a separately evaluated channel-only baseline.

Primary cost is entire worker process wall time, including startup and all fallback; complete recorded frame sums and post-first-frame costs are secondary. One-second worker RSS and throttled device-wide GPU sensors are sampled observations, not exact peaks or isolated allocations. Power mode and competing workload availability are recorded; unrelated processes are never terminated. Final scientific runs avoid concurrently running browser tests.

The nine-run five-frame pilot is excluded from final inference. Measured pilot costs will determine matrix estimates and disk budgets. A minimum 5 GiB free-space guard and one leased GPU worker are retained. Completed trials are sealed and verified on resume; retries use new attempt IDs, retaining failures. Cancellation is cooperative at frame boundaries with explicit owned-worker timeout termination.

## Statistical units and analysis

Use complete physical realizations as paired units. Identical timing reruns are labeled separately; frames and multiple methods of the same realization are not extra independent physical replicates. Report actual n, mean, sample SD, median, IQR, extrema and descriptive p95 with a small-n caution. At least five defined independent pairs permit a seeded paired percentile bootstrap of the geometric-mean run-level ratio (4,000 resamples, seed 901). These small-sample intervals are conditional and exploratory. No p-value claims or multiple uncorrected significance tests are planned.

All-path channel NMSE sums error/reference energies across declared receivers, timestamps and offsets [-10,-5,0,5,10] MHz; the carrier is already in the stored coefficient. Matched-path coefficient NMSE is separate. Null quantities retain reasons and counts; zero reference energy is undefined. Pareto membership is empirical within a compatible scenario population and cannot establish universal optimality. Figures/tables retain raw artifact identities and hashes. Coverage is a separate capability/convergence study, never incremental point-link acceleration.

Paired resampling uses the same replicate index for both methods, consistent with the [SciPy bootstrap documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html). The local NumPy implementation resamples paired log-ratios. Percentile intervals are exploratory, especially at n=5, not evidence of guaranteed coverage or statistical significance.

## Recorded protocol deviations, 7 December 2026

The first final batch (v1) was intentionally cancelled after 11 completed trials and one cancelled attempt because parent polling inflated process-exit timing. All v1 attempts are excluded from final inference and preserved. V2 uses a dedicated exit waiter and freezes the runner/manifest source as well as scientific implementation. Before any E07 execution, population scenarios were corrected to exact receiver subsets with identical vehicle trajectories; no other requests or trial ordering changed. See `configurations/final-v1-exclusion.json`.

Contrary to the intended no-browser overlap, v2 ran alongside CPU implementation/checks and a brief browser verification, including a test-server teardown problem. This is a disclosed timing limitation; numerical output comparisons remain usable, but the timings are workstation observations, not idle-machine or thermally controlled benchmarks. Strong causal latency/crossover claims require an isolated follow-up. No algorithm or policy was tuned from these observations.

Ten auxiliary HOLD-4 cases are frozen separately under `data/experiments/p9-hold-v1`: five planar-motion and five urban multi-receiver realizations copied from the main frozen inputs. They run independent Sionna sessions and are evaluated offline against their exact FULL pairs. They never render held geometry as active current paths.

## Execution record and further deviations (completed 7 December 2026)

- **Handover.** Codex stopped at a usage limit after launching the v2 runner and its auxiliary queues: HOLD-4, coverage, kernel, auxiliary analysis and the matrix postprocessor. Those processes kept running.
  - Claude Code resumed at 411/418. It verified that the frozen fingerprints matched and took source checkpoint `backups/claude-handover-phase9-20261207T1045Z` (398 files, verified).
  - It then let the queues finish without touching fingerprinted sources. No trial was restarted, rerun or edited. Details are in `HANDOVER_STATUS.md`.
- **Main matrix.** v2 completed at 10:51:31 UTC: 418/418 trials, 9,026 frames, all `-a001` attempts, zero failures.
- **Postprocessor overlap.** The offline matrix postprocessor (CPU) started at matrix completion and ended at 16:26:39 IST. It overlapped all ten HOLD-4 cases and the first 16 of 27 coverage cases. Their timings are contended observations.
- **Kernel benchmark.**
  - Attempt a001 exited after 0.08 s with `SyntaxError: invalid character '»'`. A mis-encoded UTF-8 byte-order mark (bytes `C3 AF C2 BB C2 BF`) had been introduced into `scripts/phase9_kernels.py`. No measurement was taken.
  - The BOM was restored, giving a file byte-identical to `scripts/phase8_kernels.py` apart from its output folder.
  - `scripts/phase9_kernel_queue.py` gained an explicit `--attempt` identity so a001's plan, log and execution record are preserved.
  - a002 then ran the unchanged benchmark (exit 0, 5.4 s).
- **Coverage seeds.** The analysis found that solver seeds change native estimates by only ~1e-14 relative, so the three seed repeats per sample count are timing repeats, not sampling replicates. The plan was not changed.
- **Figure presentation fixes.** These were made after visual inspection and changed presentation only, never data. Every corrected set was written to a fresh directory; superseded sets are preserved (see `INVENTORY.md`).
  - Clipped annotations and labels: 04, 07, 09, 13, 26.
  - Overlapping series made visible:
    - 05, 06 and 11-scheduling-0: distinct line styles, plus a labeled display-only horizontal offset;
    - 21: legend placement;
    - 27: tick marks.
  - Misleading forms replaced:
    - 18: continuous axis for categorical scenes;
    - 22: log bars for exact zeros became a dot plot;
    - 02: workflow arrows crossed box text.
- **Regression-only fixes**, which do not affect the scientific source:
  - **Test mojibake.** `frontend/e2e/workspace.spec.ts` contained `Â·` where the UI shows `·`. This Codex mojibake was introduced in Phase 9 and has been corrected.
  - **Recording paging.** Accumulated regression recordings had pushed the Phase 2 baseline recordings beyond the dynamic library's bounded 30-item list, making them unreachable in the UI.
    - The API now accepts a bounded `offset`, still serving 30 per page.
    - The UI gained "Load older recordings", mirroring the existing research library.
    - The test pages explicitly.
  - **pytest temp root.** `scripts/verify.py` now uses a fresh per-run pytest temp root, because the shared `.runtime/pytest/pytest-of-Manjo` left by an earlier process identity is unreadable. That directory was neither deleted nor re-permissioned.
