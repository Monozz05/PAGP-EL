# WAVE TWIN — Target architecture recommendation
Date: 2026-12-06. **Provisional design, not implemented or benchmarked.** Source and rev.3.1 are unavailable.

## Decision

Use a local-coordinate Three.js/React Three Fiber viewport as the leading candidate for the requested offline engineering workspace. This is requirements fit, not measured superiority to Cesium. Final selection requires the controlled comparison in PERFORMANCE_BASELINE.md using recovered authoritative geometry.

Prefer architecture B if recovered backend and research code validate. Keep architecture A open if Cesium can satisfy the same requirements. Do not expand to architecture C without a reproducible backend/engine blocker. Optional Cesium geography must not be required by the primary workspace.

React Three Fiber documents demand-driven rendering, manual invalidation, resource reuse, instancing, LOD and adaptive pixel ratio; those capabilities support the proposed evaluation, but its examples are not WAVE TWIN benchmarks. [Official performance guide](https://r3f.docs.pmnd.rs/advanced/scaling-performance).

## Boundaries and source of truth

```mermaid
flowchart LR
    Assets[Versioned scene and provenance] --> Engine[Independent Python engine and CLI]
    Assets --> View[Local 3D renderer]
    CLI[Research CLI] --> Lease[GPU ownership and worker]
    API[FastAPI control and jobs] --> Lease
    Lease --> Engine
    Engine --> Store[Recorded frames and numerical results]
    Store --> API
    API -->|Versioned frames and job status| View
```

Retain existing validated implementations when recovered. One local backend, an isolated GPU worker under a lease shared with CLI jobs, and local results storage are sufficient starting boundaries. The API/control process must not initialize CUDA. A lease must cover initialization through cleanup and handle cancellation/crashes; browser GPU usage is outside that lease and needs independent measurement.

Sionna's installation documentation distinguishes RT from PHY/SYS and delegates RT requirements to Mitsuba/Dr.Jit. Recover and validate the project's actual pinned environment before selecting versions or platform changes. A driver version alone does not validate the stack. [Official installation guidance](https://nvlabs.github.io/sionna/installation.html).

## Authoritative scene contract

One versioned scene manifest feeds the solver and visualization: scene/content hashes, meters, ENU origin/datum, explicit transforms, stable object/primitive/material IDs, mesh buffers, EM interaction flags, source licenses and provenance. Immutable geometry changes invalidate dependent results.

Existing asset importability is unknown. Inspect actual formats, transforms, mesh counts and material assignments. Convert only through a reproducible adapter preserving IDs and solver geometry; validate matching bounds and sample vertices. Rendering simplification must not silently become EM geometry. Keep decorative roads, pavements and visual detail explicitly marked as visual-only unless present in solver geometry.

Use local coordinates with a documented right-handed mapping. One candidate is render (x,y,z) = (east,up,-north); apply the same proper rotation to objects, rays, coverage and camera, and test it against basis vectors and known points. This is a future convention, not a correction to uninspected existing code.

Bengaluru footprints and heights need source attribution. Unknown heights remain unknown; any permitted inferred height must be labeled and retained in provenance. Do not label a procedural city as geographic reconstruction.

## State, playback and coverage

Engine frames carry schema version, run/scene IDs, frame index, simulation time, entity poses, actual path vertices/interactions and engine-reported lifecycle/reuse/invalidation state. Missing fields remain unavailable with reasons. Separate research timings from transport and browser metrics.

Maintain a bounded live buffer and chunked indexed recordings. A single selected frame controls vehicles, receivers, rays, metrics and coverage. Play/pause/reset/seek/speed operate on simulation timestamps. Start with discrete authoritative poses; do not invent interpolation or independent vehicle motion. Camera-follow follows the selected entity. Never combine rays from one frame with objects from another.

Coverage is an explicit asynchronous job: queue, progress, cancellation, failure and completed immutable result. Cache keys include scene/material/solver configuration, run and frame geometry, transmitters/frequency, grid bounds/resolution, receiver height and stochastic settings. Cache numerical arrays and provenance; render a texture with adjustable opacity and color limits, excluding no-data cells. Visual recoloring does not rerun the solver. High-resolution coverage does not run automatically per frame.

## Workspace and rendering

React/TypeScript/Vite remain candidates pending manifests. Use Zustand for narrow view-state subscriptions and TanStack Query for request/job state if justified; do not duplicate frame buffers across them. Tailwind/shadcn are optional presentation choices, not research dependencies.

Keep the city central, with collapsible entity tree and contextual inspector, fixed playback strip, selected-only labels, path/material/layer filters and clear loading/error/N/A states. Include perspective, top, street-level and follow cameras. Organize Overview, Scene Studio, Simulation Lab, Coverage Analysis, Method Comparison, Experiments, Results, GPU Profiler, Library and Settings as views sharing the same contracts.

Batch static geometry by material/spatial region while retaining picking IDs; instance repeating objects, use typed-array geometry and batched path segments, cull/LOD visual detail, dispose resources on replacement, and invalidate idle rendering only when needed. Profile parsing before introducing workers; bound memory and throttle charts/telemetry independently of frame arrival.

| Preset | Initial policy to evaluate |
|---|---|
| Performance | Lower pixel-ratio cap, shadows off, reduced decorative LOD, selected labels |
| Balanced | Moderate pixel-ratio cap, limited shadows, adaptive decorative LOD |
| Ultra | Higher cap and optional shadows/effects within measured VRAM budget |

Presets must never alter solver inputs or computed rays. Limits and frame-rate targets require RTX 3060 Laptop measurements, including simultaneous CUDA work. No FPS promise is made.

