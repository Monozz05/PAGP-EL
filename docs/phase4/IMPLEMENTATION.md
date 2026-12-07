# Phase 4 implemented discovery

The supported physics remains SISO global-vertical isotropic antennas, LOS and one static planar 0.1 m air/slab/air reflection at 3.5 GHz. Moving RF cuboids can obstruct paths. See the unchanged [electromagnetic conventions and gates](../phase3/ELECTROMAGNETICS.md). Numerical agreement with Sionna is not physical-world validation.

## Per-frame lifecycle

`incremental.RefitEngine` owns the current topology cache. DISCOVER first reconstructs and validates its cached paths using the current authoritative endpoints and vehicle geometry. Mandatory initialization, periodic/explicit refresh, unsupported cached interactions, uncertainty or capacity handling trigger one FULL solve. Otherwise `discovery.SurfaceCatalogue.search` independently evaluates direct LOS for each configured pair and enumerates static single-reflection candidates. It never reads a paired recording or invokes a solver to supply a candidate.

For surface origin o and unit normal n, let d_t=(t-o)·n, d_r=(r-o)·n and image t'=t−2d_t n. The candidate point is `q=t'+[d_t/(d_t+d_r)](r−t')`. The existing `topology.reconstruct` checks sidedness, degeneracy, incidence, reflection law, plane and finite connected-face membership. `Visibility.validate` checks both segments against authoritative triangles, with intended reflection-endpoint exclusions only. The existing independent float64 coefficient implementation then computes distance, delay, finite-slab polarization response and complex baseband b. There is no second electromagnetic formula or fitted correction.

Accepted, nonduplicate paths enter the cache with `state=discovered` and `coefficient_source=numpy_physics`. Continuing paths remain `reused`. Unsupported/uncertain search outcomes trigger FULL; all attempted incremental outputs are discarded and counted separately. Fresh FULL output is never counted as independent discovery. Blocked grazing candidates can be rejected geometrically; a visible grazing candidate cannot be accepted and requests FULL. Production incidence guard remains cos(theta)>=0.2.

## Catalogue and search modes

The static catalogue retains canonical scene/version, object, material, plane, connected triangles, normal and AABB. Moving shapes are excluded. Disconnected coplanar buildings are not merged; triangulation seams inside a connected face preserve a single topology. Material support is checked using the existing `itu_slab` table. The catalogue and static visibility arrays are built once per engine; only moving visibility geometry is rebuilt. Configuration mutation raises an error and clears caches/history rather than silently using stale geometry. The existing scene/version hashes bind every recording.

| Mode | Enumeration and scope |
|---|---|
| exhaustive | Every static surface per pair; all canonical checks. CPU correctness reference for this geometric model only. |
| filtered | Vectorized sidedness and image-point/AABB rejection; remaining candidates undergo identical canonical checks. |
| bounded | Same conservative filter, then ascending image path length with transmitter/receiver/surface ID tie-breaks; only the configured number of reflection reconstructions. |

The filter rejects stable opposite-side configurations or intersections outside the expanded finite-surface AABB. Every valid finite-face point lies in its AABB. Near-plane/ill-conditioned cases are retained for the scalar validator. Margin is 10 micrometres plus 128 float64 eps times coordinate scale; it exceeds the face barycentric rounding allowance on the tested metre-scale controlled and 300 m urban geometry. This is not an arbitrary-scale numerical proof. Tests compare filtered and exhaustive results on randomized controlled/urban queries and 102 recorded paired frames. There is no unverified distance cutoff. Ranking is a geometric length heuristic, not verified power.

Budget counts reflection reconstruction attempts **globally per frame across all pairs**, including continuing candidates later deduplicated. LOS is independent and does not consume that budget. Enumeration/filtering still considers the full catalogue; a nominal budget is not a wall-clock limit. Exhaustive/filtered modes ignore the stored numeric budget. Truncation count and `budget_limited_candidate_search` are explicit. No ADAPT scheduler exists.

## History, provenance and diagnostics

Topology IDs use endpoints and ordered canonical surfaces/version. Deduplication compares new candidates against already validated continuing IDs and other accepted candidates. History stores first observed, last active and discovery frame; absence followed by acceptance is `restored` only while history is retained. Default history lifetime is 240 frames; storage is bounded by `max_cache_entries` (maximum 5,000), evicting oldest inactive entries first. Expired histories can be classified as newly observed; no global first-physical-birth claim is made. A FULL refresh replaces the active cache and updates observed history.

At most 64 candidate diagnostics per frame retain actual attempted vertices, source surface, rank, outcome and blocker. Counters cover all attempts; omitted diagnostic count is explicit. Candidate geometry is intermediate, including attempts later discarded for FULL. The browser renders at most one selected search candidate and its canonical surface; diagnostics default off. Rejected candidates are never inserted into active electromagnetic paths.

## Contracts and isolation

DISCOVER uses `DiscoverConfig` and research envelopes **4.0**. Existing FULL/REFIT/DISTANCE MethodConfig fields and hashes remain unchanged; old schema 3.0 recordings are readable without rewriting files. New optional lifecycle/accounting fields have backward-compatible schemas. Phase 2 remains FULL-only. JSON Schema and generated TypeScript validate API data. Frame endpoints, scene/config/method identities and output counts are checked in Python and the frontend.

The existing GPU lease and worker reference-recording read guard remain active. `discovery_metrics.py` and `comparison.py` are evaluation-only and never imported by the scientific update engine. API imports stay CPU-only. `GET /api/research/scenarios?include_discovery=true` includes new frozen scenarios. `/surface-catalogue/{scene_id}` is a bounded four-scene CPU cache for optional inspection. Library pages contain at most 100 recordings with an offset parameter and an explicit Load older recordings control. Frame caches/transport bounds are unchanged.

Comparison defaults to strict FULL pairing: identical scene, scenario, solver settings, seed, clock, entities and poses. An explicit `reference_kind=REFIT` is allowed only for DISCOVER comparison and labeled a difference from potentially incomplete REFIT, never ground truth. CLI and API add adjacent-frame event metrics. Additional unmatched paths are differences, not automatically invalid paths.

## Timing scopes and limits

Disjoint candidate stages: enumeration, filtering, ranking, reconstruction plus finite membership, visibility, coefficients and deduplication. Topology construction/diagnostic packaging/cache insertion overhead is included in `discovery_total_including_cache_insertion`. That total contains the candidate stages: do not add both. History maintenance is separate. `discarded_incremental_work_before_full` is an explanatory subtotal of attempted work, not another additive cost. Engine total is nested inside compute/write and end-to-end totals. Serialization/frame write and metadata commit are recorded. Worker import, scene initialization, catalogue and static visibility setup are separate; the latter two are subscopes of CPU engine initialization. Finite-face cost is isolated by cProfile rather than a second intrusive timer. Raw skipped candidate stages are absent; analysis assigns zero only to known stages not executed on a FULL frame.

FULL timings retain synchronized Dr.Jit evaluation from the existing adapter. These are host elapsed solve costs including native/GPU work, not CUDA kernel-event times. DISCOVER's new work is NumPy CPU work. GPU memory observations are actual worker data, not continuous telemetry. Profiling and browser rendering tests are outside the paired timing matrix.

Unknown newly appearing moving-reflector paths are not enumerated. Cached unsupported moving reflectors trigger FULL, but supported static search is not complete physical-channel discovery. No multibounce, diffraction, scattering, transmission, Doppler, coverage, custom CUDA or adaptive scheduling was added. No physical calibration or novelty is claimed.
