# Development roadmap
Independent project · 2026-12-06

Complete and report each major milestone before advancing. Existing historical audit recommendations are superseded by this fresh plan.

| Phase | Scope | Exit evidence |
|---|---|---|
| 0 — Foundation (complete) | Isolated dependencies, CLI/API/lease, schemas and coordinates, local 3D workspace, small Sionna/CUDA compatibility, fresh methodology | Preserved under docs/initialization |
| 1 — Real urban scene and full reference (implemented) | Cached Indiranagar geometry, shared meshes, configurable radio entities, full Sionna CUDA jobs and inspection | docs/phase1: aligned meshes, controlled validation, sampling pilot, actual screenshots, tests and navigation measurements |
| 2 — Authoritative dynamic simulation (implemented) | Receiver/vehicle trajectories, persistent full-recomputation jobs, boundary controls, bounded transport, recordings, playback and follow cameras | docs/phase2: controlled/urban recordings, exact replay, lifecycle and renderer evidence |
| 3 - Incremental algorithms (accepted) | Conservative REFIT and DISTANCE; independent CPU reference, explicit FULL fallback | Paired FULL agreement, missed-birth studies, geometry/physics gates and end-to-end costs |
| 4 - Candidate discovery (implemented) | Independent LOS/static-reflection DISCOVER, filtering/budgets, restoration, grazing investigation and comparison workstation | docs/phase4: genuine birth recovery, adverse cases, paired matrix, profile, tests and visual evidence |
| 5 - Adaptive policies and acceleration (recommended, not started) | Validate adaptive refresh/search decisions; benchmark batched CPU/CUDA geometry work | Frozen references, held-out accuracy, setup/transfer-inclusive latency and honest limitations |
| Later - Coverage, scale and research evaluation | Explicit cached coverage jobs, larger scenes, experiment orchestration and publication-scale evaluation | Requires separate scoped authorization and validation |

## Exact next phase

Phase 2 was the previous stopping point. Its [milestone report](phase2/REPORT.md) remains preserved. The pre-Phase 2 source checkpoint is `backups/before-phase2-20261206T135342Z`, with 109 hash-verified source/document files. Earlier backups/evidence remain intact.

Phase 3 objectives (now implemented within the current scoped milestone): establish independent reflection-coefficient references and finite-face topology validation, then implement REFIT progressively against identical recorded FULL scenarios. Preserve complete recomputation as the reference; measure missed births and total costs before adding discovery/adaptive scheduling. Do not infer a speedup or novelty from Phase 2's visualization or topology labels.

Phases 3 and 4 were accepted. The subsequent authorization covers Phase 5 only; stop before Phase 6.

## Risks and open measurements

- Building-height/material coverage may be sparse; preserve uncertainty and evaluate sensitivity.
- A finite ray budget is an imperfect numerical reference; perform convergence checks.
- Stable interaction IDs are mapped from unmerged canonical meshes; retain this mapping during dynamic updates.
- Selective Sionna recomputation granularity must be verified through supported APIs.
- The current browser selected integrated AMD graphics; NVIDIA-browser contention is unmeasured.
- LLVM CPU execution and offline nvcc builds are not currently verified; NumPy references and NVRTC CUDA are separate capabilities.
- Dynamic bounds, partial replay and lifecycle are tested in short workloads; thermal endurance, very long runs, high-DPI adaptation and larger scenes remain unverified.

No novelty, urban FPS, physical-world accuracy or incremental speedup claim is authorized by passing Phase 0.


## Phase 3 implementation boundary

Conservative topology reuse, independent supported coefficients and explicit FULL fallback are implemented and evaluated; see phase3/REPORT.md for acceptance evidence. Phase 4 subsequently implemented candidate discovery and characterized grazing discrepancies; see phase4/REPORT.md.

## Phase 4 completion and recommended next milestone

Independent LOS/reflection discovery, conservative filtering, deterministic bounded search, bounded restoration history, candidate inspection and paired event metrics are implemented and evaluated. The 67-run pilot includes 1,139 frames, three alternating repeats for two workloads and a frozen held-out urban trajectory. The grazing guard remains unchanged. See [Phase 4 report](phase4/REPORT.md).

Historical Phase 4 recommendation (subsequently implemented in Phase 5): design and validate adaptive refresh/search policies against the frozen exhaustive/FULL references; then benchmark batched visibility/finite-face kernels against this CPU reference before deciding whether custom CUDA pays off. Preserve adverse grazing/budget-zero cases and separate transfer/setup costs. The later explicit user request authorized Phase 5.


## Phase 5 stopping point

Adaptive scheduling, fair allocation, current-state continuation, quality safeguards, frozen pilot, selective Sionna investigation, faithful channel-only HOLD-4, workstation integration and evidence are implemented. See phase5/REPORT.md. The urban B=6 result is negative relative to equal allocation; do not hide it.

Recommended next milestone, not started: authorize Phase 6 to benchmark batched visibility and finite-face CPU/CUDA kernels against the unchanged validated CPU reference, including transfers/setup and small-batch break-even. Reconsider allocation features using new development scenarios; preserve the frozen Phase 5 held-out status. Do not weaken grazing guards or expand physics to obtain performance wins.


## Phase 6 continuation

The later explicit request authorizes Phase 6 only. Custom CUDA visibility, numerical/backend equivalence, profiling, bounded worker resources, measured CPU/GPU comparisons, diagnostics and workstation integration are implemented within the declared model. See phase6/REPORT.md. Stop before Phase 7. Recommended next work is pipeline-wide batching and independent larger-workload evaluation, retaining scalar/CPU/FULL comparisons before pursuing coverage, scene expansion or new physics.


## Phase 7 continuation

Phase 7 is explicitly authorized: native coverage service, CLI, binary persistence, snapshot reconstruction, Coverage Analysis workstation, statistics/exports and numerical/visual validation. See phase7/REPORT.md for completion evidence and limitations. Stop before Phase 8; no large scene expansion, new physics, field calibration or incremental spatial acceleration is implied.


## Phase 8 authorized work

Expand real Bengaluru geometry, validate larger physical workloads and native radio maps, measure CPU/CUDA and renderer scalability, preserve historical evidence, and inspect actual application captures. In progress: see phase8/STATUS.md. Phase 9 is not authorized.


## Phase 9 completion

Phase 9 was explicitly authorized after the accepted Phase 8. Its scope was frozen-matrix research evaluation: 418 path-producing trials across groups E01–E10, plus auxiliary HOLD-4, native coverage and kernel studies, statistics, tables, figures, a results workspace, regression testing and preservation. The phase is complete; see phase9/REPORT.md. Codex executed the matrix until a usage-limit stop, and Claude Code completed the phase from the verified handover state.

Key findings to carry forward:

- REFIT is far more accurate than DISTANCE on supported reflections.
- DISCOVER is needed for births and restorations.
- Frozen ADAPT is not uniformly better than round-robin; the urban B6 negative result is reproduced.
- Custom CUDA matches CPU outputs exactly but does not reduce complete-process latency.
- B2 multi-receiver workloads fall back to FULL on every frame because of the preserved grazing guard.

Stop before Phase 10. Candidate next work, which needs separate authorization:

- isolated-hardware timing;
- a validated widening of the grazing domain;
- a persistent worker to remove ~30 s of per-process setup;
- field or literature evidence before any physical-accuracy or novelty claim.


## Phase 10 completion

Phase 10 was explicitly authorized after the accepted Phase 9. Its scope was complete application integration:
- one shell with ten workspaces and deep links;
- a design system;
- Overview, Demonstrations, Method Comparison, Results & Analytics, GPU Profiler, Project Library and Settings;
- 3D refinement;
- read-only/offline handling;
- a PowerShell launcher;
- tests, performance before/after, screenshots and a navigation recording.

No scientific source, recording or published artifact changed; the frozen fingerprint still matches. See phase10/REPORT.md.

Phase 10 is the final major software milestone. Stop before Phase 11 (literature review, paper and publication), which needs separate authorization. Open items carried forward:

- isolated-hardware timing;
- display-refresh FPS on a physical monitor;
- labelling or segregating recordings created by the browser regression suite;
- the candidate work listed under Phase 9.
