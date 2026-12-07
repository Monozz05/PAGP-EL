# Data contracts and coordinates
Scene/static schema v1.0 · dynamic envelopes v2.0 · Phase 2

## Implemented boundary

Source: `src/wave_twin/contracts.py`. Pydantic validates Python/API data. `wave-twin export-contracts` exports JSON Schema 2020-12; `npm run contracts` creates TypeScript types and runtime schemas. The frontend validates received JSON with Ajv. Changing a contract requires regeneration and tests; do not independently edit generated files.

| Model | Main semantics |
|---|---|
| Health | Metadata only; API GPU initialization must be false; package presence is not runtime validation |
| SceneManifest | Stable scene ID, ENU/meters, optional WGS84 origin (required for urban scenes), materials, meshes and provenance |
| Mesh | Stable ID, material reference, indexed triangles, EM/visual-only role, height/source provenance |
| SimulationFrame | Run/scene IDs, scene hash, frame index/time, carrier frequency, origin of results, purpose, authoritative entities and paths |
| PropagationPath | Endpoint IDs, ordered vertices/interactions, absolute delay in seconds, complex coefficient as real/imaginary numbers, convention and computation state |
| CompatibilityReport | Timestamp, worker PID, versions, check statuses and measured outputs; optional actual solver fixture scene/frame |
| CompatibilityResponse | Recorded report or an explicit unavailable reason |
| UrbanScene | Composes the unchanged SceneManifest with source/scene hashes, original OSM tags, object metadata, domain, statistics, diagnostics and default configuration |
| StaticConfig | One TX, 1–8 RX, 1–10 GHz, seed, depth 0–3, bounded candidate/sample budgets, fixed isotropic V antenna and LOS/specular switches |
| StaticResult | Config/hash, actual frame, path geometry/primitive checks, link metrics, versions, GPU sample and separated wall timings |
| JobStatus / RunList / SceneList | Validated asynchronous state and bounded local library listings |
| Scenario / ClockConfig / Trajectory | Immutable scenario identity; inclusive fixed timestamps; timed or constant-speed piecewise-linear routes, waits and explicit loops |
| DynamicScene / DynamicPreview | Shared static meshes/road graph; separately labeled configuration preview containing no solver paths |
| DynamicFrame / PoseState / PathEvents | Unchanged SimulationFrame plus scenario/state hashes, obstacle poses, actual path details, observed topology correspondence and timings |
| DynamicRun / FrameIndex | Contiguous committed recording prefix, per-file SHA-256/bytes, lifecycle/error, environment and timing metadata |
| FrameBatch / DynamicRunList / ScenarioList | Bounded retrieval and libraries; corrupt run listings retain explicit unavailable reasons |

Reject unknown fields, non-finite values, invalid indices/IDs, negative delays/times and nonpositive frequency. Python additionally validates cross-field semantics such as endpoint identity and coordinate agreement. JSON Schema does not encode every semantic validator; the engine/API remains responsible for those checks.

Scientific quantities use SI units. No NaN/Infinity JSON. Generic future metrics use a value plus unavailable reason; the current report's missing scene/frame is null and never a zero-valued result.

## Coordinate convention

Authoritative positions are (east, north, up) meters in a local right-handed frame. Render positions are (east, up, -north), a proper rotation with determinant +1. Apply this consistently to geometry, camera, rays and coverage. Tests verify basis vectors, round trips and distance preservation.

Geographic conversion is implemented as WGS84 geodetic → ECEF → ENU in geodesy.py, with origin, axis-distance and inverse-transform tests. OSM horizontal coordinates are projected then rounded to 1 µm. The terrain is explicitly flattened to U=0; origin altitude zero is an arbitrary reference, not Bengaluru's surveyed elevation. Rendering uses float32 coordinates and the same rigid ENU mapping; the solver adapter checks its quantization error.

Orientation is (yaw, pitch, roll) in radians, using local-to-ENU Rz(yaw) Ry(pitch) Rx(roll). Phase 2 validates planar vehicle yaw against loaded solver vertices; pitch/roll remain zero. Vehicle poses use ground anchors, while Sionna's object position is the cuboid center. Mounted receivers apply local offsets through vehicle yaw. Antenna orientation remains fixed global vertical. Renderer yaw is the corresponding positive Y rotation, tested without mirroring.

## Persistence and future extensions

Scene/config hashes are SHA-256 over sorted canonical model JSON, excluding no scientific fields. The Phase 0 SceneManifest was deliberately left unchanged so its archived hashes remain valid. New urban metadata composes it instead of changing hash semantics. Runtime compatibility evidence is atomically replaced; explicit evidence files are preserved. Actual urban results live under data/runs; controlled fixtures live under docs/initialization or docs/phase1 and cannot be imported as urban results.

Static placement and path validation remain intact. Dynamic configuration additionally validates swept routes, initial normalized endpoints, every computed pose and vehicle-mounted offsets. Each DynamicFrame is full recomputation; `reused` states are rejected. Correspondence events mean observed continuation/appearance/disappearance/ambiguity, never incremental reuse. Dynamic fixture results remain explicitly labeled and cannot be silently displayed as urban research. See [dynamic conventions](phase2/IMPLEMENTATION.md) for exact clocks, hashes, limits and transport cursors.

Recorded frame selection is authoritative. The renderer must not derive new trajectories, ray intersections, channel values or stale-path validity. Coverage results must identify the exact frame/configuration and never silently attach to a different pose.


## Research envelopes (3.0)

ResearchRequest separates physical Scenario and MethodConfig. ResearchFrame adds PathAudit, rejected CandidateDiagnostic, MethodAccounting and component timings around the unchanged core frame. ResearchRun includes method hash and actual frame solver calls. FrameComparison checks identical physical configurations and states, then reports topology/geometry matching and explicitly undefined quantities. Generated JSON schemas and TypeScript types remain authoritative. Phase 2 contracts are unchanged.

## DISCOVER envelopes (4.0)

`DiscoverConfig` extends the method union without changing old hashed MethodConfig fields. New DISCOVER runs/frames use 4.0; existing 3.0 recordings remain readable and immutable. DiscoveryStats records mode, considered/filtered/attempted/visible/accepted/duplicate/rejected counts, truncation, skipped/discarded work, bounded diagnostics and history evictions. PathAudit optionally adds first-observed/last-active/discovery-frame/type/rank; independent committed discoveries have `state=discovered`, validated geometry and NumPy coefficient provenance. FULL refresh counts remain separate.

FrameComparison adds explicit reference kind (FULL by default; REFIT permitted only against DISCOVER), discoveries/restorations, apparent reference births/misses, null-aware precision/recall, search timing and truncation. `SurfaceCatalogueData` exposes authoritative face identity/primitives/normal/AABB for optional selected-candidate inspection. See [precise metrics](phase4/METRICS.md). Regenerate schemas with the existing export-contracts and npm contracts commands; do not rewrite old raw recordings.


## Scheduled envelopes (5.0)

SchedulerConfig extends the method union with ADAPT/ROUND_ROBIN and RiskPolicy, leaving previous hashes intact. SchedulerStats binds policy SHA-256, allocation/count budget, skipped risk, refresh kind/reasons, fairness and bounded per-receiver cycle diagnostics. ResearchFrame validates executed totals, budget limits and actual FULL calls; filesystem reads verify the stored policy identity. Same authoritative geometry, ENU coordinates and coefficient convention apply.

SchedulerHistory is an evaluation-only terminal-recording response with at most 240 compact points; it contains null-aware measured cost/error and per-receiver score/allocation/backlog, not path geometry. POST compare retains FULL default; explicit REFIT, DISCOVER and ROUND_ROBIN references may compare against ADAPT with strict scenario/state checks and an incomplete-reference label. GET policies/frozen returns the versioned Phase 5 policy. GET scenarios?include_adaptive=true exposes new development/held-out presets. See phase5/IMPLEMENTATION.md.


## Phase 6 continuation

Optional `execution` extensions preserve historical research schemas 3.0/4.0/5.0 and method hashes. `ExecutionConfig` is separate from the scientific method; frame `ExecutionDiagnostics` schema 1.0 binds its configuration hash, requested/actual backend, strict flag, actual kernel work, timings, buffer sizes and explicit fallback reasons. Old recordings omit this extension and remain readable. JSON Schema/TypeScript exports add DeviceTelemetry and BenchmarkLibrary. No new physical coordinate or coefficient convention is introduced.


## Phase 7 continuation

CoverageConfig and CoverageRun use schema 7.0 independently of schemas 1-5. Coordinates remain ENU; arrays are little-endian float32 [transmitter,row,column], rows north and columns east. Metadata binds expanded bounds, source-frame identity, raw-file SHA-256, solver settings and explicit zero/missing-log semantics. JSON schemas live in contracts/Coverage*.schema.json. See phase7/IMPLEMENTATION.md.


## Phase 8 extension

Existing envelope versions and serialized hashes remain unchanged. Validation capacity expands to 64 point receivers (65 static radio entities), 16 vehicles and 1300 m coverage side lengths; the two-million transmitter-cell and four-million sample caps remain. Point links still require one transmitter. B2 shares B1's ENU origin; transform_enu explicitly handles different origins through ECEF. Summary and boundary sidecars do not alter scientific geometry identities. Fresh configuration hashes bind every new scenario.
