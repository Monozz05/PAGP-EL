# Limitations and exclusions (final)

## Reference and validity

- FULL is a finite-budget Sionna numerical reference. It is neither field measurement nor proof of complete path enumeration.
- Precision, recall, births and restorations are all relative to FULL.
- No physical-world validation and no novelty claim. No literature review was performed.
- The supported domain is unchanged. It covers:
  - LOS plus one static planar reflection;
  - vertical isotropic antennas;
  - the 1 mm matching gate;
  - the cos(incidence) ≥ 0.2 grazing guard.
- Every B2 multi-receiver workload, and the B1 4-receiver geometry cells, hit the grazing guard on every frame (T18). Scalability results for those cells therefore describe FULL cost, not incremental reuse. The guard was not relaxed.

## Sample size and design

- Principal families have five realizations each. Many cells have n=1: population r1/r4/r8/r32/r64, physics-free, discovery-1/2 and static.
- Bootstrap intervals (n=5, seed 901, 4,000 resamples) are exploratory, not significance tests. Some intervals are degenerate, such as [1, 1] when all pairs tie.
- Frames within a run are correlated. A 41-frame held-out run is one sample.
- Population cells are exact subsets of one 64-receiver realization. Only r16 has 5 identical-workload timing repeats.
- Held-out runs change movement and placement on existing geography. They are not held-out-city evaluation.
- discovery-1/2 contained no reference events, so they provide no discovery evidence.
- The B1 versus B2 comparison changes geometry, candidates and initialization together. It does not isolate triangle count.
- E07 uses a fixed total B6 budget, not fixed per-receiver effort.

## Timing

- All timings are workstation observations on a laptop RTX 3060 under Windows. There was no isolation, power-mode control or thermal control.
- Disclosed overlaps:
  - v2 overlapped Codex development, CPU checks and a brief browser check;
  - the matrix postprocessor overlapped all HOLD-4 cases and the first 16 of 27 coverage cases.
- GPU memory is sampled device-wide, and worker RSS is launcher-sampled. Neither is an isolated peak.
- Complete-process time includes Python import, Sionna/Mitsuba initialization and scene load. On B2 that accounts for ~32–43 s of a ~40–56 s run. Results may differ with a persistent worker.
- Kernel microbenchmark ratios exclude one-time CUDA context creation (2.5 s) and NVRTC (0.29 s). They do not transfer to frames.
- Browser FPS (165 Hz display cap, AMD integrated adapter) measures rendering only. It is not solver throughput.

## Auxiliary studies

- HOLD-4 is channel-only and has no geometry metrics. It used independent Sionna sessions.
- Coverage maps are native noncoherent matched-receiver cell averages.
  - They are not point channels, not incremental and not custom-CUDA accelerated.
  - Zero cells do not prove absence of signal.
  - Convergence figures are numerical, not physical error.
- Coverage solver seeds barely change the estimates (~1e-14 relative), so seed repeats are timing repeats, not sampling replicates.
- The snapshot cases at transmitter times 0, 2 and 4 s produced the same positive-cell counts. They are recorded as observed and not interpreted further.

## Process deviations (see EXPERIMENT_PROTOCOL.md)

- The v1 plan was excluded for timing instrumentation; its 11 completed trials and 1 cancelled trial are preserved.
- Kernel attempt a001 failed before any measurement because of a mis-encoded byte-order mark in `scripts/phase9_kernels.py`. Its evidence is preserved, and a002 is the measurement.
- Phase 9 was executed by Codex until a usage-limit interruption, then completed by Claude Code from the verified handover state (`HANDOVER_STATUS.md`). No trial was rerun or altered.
