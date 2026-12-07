# Phase 7 measured results

Actual local measurements on 7 December 2026 (Asia/Calcutta). UTC artifact stems start on December 6. These are small engineering validation workloads, not thermally isolated publication benchmarks or physical-world calibration.

## Independent numerical checks

Free-space gain was compared with 24 x 24 subcell quadrature of (lambda/(4 pi distance))^2, consistent with the ideal radio-map receiver. Three seeds at each sample count produced almost identical direct-only values. Relative RMSE was 10.9766%, 2.10228%, and 0.55744% for 10,000, 100,000 and 500,000 samples. The first map had 9 zero estimates among 300 cells; the higher-sample maps had none. Seeds do not provide independent uncertainty here because source ray directions use a deterministic Fibonacci lattice.

The corrected finite-wall test uses a source away from the wall and measurement surface. Independent NumPy field transport through an air/concrete/air 0.1 m slab, finite reflection-point membership and 16 x 16 quadrature yields relative RMSE 0.155791% and relative bias -0.007506% against 1,000,000 native samples. The independent expected reflected share of total integrated gain is 4.1657%. No coherent vertical-receiver comparison was substituted. See reflection-20261206T215658Z/result.json and reference.npz.

A +10 dB transmitter change produced an observed RSS change between 9.99999855 and 10.00000151 dB, with unchanged path gain within floating reduction tolerance. Two-transmitter storage and linear aggregation are supported; synthetic aggregation/unit tests are separate from actual native multi-transmitter output.

## Indiranagar resolution and height

All rows below use 500,000 samples, depth 1 and the same actual static scene. Outdoor eligibility excludes footprint-intersecting cells. Resolution changes both sampling density and the conservative footprint-mask denominator. A larger texture is not evidence of better accuracy. Device readings were 221 MiB at the recorded post-operation samples, not peak allocation; extra CUDA contexts/renderer memory may lie outside that instant.

| Cell m | Height m | Rows x columns | Solver s | Total worker s | Positive / eligible outdoor cells | Median positive RSS dBm |
|---:|---:|---:|---:|---:|---:|---:|
| 10.0 | 1.5 | 34 x 34 | 0.3241 | 4.7267 | 141 / 354 | -49.713 |
| 5.0 | 1.5 | 67 x 67 | 0.3267 | 4.0815 | 693 / 1976 | -49.450 |
| 2.0 | 1.5 | 166 x 166 | 0.3516 | 4.3853 | 3914 / 15120 | -47.816 |
| 1.0 | 1.5 | 331 x 332 | 0.2525 | 5.0987 | 11494 / 65617 | -45.041 |
| 0.5 | 1.5 | 662 x 664 | 0.3366 | 7.4384 | 29733 / 273880 | -41.866 |
| 5.0 | 5.0 | 67 x 67 | 0.3186 | 4.1893 | 672 / 1976 | -49.504 |
| 5.0 | 10.0 | 67 x 67 | 0.3167 | 4.0842 | 731 / 1976 | -50.480 |

At 0.5 m, 662 x 664 genuine cells were computed, not upscaled. Many more zero estimates appear with a fixed ray budget. They are not classified as proven signal absence. Increasing height generated fresh numerical output. Raw arrays, masks and solver coordinates are persisted under data/coverage-runs; analysis/results.json links every row.

## Authoritative obstruction snapshots

Corrected controlled snapshots use a 1.0 m plane, a recorded 1.5 m transmitter and the actual before/during/after vehicle poses. In the declared shadow strip E>3 m and |N|<1 m, mean LOS gain was 1.1871566e-7, zero, and 1.1871566e-7. The zero is the LOS-only estimate; no conclusion about blocked multipath totals is drawn. Geometry hashes differ for all three snapshots.

The urban recorded vehicle case changes 1,383 array cells before versus during, with relative L1 change about 0.000458. This is a small effect; it is not exaggerated into a large citywide coverage change. A separate earlier urban receiver-only scenario had no moving obstacles and nearly unchanged maps, as expected. See snapshots-20261206T215405Z and analysis/results.json.

## Timing and rendering scope

Initial artifacts combine runtime initialization and scene setup. Final workers separately record snapshot preparation, runtime initialization, scene setup, synchronized native solve, extraction, statistics/masks, serialization/storage and total. The combined initialization/setup diagnostic overlaps its two child scopes and must not be summed again. Total worker time excludes queue wait and the separately reported parent snapshot preparation; CLI process timing includes process startup. Serialization/storage remains a combined scope because writes are streaming; it is not a GPU kernel timer.

Actual renderer and texture measurements are in screenshots/renderer.json; live generation, cache-hit identity and interaction latency are in screenshots/generation.json. These capture browser render callbacks and completed texture upload, not visible display FPS. The browser uses the AMD integrated adapter; native scientific CUDA uses the NVIDIA RTX 3060 Laptop. Actual prior-workflow renderer regression retains bounded resources and zero idle rendering; see browser-recheck-first.json and regression/phase6/.../performance-*.json.

## Failures retained and corrected

- An evaluation run-name contained decimal points rejected by SafeId. Completed earlier cases were retained and the remaining cases used valid fresh IDs.
- A CLI evaluation and browser API startup briefly overlapped on the same root; recovery rejected one pending worker. That case was rerun under a fresh identity. The public CLI now acquires the root supervisor lock, and GPU evaluation is kept separate from browser server startup.
- Initial controlled maps placed the transmitter exactly in the measurement plane; early reflection maps placed it on the wall. These are excluded through explicit sidecars and current validation gates. Original numerical bytes remain available locally for auditing. Corrected fixtures are the only ones used for obstruction/reflection validation.
- Browser testing found a selector label issue, over-zoomed camera settings, an invalid empty video and a transient 404 while a concurrent build replaced preview assets. Accessibility/camera/capture code was fixed; builds and browser tests are now sequential. A prior renderer navigation timeout was rerun successfully. Failed artifacts are retained.

Plots: sampling-convergence.png, controlled-obstruction.png and urban-resolution.png under analysis/. No result here demonstrates acceleration of spatial maps by REFIT, DISCOVER, ADAPT or custom incremental CUDA.
