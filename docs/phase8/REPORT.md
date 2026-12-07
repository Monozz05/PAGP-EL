# Phase 8 implementation and scientific report

The expanded Bengaluru digital twin is implemented locally. This milestone adds scale, rendering and workload evidence; it does not extend the validated electromagnetic model or claim research novelty. Phase 9 has not begun. Final verification passed; see STATUS.md.

## Geography and geometry

B2 is `bengaluru-indiranagar-1200`, centred at 12.9738 N, 77.6405 E. Official OpenStreetMap map API data was acquired on 7 December 2026; raw XML, normalized JSON, request, timestamp and SHA256 are retained in `data/raw/indiranagar-b2`. Data is credited to OpenStreetMap contributors under ODbL (https://www.openstreetmap.org/copyright). Core operation uses the local assets without tokens, imagery or paid APIs.

The central analysis square is 1000 x 1000 m. RF selection is 1200 x 1200 m, within a 1250 m acquisition. Whole intersecting buildings remain intact; the enclosing ground is 1279 x 1278 m. There are 3,157 buildings, 562 road segments, 3,922 canonical meshes, 19,818 connected planar RF surfaces, 41,406 electromagnetic triangles, 13,676 additional visual surface triangles and 41,200 vertices. All 197 shared B1 building rings match. B1's original geometry and recordings remain unchanged.

Two buildings have unverified height tags, 507 use floor counts times 3.2 m, and 2,648 use documented class defaults. Maximum model height is 19.2 m. Materials are assumed homogeneous ITU concrete except explicit brick tags; these are not measured facade properties. Flat terrain, inferred road widths and 1.5 m pavements, missing vegetation/interiors and finite boundaries are explicit limitations. The 100 m selection buffer is not demonstrated boundary convergence. Mesh dimensions, source exclusions and exact byte counts are in GEOGRAPHY.json. Raw XML is 5,814,530 bytes, normalized OSM 4,173,690 bytes and canonical scene JSON 14,533,534 bytes.

ENU is right-handed in metres; browser mapping is (E,U,-N). B1/B2 share an origin; independent ECEF origin conversion is tested. Complete building shells and stable face identities are retained in all rendering presets. Loaded float32 coordinates are checked exactly, with a 1 mm absolute ceiling. A discovered PLY decimal-midpoint issue was fixed by casting to float32 before nine-digit serialization. A regression test covers both sides of a midpoint. No path matching or grazing tolerance was relaxed. Original failed evidence is retained.

## Application and rendering

React/TypeScript/Three.js/R3F remain the primary frontend. Large-scene buildings and facades use 160 m spatial chunks, frustum culling and stable face picking. Decorative windows use distance visibility (Balanced 400 m, Ultra 700 m); Performance omits them. Geometry disposal, instanced vehicles, batched paths, demand rendering, bounded playback and selective labels remain active. Camera framing, far range and fog scale with the scene. Scene summaries avoid loading full geometry for library listings. Coverage uses bounded 16,384-cell geometry-mask batches and cached textures. Presentation controls never change electromagnetic calculations.

Actual browser measurements use Chromium at 1440 x 1000 on AMD integrated ANGLE, separately from the RTX 3060 Laptop scientific GPU. The isolated headless B2 load took 1.679 s. Orbit callback median/p95 intervals were Performance 6.7/8.6 ms, Balanced 7.0/9.7 ms, Ultra 8.5/12.7 ms; headed intervals were 8.0/12.2, 9.5/13.5 and 10.8/15.4 ms respectively. These are callback intervals, not guaranteed visible display FPS. Draw calls were 96/126/126 in the recorded view. Idle rendering produced zero frames. Repeated B1/B2 switching returned geometry counts to 32/96/32/96. Actual evidence is in isolated-renderer/renderer.json and headed/renderer.json; repeated regression runs can differ. During the final live B2 coverage job, the camera command took 42.56 ms and 131 renderer callbacks had median/p95 intervals 11.2/17.35 ms. The map completed (33.665 s worker total) and the identical request reused its saved result; see screenshots/live.json.

## Motion and workload scope

There are 175 collision-screened routes, including 12 appended turns through actual noded road intersections. Source roads, vehicle dimensions and swept-clearance checks are retained. Heading follows piecewise-linear trajectories; this is not a validated traffic flow, steering or driving-behaviour model. Presets cover B1 4/2 and 8/4 receiver/vehicle populations and B2 16/8, 32/8 and 64/8, plus matched B2 4/2, an explicit LOS-only ablation, intersection and obstruction cases. Application caps are 64 receivers and 16 vehicles; the maximum evaluated population is 64/8, not a measured hardware maximum. 128-256 receivers are not advertised as supported.

A recorded B2 intersection turn completed 21 frames. The B2 obstruction case completed 17 frames: one LOS and four reflections before frame 6, no supported paths during frames 6-10, and restoration from frame 11. These are genuine full Sionna recomputations. Vehicle/receiver poses and paths share authoritative timestamps; interpolation remains visual-only and cannot create scientific paths.

Point-link runs support one transmitter. Native coverage supports up to four independently powered transmitters; two were measured on B2. There is no interference, cellular handover or network-throughput model.

## Scientific and computational evidence

The existing FULL, REFIT, DISCOVER, ROUND_ROBIN and frozen ADAPT methods execute on B2. Custom CUDA accelerates visibility predicates, not coefficients or the complete ray tracer. Scalar ambiguity resolution, canonical identities, count budgets, strict capacity failures, global FULL fallback, cos(incidence)>=0.2 and the 1 mm comparison gate remain intact. Offline reference comparison is isolated from algorithm decisions.

The main pilot contains 42 runs/210 frames; the geometry-size pair adds nine runs/45 frames; the explicit LOS ablation adds three runs/15 frames. Across 23 same-method CPU/CUDA pairs and 115 matched frames there are zero differences in the checked scientific paths, coefficients, delays, state/cache/scheduler and provenance fields. Independent filtered/exhaustive catalogue checks agree on three B2 links; one near link accepts five paths without fallback. The incorrectly typed initial catalogue probe is explicitly excluded and preserved.

Reflective B2 workloads mostly require FULL at every frame because of conservative urban grazing uncertainty. Zero FULL-relative error in these runs is not proof of successful reuse. The LOS-only ablation commits four incremental frames after one FULL, with channel NMSE 1.5744109050097988e-7 against the independently recorded LOS-only FULL. This does not establish reflected-path acceleration or physical-world accuracy.

| B2 workload | FULL mean frame s | ADAPT CPU mean frame s | ADAPT CUDA mean frame s |
|---|---:|---:|---:|
| 4 receivers / 2 vehicles | 2.3562 | 2.1485 | 2.0786 |
| 16 / 8, repeat 0 | 2.6265 | 2.9391 | 2.7305 |
| 16 / 8, repeat 1 | 2.6631 | 2.5680 | 2.6804 |
| 32 / 8 | 2.8478 | 2.7501 | 2.9104 |
| 64 / 8 | 3.5610 | 3.0896 | 3.2621 |
| 16 / 8, LOS-only | 1.9954 | 0.8134 | 0.5925 |

All frame means include fallback and first-frame work; process initialization is separate. B2 worker processes generally took 40-59 s for five-frame runs. The matched 4/2 FULL process took 45.176 s on B2 versus 7.702 s in the first B1 run. Geometry setup and mandatory FULL dominate. Short pilots with one or two repeats are not publication-scale statistical evidence; timings are not isolated from all system activity.

In the B2 visibility microbenchmark, median vectorized CPU predicate versus CUDA predicate-call times (including per-call transfer, with static geometry already uploaded) were 0.730/0.265 ms for one segment, 5.264/0.962 ms for eight and 21.753/2.879 ms for 32, with zero categorical mismatches. Seven measured repetitions follow two warmups. Scalar ambiguity resolution is checked for correctness after these timed predicate calls; it is not included in these microbenchmark ratios. Transfer, allocation and kernel timings are retained separately. Complete research-frame timings do include resolution and fallback. Empty workloads have no meaningful acceleration claim. Microkernel ratios do not imply end-to-end gains; B2 32/64 receiver ADAPT CPU/CUDA frame ratios were approximately 0.945/0.947. There is no validated universal crossover or AUTO backend policy.

The main pilot monitor collected 152 samples: maximum observed worker RSS 725.363 MiB and device-wide NVIDIA memory 387 MiB. Sampling can miss peaks and device-wide values are not per-worker allocations. These samples exclude later coverage jobs. Custom buffers remain capacity-bounded; the benchmark reported zero reserved pool bytes after close. No intentional out-of-memory experiment or hardware-maximum claim was made.

## Coverage

Genuine native Sionna RadioMapSolver maps cover the 1 km square at 10, 5, 2 and 1 m cells (through 1,000,000 cells), 100k/500k/1M samples per transmitter, receiver heights 1.5/5 m, two transmitters and recorded frames 0/2/4. Synchronized native solves were approximately 0.6-1.0 s in the initial matrix; complete processes took 28-50 s including import, masks, statistics and persistence. Snapshot reruns took 32.5-41.6 s. Exact measurements are in coverage-measurements.json and timestamped execution reports.

The million-cell artifact occupies 34,064,225 bytes including its scene snapshot and arrays. Its 10,701 positive estimates are not ray-hit counts; 563,050 cells pass the outdoor footprint mask. Sparse zero estimates do not prove physical absence. Masks exclude footprint-intersecting cells by analysis convention. These are noncoherent spatial averages for an ideal matched receiver, not coherent vertical-SISO point channels. Sample-count timings are not convergence evidence. No tiled map stitching, incremental coverage or per-frame automatic map generation is claimed.

The initial moving snapshot frame 2 failed the exact coordinate gate; no failed map was accepted. Serialization was corrected and all three snapshots rerun under fresh IDs. The original driver had returned zero after recording a failed state; it now exits nonzero. All completed arrays checked are finite. Repeated frame-0 maps differ by at most 5.684e-13 linear gain (relative L2 2.513e-7); native accumulation is not bitwise repeatable. Snapshot 2/4 changed 324/321 cells versus frame 0, but those counts alone cannot isolate vehicle effects from numerical accumulation. See snapshot-comparison.json. Cached source states, raw linear gains and independent transmitter powers are preserved.

## Reliability, limitations and reproduction

An owned worker was terminated after three frames; restart marked the partial run failed without altering its committed prefix, and a fresh nine-frame CUDA run completed. Coverage lease-wait cancellation, fresh computation, replay after restart and owned-worker termination recovery passed. No unrelated process was stopped. CPU/CUDA results, cache cleanup and scientific failures remain visible.

Limitations are estimated geometry/materials, finite boundaries, sparse stochastic coverage, expensive setup, mostly mandatory reflective FULL fallback, short performance pilots, integrated-browser/discrete-science GPU separation, application population caps and unvalidated more complex physics. No calibrated RF truth, unverified incremental multibounce, diffraction, Doppler or universal GPU speedup is claimed.

Run from the project root in PowerShell:

```powershell
.venv\Scripts\python.exe -m wave_twin serve --port 8010
# In a separate terminal:
npm.cmd run dev -- --port 5174 --strictPort
# Software verification:
.venv\Scripts\python.exe scripts/verify.py
# Browser verification (starts its own local API; stop CLI recording workers first):
npm.cmd run test:browser
# Exact cached geographic rebuild without rewriting canonical assets:
.venv\Scripts\python.exe scripts/phase8_reproduce.py
# Fresh scientific pilots (each creates timestamped output):
.venv\Scripts\python.exe scripts/phase8_pipeline.py
.venv\Scripts\python.exe scripts/phase8_geometry_pair.py
.venv\Scripts\python.exe scripts/phase8_los_pair.py
.venv\Scripts\python.exe scripts/phase8_coverage.py
.venv\Scripts\python.exe scripts/phase8_kernels.py
.venv\Scripts\python.exe scripts/phase8_inventory.py
```

Do not run normal API supervisors against CLI-owned recording roots. See README for the verified application launch command and environment. Cached acquisition/scene generation is documented in scripts/phase8_acquire.py. Re-running fixed-ID baseline/dynamic commands requires a new ID; never replace prior evidence.

Source changes and preserved artifact hashes are inventoried in source-inventory.json and preservation-verification.json. Actual images/video are catalogued in SCREENSHOTS.md. Full test evidence is linked in STATUS.md. The recommended next milestone is user-authorized application refinement and longer, controlled evaluation of setup cost and conservative fallback; Phase 9 remains unstarted.
