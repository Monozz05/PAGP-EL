# Phase 6 verification evidence

The final complete software run is [verification-20261206T202703Z/verification.json](verification-20261206T202703Z/verification.json). All seven commands exit 0: **151 Python tests**, **38 frontend tests**, Ruff, ESLint, TypeScript, `pip check` and production build. Its logs and JUnit XML contain actual output. Earlier complete passing runs are preserved at verification-20261206T201017Z and verification-20261206T201823Z.

The full Chrome regression passes **19/19**, with no skipped/flaky/unexpected cases: [browser-full-regression-passed.json](browser-full-regression-passed.json). It covers original static/dynamic/research/discovery/adaptive workflows and the new actual CUDA worker, profiler, replay, rendering responsiveness and video capture. The subsequent final live-CUDA rerun also passes: [browser-final-cuda-passed.json](browser-final-cuda-passed.json). The final recorded-only visual recheck in `browser-all-tests.json` verifies null ratios and the clean city after the last text/capture adjustment. No browser test substitutes mock paths or benchmarks.

Commands executed from this project:

```powershell
.\.venv\Scripts\python.exe scripts/verify.py
# The script runs these with captured commands, exits and logs:
.\.venv\Scripts\python.exe -m ruff check src tests
$env:PYTEST_DEBUG_TEMPROOT = 'C:\Users\Manjo\Desktop\7thSemEL2\.runtime\pytest'
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
npm.cmd run typecheck
npm.cmd run lint
npm.cmd test
npm.cmd run build
npm.cmd run test:browser --workspace frontend
npm.cmd run test:browser --workspace frontend -- gpu.spec.ts
npm.cmd run test:browser --workspace frontend -- gpu.spec.ts --grep "visual recheck"
```

GPU-dependent checks run in dedicated leased subprocesses, separately from ordinary pytest collection:

- [Kernel sweep](kernels-20261206T195849Z/results.json): explicit NVRTC CUDA C++ execution, matched reference resolution, completed CUDA events, block/workload sweep and memory accounting.
- [Main matrix](pipeline-20261206T200048Z/execution.json): 98 successful workers; frozen configurations/source, actual commands/exits and logs. [Semantic equality](pipeline-20261206T200048Z/analysis.json), [original CPU equality](pipeline-20261206T200048Z/original-cpu-equivalence.json).
- [Free-space matrix](pipeline-20261206T201329Z/execution.json): 18 successful workers; 136 additional same-method frame pairs.
- [Edge/fault injection](reliability-20261206T201042Z/gpu-edge-and-faults.json): every scalar-positive pair preserved in three repeats; strict error, safe explicit CPU fallback, missing-device injection, capacity rejection and zero reserved pool after close. Injected faults are labeled, not actual hardware failure claims.
- [Cooperative lifecycle](reliability-20261206T201042Z/lifecycle.json): two real GPU workers each pause/resume/cancel, preserving six readable frames.
- [Owned termination/restart](restart-20261206T201535Z/results.json): three committed frame hashes survive process termination and supervisor recovery; fresh CUDA worker then completes 17 frames. Only the task-owned PID and isolated recording root are affected.
- [Final public CLI](cli-20261206T202652Z/verification.json): CPU and strict CUDA commands exit 0; 17 matched path frames agree; explicit context/compile-or-cache/static-upload initialization measurements are present.
- [Profiles](profiles-20261206T201239Z/execution.json): successful 1/3/8-receiver scalar-reference recordings, raw pstats and self/cumulative summaries.

The final worker changes export static upload/allocation timing and release retained device views on completion/cancellation. The final backend counts completed launches, avoiding a false CUDA label after an injected pre-completion failure. These corrections do not change kernel predicates, coefficients, candidate definitions or scheduling. Final GPU/CLI/browser checks cover the corrected paths; scientific matrix source/config hashes remain historical rather than being rewritten to match newer metadata code.

Failures encountered and resolved:

- First CPU smoke used the model-hash helper on a list. Its failed run/log remains at pipeline-smoke-20261206T195622Z; immutable per-mesh signatures replace that invalid call.
- An ordinary pytest invocation initially used a restricted system temp directory: 119 tests passed, 29 fixture-setup permission errors. The designated workspace scratch directory resolves them; all complete captured runs pass 151 tests.
- The first eight-receiver profile duplicated receiver positions; scientific input validation correctly rejected it. The partial 1/3-receiver evidence remains at profiles-20261206T201142Z. The successful new profile uses documented small distinct east offsets.
- A frontend chart title initially used multiple React text children; the unit test caught it. It now uses one string, and all 38 frontend tests pass.
- Visual inspection caught a selected entity label above the profiler. The profiler now occupies a higher stacking layer; actual screenshots verify the correction. Null zero-work speedups display “Not defined”. Earlier captures remain in source-named ZIP archives under this phase.

Existing non-failing CUDA_PATH/LLVM initialization, Starlette TestClient deprecation and large frontend chunk warnings remain. No unnecessary upgrade was attempted. The runtime CUDA stack is proven by actual leased kernels/Sionna, not by the metadata-only doctor command.
