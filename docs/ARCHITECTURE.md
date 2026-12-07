# Architecture
Fresh design · Phase 1 · 2026-12-06

## Local boundaries

```mermaid
flowchart LR
  Scene[Versioned local scene] --> Engine[Python research engine]
  Scene --> Renderer[Three.js / React Three Fiber]
  CLI[Independent CLI] --> Worker[Leased GPU worker process]
  API[FastAPI control plane] --> Jobs[Bounded local job coordinator]
  Jobs --> Worker
  Worker --> Engine
  Engine --> Results[Immutable results and frame recordings]
  Results --> API
  API --> Renderer
```

The implementation is a single Python package plus one frontend workspace, not microservices. NumPy holds CPU correctness references; Sionna RT/Mitsuba/Dr.Jit and CuPy are optional GPU dependencies. Keep the API and package imports free of GPU initialization.

Static/compatibility workers remain short-lived subprocesses with the OS-backed GPU lease. Phase 2 adds a persistent worker for an entire dynamic run, retaining the scene and solver between full-recomputation frames. CLI timeouts terminate and wait for children. This coordinates WAVE TWIN workers using the same lock; it cannot reserve the GPU against unrelated applications.

The API exposes scene discovery/loading and static job submit/status/cancel/result routes, plus health and compatibility evidence. A single supervisor permits one active child and three queued jobs. GPU ownership also requires the shared process lease. Jobs time out at 180 s; cancellation stops/waits for the child before reporting cancellation. Restart marks interrupted jobs failed. Results are atomic and immutable; no automatic solve occurs on page load. UI polling is bounded to one status request per 900 ms while active; static results need no WebSocket stream.

## Project layout

| Path | Responsibility |
|---|---|
| src/wave_twin | Contracts, CPU references, API, CLI, lease, worker and compatibility adapters |
| src/wave_twin/kernels | CUDA C++ source compiled by NVRTC in the worker |
| frontend/src | Workstation shell, runtime contract validation, coordinate adapter, renderer |
| contracts | Generated JSON Schema; Python models are authoritative |
| frontend/src/generated | Generated types and runtime schema copies |
| tests / frontend/e2e | CPU/API/ownership and real-browser validation |
| .runtime | Regenerable local state and latest compatibility evidence |
| docs/initialization | Preserved measurements, logs, screenshots and installation evidence |
| data/raw, data/scenes, data/runs | Cached original OSM, authoritative urban assets and immutable research results; separate from fixtures |
| docs/phase1 | Urban validation, sampling pilot, benchmark samples, tests and actual screenshots |
| src/wave_twin/dynamic_* / motion.py / path_tracking.py | Dynamic contracts, deterministic poses, persistent FULL session, recording storage, jobs, API and observed correspondence |
| data/scenarios / data/dynamic-runs | Saved scenarios and complete/partial checksummed frame recordings |
| frontend/src/Dynamic* / playback.ts / vehicle-geometry.ts | Scenario editor, bounded replay, vehicle instances, exact state display and follow cameras |
| docs/phase2 | Controlled dynamic checks, urban recordings, lifecycle tests, performance and screenshots |

## Rendering and state

React 19 pairs with R3F 9; this pairing is documented by the renderer maintainers. [R3F installation](https://r3f.docs.pmnd.rs/getting-started/installation). TypeScript 5.9.3 was selected because the observed TypeScript 7 release exceeds the installed lint integration's supported range.

The urban viewport consumes canonical ENU meshes, batches by surface/material with per-face source IDs, and merges decorative windows/road markings into shared buffers. It uses frustum culling, demand rendering, explicit disposal, selected labels and capped DPR. LOS and reflected paths use separate batched wide-line buffers; interaction points share one buffer. Phase 2 adds instanced procedural vehicles, authoritative receiver poses and optional explicitly labeled visual interpolation with paths hidden. [R3F performance guidance](https://r3f.docs.pmnd.rs/advanced/scaling-performance).

Performance/Balanced/Ultra cap DPR at 1/1.5/2, respecting device DPR. Performance omits facade decoration and shadows; Balanced/Ultra support 1024/2048 shadow maps. Dynamic playback optionally lowers DPR after sustained slow render callbacks. Camera/quality controls never alter physics. Spatial LOD and parsing workers remain deferred until larger measured workloads justify them.

React manages discrete workspace/frame selection; Three.js updates presentation transforms imperatively. Frame retrieval has one in-flight request, at most three cached frames / 12 MiB, and separate current/next bounded display references. New seek requests supersede previous fetches. Complete records remain on disk even when live monitoring displays only the latest frame. Requested timeline position is separate from the last fully loaded scientific frame.

## Scientific and job boundaries

A versioned scene is shared by solver and renderer. The static adapter exports canonical triangles in ENU PLY without reordering, excludes visual-only meshes, verifies loaded GPU float32 coordinates against source and maps runtime shape IDs back to stable mesh/primitive IDs. A result binds scene/config hashes, seed, fixed antenna/model settings, versions, GPU identity, initial/steady/extraction timings and absolute-delay carrier-baseband coefficients. Export is capped at 5,000 valid paths and fails explicitly if exceeded.

Planned coverage will use a separate explicit asynchronous job, keyed by scene/pose/material configuration, solver and stochastic settings, transmitters, frame, extent, resolution and receiver height. Cache numerical arrays and render textures; opacity/color changes must not trigger simulation. Complete coverage computation is outside Phase 2.

Static jobs retain their existing lifecycle. Dynamic jobs have a bounded supervisor queue, atomic manifests, committed frame prefixes and cooperative frame-boundary pause/resume/cancel. Pull-based progress/availability events create no broadcast backlog; frame ranges are capped at two. Interrupted runs are failed explicitly on restart while committed frames remain replayable. The shared lease prevents concurrent workers from corrupting GPU state. A competing static/dynamic request can fail explicitly as GPU-busy; queues are not a multi-process scheduling service. See [dynamic implementation](phase2/IMPLEMENTATION.md) and [Phase 2 evidence](phase2/REPORT.md) for timing/timeout semantics and measured limitations. The browser and Sionna adapters are recorded independently.


## Phase 3 extension

Independent electromagnetics/topology/incremental modules feed a dedicated leased research_worker. Schema 3.0 research storage and /api/research are separate from accepted Phase 2 recordings. The bounded supervisor accepts storage/worker adapters; its defaults retain the dynamic workflow. Offline comparison is isolated from the evaluated worker. The React research workspace consumes authoritative recorded frames and reuses CityViewport/DynamicObjects. See phase3/IMPLEMENTATION.md.

## Phase 4 extension

`discovery.py` contains the deterministic static surface catalogue and exhaustive/filtered/bounded search. The existing engine validates continuing cache entries and inserts independently accepted discoveries. Static visibility arrays are reused; moving arrays remain current. `discovery_metrics.py` is strictly post-recording evaluation and is not imported by workers. Optional catalogue inspection is CPU-only. The same leased worker, local storage and bounded frame transport are retained. Research library pages are capped at 100 records; older records are explicitly requested. See [implementation and timing boundaries](phase4/IMPLEMENTATION.md).


## Phase 5 integration

The existing RefitEngine delegates scheduled candidate search to ScheduledCatalogue, which shares SurfaceCatalogue geometry/visibility/physics. adaptive_contracts defines policy and diagnostics; adaptive_scenarios separates development/new held-out motion. No GPU imports or reference readers enter these modules. Global FULL stays in the leased worker. adaptive_metrics/history and comparison remain API/offline CPU evaluation modules. Policy controls, RiskMarkers, SchedulerInspector and AdaptiveCharts extend the existing R3F research workspace with bounded actual data; renderer and physics remain independent. See phase5/IMPLEMENTATION.md.


## Phase 6 continuation

Phase 6 adds an optional visibility factory to the independent engine and a leased worker-owned `gpu.Backend`. Scientific method selection remains orthogonal to execution selection. Original scalar CPU, vectorized CPU and custom CUDA predicates share canonical scalar ambiguity/endpoint resolution. Static device triangles persist; dynamic geometry updates separately. The CPU-only API serves validated recorded benchmark summaries and throttled device-wide nvidia-smi telemetry. See [implementation](phase6/IMPLEMENTATION.md).


## Phase 7 continuation

Coverage uses CPU-only contracts/storage/API, a DynamicJobs supervisor and a dedicated GPU-leased RadioMapSolver worker. Static and recorded posed snapshots are immutable; binary arrays and small metadata are separate. The frontend reuses canonical city geometry through a bounded scene-identity cache and uploads a single discrete coverage texture. See phase7/IMPLEMENTATION.md.


## Phase 8 extension

B2 uses the same physical manifest/PLY adapter and independent research workers. Library summaries avoid loading full scenes before selection. Static render batches are split spatially at 160 m; decorative facades use distance-dependent visibility, while complete buildings and identities remain. Large radio-map masks process 16,384 cells per GEOS batch without altering mask semantics. See phase8/AUDIT.md and STATUS.md for measured implementation status.
