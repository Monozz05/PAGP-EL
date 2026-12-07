# Recorded Phase 3 pilot measurements

36 independent CUDA-backed recordings; 612 committed frames. Every run uses a dedicated leased worker and enables the reference-recording read guard. 17 timestamps at 0.25 s spacing per run. FULL calls below include initialization, periodic refresh and fallback. Counts aggregate paths over frames, not unique topologies. No generalized speedup claim.

| Scenario / method | FULL calls | Reused | Missing | Matched b NMSE | Channel NMSE | FULL median ms | Method median ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| p3-stationary-free-refit-k4 | 5 | 12 | 0 | 2.785e-09 | 2.785e-09 | 24.021 | 11.842 |
| p3-stationary-free-distance-k4 | 5 | 12 | 0 | 0 | 2.06e-15 | 24.021 | 11.262 |
| p3-moving-free-refit-k4 | 5 | 24 | 0 | 1.007e-09 | 1.007e-09 | 55.398 | 11.555 |
| p3-moving-free-distance-k4 | 5 | 24 | 0 | 3.571e-09 | 3.571e-09 | 55.398 | 11.559 |
| p3-planar-motion-refit-k4 | 5 | 24 | 0 | 2.447e-09 | 2.496e-09 | 60.154 | 14.189 |
| p3-planar-motion-distance-k4 | 5 | 24 | 0 | 2.243e-05 | 2.52e-05 | 60.154 | 12.601 |
| p3-finite-exit-refit-k4 | 5 | 19 | 0 | 2.371e-10 | 2.145e-10 | 63.052 | 19.096 |
| p3-finite-exit-distance-k4 | 5 | 19 | 0 | 3.268e-05 | 3.441e-05 | 63.052 | 12.348 |
| p3-los-obstruction-refit-k4 | 5 | 7 | 1 | 1.004e-08 | 0.08333 | 45.999 | 14.328 |
| p3-los-obstruction-distance-k4 | 5 | 7 | 1 | 0 | 0.08333 | 45.999 | 13.420 |
| p3-los-obstruction-refit-no-refresh | 1 | 5 | 6 | 1.315e-08 | 0.5 | 45.999 | 11.925 |
| p3-reflection-blocker-refit-k4 | 7 | 3 | 2 | 1.392e-10 | 0.3482 | 66.889 | 14.237 |
| p3-reflection-blocker-distance-k4 | 7 | 3 | 2 | 5.281e-19 | 0.3482 | 66.889 | 32.156 |
| p3-reflection-blocker-refit-no-refresh | 1 | 4 | 6 | 1.087e-09 | 0.8878 | 66.889 | 11.393 |
| p3-los-birth-refit-k4 | 5 | 9 | 0 | 1.092e-08 | 1.092e-08 | 58.258 | 11.989 |
| p3-los-birth-distance-k4 | 5 | 9 | 0 | 0 | 8.08e-15 | 58.258 | 11.673 |
| p3-los-birth-refit-no-refresh | 1 | 0 | 13 | undefined | 1 | 58.258 | 10.688 |
| p3-urban-los-refit-k4 | 5 | 12 | 0 | 5.153e-08 | 5.153e-08 | 209.904 | 55.365 |
| p3-urban-los-distance-k4 | 5 | 12 | 0 | 2.435e-07 | 2.435e-07 | 209.904 | 39.964 |
| p3-urban-reflections-refit-k4 | 17 | 0 | 0 | 0 | 0 | 258.759 | 314.688 |
| p3-urban-reflections-distance-k4 | 17 | 0 | 0 | 0 | 0 | 258.759 | 371.013 |
| p3-urban-reflections-full-repeat | 17 | 0 | 0 | 0 | 0 | 258.759 | 386.196 |
| p3-urban-heldout-los-refit-k4 | 5 | 12 | 0 | 1.394e-07 | 1.394e-07 | 224.392 | 31.233 |
| p3-urban-heldout-los-distance-k4 | 5 | 12 | 0 | 2.84e-07 | 2.84e-07 | 224.392 | 40.737 |

Medians cover frames 1?16, including refreshes. Initial solve, initialization and entire-frame sums are separately recorded in validation.json. Component medians do not sum to total medians. Some timings differ substantially even for repeated FULL runs: these are short observations, not controlled statistical speedup estimates.

## Component measurements (REFIT, milliseconds)

| Scenario | State | Visibility build | Reconstruction | Visibility | Coefficients | Cache maintenance | Engine total | Serialize/write | Index commit | End-to-end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| p3-stationary-free | 0.393 | 0.017 | 0.098 | 0.130 | 0.204 | 0.136 | 1.574 | 3.209 | 5.717 | 11.842 |
| p3-moving-free | 0.572 | 0.012 | 0.094 | 0.171 | 0.294 | 0.209 | 1.635 | 2.891 | 4.937 | 11.555 |
| p3-planar-motion | 0.578 | 0.091 | 0.488 | 1.260 | 0.686 | 0.605 | 4.520 | 3.152 | 5.259 | 14.189 |
| p3-finite-exit | 0.587 | 0.095 | 0.211 | 0.166 | 0.281 | 0.209 | 4.252 | 3.285 | 5.478 | 19.096 |
| p3-los-obstruction | 0.589 | 1.315 | 0.020 | 0.049 | 0.000 | 0.037 | 3.256 | 3.373 | 5.587 | 14.328 |
| p3-reflection-blocker | 0.669 | 1.107 | 0.000 | 0.000 | 0.000 | 0.000 | 3.958 | 2.947 | 5.830 | 14.237 |
| p3-los-birth | 0.628 | 1.172 | 0.035 | 0.083 | 0.133 | 0.097 | 2.466 | 3.232 | 5.529 | 11.989 |
| p3-urban-los | 22.498 | 12.140 | 0.183 | 0.378 | 0.297 | 0.243 | 40.240 | 5.238 | 8.985 | 55.365 |
| p3-urban-reflections | 14.724 | 7.321 | 1.084 | 1.579 | 0.730 | 0.757 | 302.498 | 3.254 | 5.698 | 314.688 |
| p3-urban-heldout-los | 11.884 | 8.169 | 0.140 | 0.252 | 0.205 | 0.161 | 22.068 | 3.157 | 6.334 | 31.233 |

## Important limitations

Urban one-reflection REFIT performs 17 full solves and reuses zero paths because the grazing guard forces fallback. Its matched NMSE of zero is fresh Sionna agreement, not proof of independent urban reflection reuse. Its median is slower than the paired FULL run. Urban LOS-only cases are separately restricted, with 5 solves and 12 reused paths.

The same-seed urban FULL repeat matches all paths and coefficients in this pilot. Seeds 37 and 173 each returned 3 paths at all 17 timestamps. These observations do not establish solver completeness or broad seed independence. The held-out case changes receiver motion on the same Indiranagar geometry; it is not held-out geography.

The no-refresh birth fixture misses all 13 newly available reference paths. Its matched-coefficient NMSE is undefined because there are no matched paths; channel error still exposes the failure. K=4 recovers at frame 4 in this fixture, while obstruction/restoration still has one missed reference path and reflected-segment obstruction has two missed paths. Periodic refresh bounds opportunities for discovery, not guaranteed completeness.

Full per-frame pairings, received powers, errors, null reasons and timing breakdowns: `validation-20261206T164652Z/*-comparison.json`. Raw immutable outputs: `data/research-runs`.
