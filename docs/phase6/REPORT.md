# Phase 6 milestone report

7 December 2026, Asia/Calcutta. UTC artifact stems begin 20261206. Phase 6 implements actual custom CUDA visibility inside the research pipeline, with numerical equivalence, bounded worker resources and measured diagnostics. No Git/GitHub, previous-project access, dependency upgrades or system-wide toolkit installation was used. Phase 7 is not started.

1. **Implementation.** Original scalar CPU, vectorized CPU and strict CUDA visibility are independently selectable for existing research methods. Backend execution does not change method identity. The CUDA C++ predicate kernel executes in genuine REFIT/DISCOVER/ROUND_ROBIN/ADAPT recordings, followed by canonical CPU ambiguity/endpoint resolution and unchanged EM calculations. [Implementation](IMPLEMENTATION.md).
2. **Phase 5 evidence.** Reviewed the accepted reports, frozen policy, source, timing scopes and actual cProfile. Reproduced controlled/urban ADAPT in two fresh recordings before kernel work. Preserved the negative B6 result and selective-Sionna/grazing limitations.
3. **CPU bottlenecks.** Visibility/triangle tests dominate numerical work; fresh 1/3/8-receiver filtered profiles confirm scaling. Eight receivers spend 2.456 s cumulative in visibility within 4.969 s engine time. Hashing, finite membership, scalar resolution and persistence remain material. Nested scopes are not summed.
4. **Optimized CPU baseline.** Batched NumPy broad/narrow predicates, followed by the existing scalar resolution. Original scalar references remain available and unchanged. Both have measured pipeline results; vectorization is not faster for every small workload.
5. **Custom kernel.** `visibility_pairs` computes conservative segment/AABB/triangle predicates across all pair work items. It is not a wrapper around NumPy/CuPy array expressions or an unused demonstration.
6. **Source.** [CUDA C++](../../src/wave_twin/gpu/kernels/visibility.cu), [backend](../../src/wave_twin/gpu/backend.py), [CPU batching/resolution](../../src/wave_twin/gpu/visibility.py). Coefficient, reconstruction, candidate-filter and scheduler CUDA kernels were not added; measured cost and remaining CPU-resolution boundaries justify the staged scope in MEASUREMENTS.md.
7. **Parallelization.** One thread per segment/triangle pair, coalesced triangle SoA loads, grid-stride loop, byte flags and deterministic canonical CPU resolution. Branch divergence arises at rejection and ambiguity handling. No unordered floating reduction, scheduling atomics or new physical model.
8. **Launch configuration.** Measured 64/128/256/512 threads; default 128, bounded grid up to 65,535 blocks. Actual work and largest completed grid are recorded. This is a practical default, not a universal optimum or hardware warp trace.
9. **Memory.** Persistent static RF geometry, separately updated dynamic triangles, reusable segment/flag buffers, bounded private pool and pair capacity. Decorative meshes are excluded. Stable object/primitive/material/plane data remains in the CPU stages that consume it. Explicit copies; no unverified Dr.Jit interoperability.
10. **Precision.** Float64, no fast math, FMA contraction disabled. Coplanar, degenerate and boundary cases retain scalar reference resolution; nonfinite production endpoints are uncertain before dispatch. Existing grazing, 1 mm geometry and electromagnetic gates remain unchanged. Testing is not a proof for every floating-point input.
11. **Kernel validation.** Empty/single/small/large/partial blocks, seeded synthetic/actual urban geometry, repeated execution and special cases pass. Dedicated edge probes preserve every one of 5,975 scalar-positive intersections per repetition over three repetitions, with zero categorical differences. Nonfinite and bounded-capacity paths are explicitly exercised.
12. **Pipeline equivalence.** Main matrix: 98 recordings / 1,666 frames, 680 same-method CPU/CUDA frame pairs. Free-space supplement: 18 recordings / 306 frames, 136 pairs. **816 CPU/CUDA frame pairs have zero differences** in paths, numeric coefficients/delays, provenance, cache behavior, discovery/scheduler diagnostics and FULL decisions. Another 136 frames match original versus vectorized CPU. Offline comparison never enters workers.
13. **Sionna coordination.** Acquired GPU lease, one worker-owned CUDA stream/pool, explicit completion before CPU use or FULL. Strict errors remain failures; permitted safe CPU fallback identifies its actual reason/backend. Fault injection, pause/resume/cancel, worker restart, owned abrupt termination, three-frame partial recovery and a succeeding 17-frame CUDA run pass. No concurrent execution claim.
14. **Microbenchmarks.** 56 cells, seven measured repetitions after two warm-ups; 0/1/8/32/128/257/512 segments, synthetic and 2,510-triangle real urban inputs. Block, grid, data type, initialization, allocation, event durations, transfer costs, wall time and validation are retained in raw JSON. [Measurements](MEASUREMENTS.md).
15. **Transfers.** Urban 32-segment predicates: 0.511 ms completed CUDA operation, 0.213 ms kernel and 0.147 ms combined transfers at the recorded median. At 512 segments, these are 14.896, 12.631 and 1.747 ms. Shared scalar resolution is outside both CPU/CUDA predicate-stage columns.
16. **End-to-end evaluation.** FULL plus matched CPU/CUDA REFIT, DISCOVER, ROUND_ROBIN and ADAPT; controlled reflection/obstruction, multi-receiver, free-space, urban, designated held-out and adverse grazing cases. Complete means include initial FULL, every fallback, scheduler, serialization and metadata commit; process/setup times are separate.
17. **Crossover.** CUDA predicate batching is beneficial in tested nonempty urban microbenchmarks, but complete-pipeline gains are inconsistent. No AUTO threshold is installed. CPU remains the UI default, explicit strict CUDA remains available, and zero custom-work cells have no custom CUDA speedup ratio.
18. **Ratios and limitations.** Urban ADAPT vectorized CPU/CUDA complete-frame ratios are 1.155× and 1.048× across two workers. Urban REFIT repeat 0 is 0.898×; held-out ROUND_ROBIN is 0.898×. Original scalar urban ADAPT is already competitive: CUDA is only about 1.007× its repeat-0 mean. Short, non-isolated measurements do not establish significant or universal speedup.
19. **Memory usage.** Urban custom live geometry/buffers about 0.177 MiB; largest tested microbenchmark representation about 1.42 MiB. Additional Sionna/context allocations are not included. Private pool cleanup reaches zero reserved bytes in the explicit lifecycle probe. Real device-wide memory/utilization/temperature/power sensors retain their scope and unavailable reasons.
20. **FULL impact.** Every refresh remains in main timings. The adverse grazing scenario retains 17 FULL solves and zero custom visibility work. Initial/periodic/quality/mandatory semantics are unchanged. Discarded tentative work is measured but never counted as active reuse/discovery.
21. **Remaining CPU work.** Geometry reconstruction, finite membership, exact visibility resolution, coefficients, candidate filtering/ranking, risk/allocation, state hashing and persistence. These are explicit hybrid boundaries, not hidden CPU execution labeled CUDA.
22. **Profiler.** Separate workspace with throttled actual sensors, recorded benchmark selection, timing/transfer/crossover/memory charts, numerical comparison, actual launch configuration and logical architecture schematic. The city viewport retains its authoritative geometry and rendering controls.
23. **Verification.** Python tests, frontend tests, Ruff, ESLint, TypeScript, pip consistency and production build pass. All 19 browser regressions pass; final targeted CUDA verification follows the last visual/timing metadata fixes. Exact commands, exits and evidence are in [VERIFICATION.md](VERIFICATION.md).
24. **Visual evidence.** Fifteen requested actual screenshots plus native WebGL replay and decoded-video inspection. City, focused propagation, FULL fallback, profiler, device telemetry and numerical charts were visually inspected. A label stacking issue was corrected. [Screenshots](SCREENSHOTS.md).
25. **Preservation.** Pre-change source checkpoint: `backups/before-phase6-20261206T195048Z`, 260 verified files. The original 3,849 evidence files were verified before work, and the expanded 6,142-file historical manifest is checked at completion. Historical data and reports are not overwritten. See `preservation-verification.json`.
26. **Inventory.** `source-inventory.json` records created/modified/unchanged source, schemas, tests and docs against that checkpoint. Raw experiments remain separate. No commits or branches.
27. **Blockers/unverified capabilities.** No unresolved blocker for the implemented hybrid visibility scope. Universal speedup, AUTO thresholds, BVH/device compaction, CUDA reflection/EM kernels, float32/mixed precision, large geography, field calibration, moving-reflector reuse, multibounce, diffraction, scattering, Doppler and coverage remain unverified/unimplemented. The Phase 5 B6 negative result persists: ADAPT four missing urban path-frames versus ROUND_ROBIN one on both routes. Existing bundle-size, LLVM and TestClient warnings remain documented.
28. **Reproduction.** Commands below use the local pinned environment and fresh output identities. See raw command/exit manifests for exact executed arguments.
29. **Next milestone.** Separately authorize pipeline-wide batching and larger independent workload evaluation, especially CPU resolution/finite-face cost and spatial filtering, before expanded application/physics claims. No Phase 7 work was started.

```powershell
# Application: use separate terminals, then open http://127.0.0.1:5174/?workspace=research
.\.venv\Scripts\python.exe -m wave_twin serve
npm.cmd run dev

# Stop the application supervisor before creating independent CLI experiment recordings.
# Always choose a fresh run ID.
.\.venv\Scripts\python.exe -m wave_twin research --scenario p5-urban-multi --method ADAPT --candidate-budget 6 --refresh-interval 0 --backend CPU --run-id my-p6-cpu
.\.venv\Scripts\python.exe -m wave_twin research --scenario p5-urban-multi --method ADAPT --candidate-budget 6 --refresh-interval 0 --backend CUDA --run-id my-p6-cuda
# REFERENCE selects the original scalar CPU implementation.
# --allow-cpu-fallback explicitly permits recorded safe fallback; default CUDA is strict.
.\.venv\Scripts\python.exe scripts/phase6_kernels.py
.\.venv\Scripts\python.exe scripts/phase6_pipeline.py
.\.venv\Scripts\python.exe scripts/phase6_pipeline.py --free-space
.\.venv\Scripts\python.exe scripts/phase6_profile.py
.\.venv\Scripts\python.exe scripts/phase6_reliability.py
.\.venv\Scripts\python.exe scripts/phase6_restart.py

# Pass the NEW directory emitted by each rerun; analysis never rewrites raw frames.
.\.venv\Scripts\python.exe scripts/phase6_analyze.py docs/phase6/kernels-20261206T195849Z
.\.venv\Scripts\python.exe scripts/phase6_analyze.py docs/phase6/pipeline-20261206T200048Z
.\.venv\Scripts\python.exe scripts/phase6_plots.py docs/phase6/pipeline-20261206T200048Z
.\.venv\Scripts\python.exe scripts/verify.py
npm.cmd run test:browser --workspace frontend
```

The main matrix freezes scientific/kernel source before execution. Later changes correct completed-launch diagnostics, cleanup, initialization timing export and UI presentation; they do not change kernel geometry or method logic. Final fault/restart/CLI/browser checks exercise those changes. The first failed scene-signature smoke run, incomplete early profiling attempt and earlier visual captures are retained rather than counted as successful scientific evidence.
