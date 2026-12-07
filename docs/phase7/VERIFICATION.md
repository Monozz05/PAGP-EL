# Phase 7 verification

The final complete software run is `verification-20261206T231747Z/verification.json`: all seven commands exited zero. Python: **169 passed**. Frontend unit tests: **41 passed**. Ruff, ESLint, TypeScript, dependency consistency and production build passed. Existing TestClient deprecation, non-fatal LLVM initialization and chunk-size warnings remain documented; dependencies were not upgraded.

```powershell
.\.venv\Scripts\python.exe scripts/verify.py
npm.cmd run test:browser --workspace frontend
npm.cmd run test:browser --workspace frontend -- coverage.spec.ts performance.spec.ts
npm.cmd run test:browser --workspace frontend -- coverage.spec.ts
```

The full browser attempt is retained as browser-full-first.json: 20 passes, a preview 404 during concurrent rebuild, and a prior renderer-navigation timeout. The renderer rerun passed, including actual GPU job interaction and bounded resources (browser-recheck-first.json). Both coverage workflows subsequently passed (browser-coverage-passed.json); browser-all-tests.json is the last targeted coverage recheck. Together these cover all 22 distinct browser checks; this is not a claim that the first full-suite command exited zero. Production builds and browser runs are now executed sequentially. One early empty capture file is retained under video-first-attempt and is not accepted as navigation evidence.

Coverage tests add resource/configuration rejection, asymmetric grid indexing/round-trip, requested/effective bounds, units, linear aggregation, zero and unavailable logs, statistics denominators, source/cache hashes, immutable run creation, metadata/array corruption, CPU-only imports, interruption recovery, owned worker failure and completed-run overwrite rejection. Existing scientific tests were not weakened.

Dedicated actual GPU evidence:

- `api-probe/result.json`: installed native API, dimensions, coordinates and RSS scaling.
- `evaluation-20261206T215217Z/execution.json`: successful representative cases, retaining earlier raw execution manifests and logs. Invalid early source placements are excluded separately rather than counted as successful validation.
- `reflection-20261206T215658Z/result.json`: independent ideal-receiver reflected cell-average numerical reference.
- `snapshots-20261206T215405Z/execution.json`: actual controlled and urban vehicle geometries at three recorded frames.
- `lifecycle-20261206T215548Z/result.json`: parent-held GPU lease, wait cancellation, succeeding genuine solve, replay after supervisor restart, owned abrupt worker termination and failed-state recovery. Only owned processes and an isolated root are affected.
- `analysis/results.json`: derived numerical checks and actual plotted data.
- `screenshots/generation.json`: frontend-triggered genuine worker, actual interaction latency, matching cache-hit identity and measured timing scopes; native recording is decoded in the final targeted browser check.

GPU tests execute in separate leased child processes. Ordinary pytest does not initialize the GPU. Environment-specific failures and their resolutions are detailed in MEASUREMENTS.md; failed attempts are retained.

Use fresh run IDs. The recording-root supervisor lock prevents public CLI jobs and API startup from racing over one root. Stop the API before independent CLI/GPU matrix scripts, or select a separate root for the CLI. Do not build into the served preview directory during browser verification.
