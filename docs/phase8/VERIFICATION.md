# Phase 8 verification ledger

## Software

`verification-20261207T060509Z/verification.json`: all seven checks passed: Python lint, 176 Python tests, dependency consistency, frontend type checking, frontend lint, 44 frontend tests and production build. This final software run includes the accessible Metric label and pending-submission UI fix. Root npm argument forwarding also passed explicit Playwright --list and Vite --help checks. Final browser results are recorded separately.

The Python warning is the existing Starlette/httpx deprecation. The production build retains its large-chunk advisory. Neither is a failed check; dependencies were not upgraded to suppress warnings.

## Scientific and operational

- `pipeline-20261207T050430Z`: 42 runs, 210 frames, 18 CPU/CUDA pairs / 90 frames, zero comparison differences.
- `pipeline-20261207T052652Z`: matched B2 4/2 geometry workload, nine runs, four pairs / 20 frames, zero differences.
- `pipeline-20261207T053343Z`: explicit LOS-only B2 ablation, three runs, one pair / five frames, zero CPU/CUDA differences.
- `catalogue-subset-near-verified.json`: independent filtered/exhaustive agreement, including five accepted near-link paths without fallback.
- `kernels-20261207T054132Z`: B1/B2 visibility microbenchmark, seven repetitions after two warmups, no categorical mismatches.
- `coverage-20261207T053548Z`: completed spatial matrix and frame 0; failed frame 2 retained. No frame 4 was executed by this original driver.
- `coverage-20261207T054618Z`: all three fresh snapshots completed after exact float32 serialization fix.
- `restart-20261207T054138Z/results.json`: partial-prefix preservation and fresh CUDA recovery passed.
- `lifecycle-20261207T054311Z/result.json`: cancellation, replay and worker recovery passed.
- `p8-b2-intersection-recorded.json`: 21 actual full-recomputation frames.
- `p8-b2-obstruction-recorded.json`: 17 actual frames with blockage and restoration.

All comparisons are numerical tests, not field validation. Main reflective workloads fall back to FULL; tentative work is not committed reuse.

## Diagnosed failures

Initial static geometry loading hit an obsolete 30 micrometre threshold at B2 coordinates. Exact float32 representation plus a 1 mm ceiling replaced it. A moving snapshot then exposed nine-digit formatting before float32 conversion; casting first fixed the midpoint issue and is regression tested. The snapshot driver now returns failure when a run fails.

An initial catalogue probe passed material objects instead of material names and is explicitly excluded. Initial software failures from expanded capacity and default scenario listing were fixed without relaxing scientific tolerances. Browser probes found stale readiness on scene switching and missing vehicle options in the research follow selector; both were fixed. Test authoring failures (metric selector, pose field name, asynchronously populated benchmark options, pending submitted ID and loading a B2 recording before inspecting its viewport) remain in their original failure reports. Corrected probes wait for observable state rather than weakening assertions. Actual initial/final screenshots and video decodes are retained separately.

## Integrity

`preservation-verification.json` checks all 12,583 pre-phase artifacts, the 9,138-file historical subset, and the 321-file source checkpoint archive. During the running browser server, an inventory attempt encountered its exclusive recording lock and was deferred until shutdown. This was not classified as an artifact change. `source-inventory.json` classifies local files without Git. `visual-inventory.json` hashes actual PNG/WebM evidence. No previous project was accessed or modified.

The first full browser pass completed 25/28 checks. Three probes were corrected and rerun; coverage submission and intersection/profiler passed on the next run. The B2 live probe then identified a brief absent saved-run option and an overly short 5 s submission wait. Production now inserts the returned job immediately and shows pending preparation; the B2 test allows 30 s for validated scene preparation and still requires a genuinely active worker, responsive rendering, completion and a cache hit. Test-aborted in-flight jobs remain explicitly recovered/failed, not accepted as scientific outputs.

## Final browser outcome

All 28 distinct checks pass across the full run and targeted corrected reruns, with no skipped tests. `browser-final-summary.json` maps each check to its latest evidence. `browser-full-first.json` preserves 25 passes and three original failures; `browser-corrected-first.json` adds the passing intersection/profiler check; `browser-coverage-final-passed.json` reports all four coverage checks passing after the production submission fix. This is not described as a single green full invocation. The final live B2 job completed, stayed interactive and returned the same cached ID. All 25 numbered screenshot subjects and the decoded replay were visually inspected.
