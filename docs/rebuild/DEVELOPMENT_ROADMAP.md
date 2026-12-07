# WAVE TWIN — Development roadmap
Date: 2026-12-06. Recommendations for later implementation; **Phase 1 has not started**.

## Immediate gate: finish Phase 0 with real source

1. Obtain the existing project path/local copy, complete rev.3.1, scene assets/provenance, supported environment instructions and one small saved run. Do not use Git/GitHub. A new-project request requires a scope change and explicit resolution of missing scientific definitions.
2. Inspect actual instructions, manifests, CLI, backend/worker/lease, renderer and tests. Record file/symbol evidence; replace this audit's MISSING entries with supported classifications.
3. Use the supported environment without blanket upgrades. Execute existing type/lint/build/unit/integration checks and small lease-compliant numerical tests, recording per-command exits and test counts.
4. Trace the exact missing-geometry message, coordinate pipeline, imagery/canvas quality, coverage triggers, entity state, frame buffers, requests and cleanup.
5. Benchmark available street-canyon/B1/B2 scenes in production mode and compare renderer candidates only if necessary. Keep rendering and research timings separate.

Exit gate: actual source audited; root causes supported; baseline artifacts saved; uncertain claims explicitly listed. The current folder's emptiness blocks this gate. Supplying source permits completion of the already-authorized audit, not an automatic production rewrite.

## Exact proposed Phase 1 scope

After explicit authorization: create a local backup of production components to be changed; preserve its file inventory/checksums. Establish the shared scene/frame contract and an isolated offline renderer vertical slice against **one real authoritative scene and one actual recorded engine run**. Implement mesh/material display, engine-frame entities and rays, selection, basic camera presets, seek/play/pause/reset/speed, and collapsible panels. Keep the independent engine/CLI and working solver unchanged except for a separately justified adapter.

Acceptance: matching geometry bounds/units/IDs; correct selected-frame objects and paths; no fabricated power values; no external imagery/token needed; repeatable build; contract and browser integration checks; captured idle/navigation/replay performance with configuration. Renderer selection remains conditional until this slice is measured.

Out of Phase 1: new research methods, changes to rev.3.1 mathematics, a complete analytics suite, large experiments and claimed speedups.

## Later implementation sequence

| Stage | Deliverable | Acceptance evidence |
|---|---|---|
| 2: urban scene workflow | Scene Studio, provenance, B1/B2 import, supported heights, materials, roads/ground/pavements, base-station editing | Scene validation and EM-versus-decoration checks; edits create a new scene/config revision |
| 3: dynamic simulation | Worker lifecycle/lease repair only where needed; authoritative moving receivers/vehicles; LOS/NLOS, reflections, topology events and selective updates | Engine-derived frames; CPU/GPU numerical agreement under rev.3.1 tolerances; lifecycle/cancellation tests |
| 4: coverage | Explicit async jobs, caching, selected-frame grids, texture visualization and controls | Actual solver results; cache identity/invalidation tests; no per-frame high-resolution recomputation |
| 5: workstation integration | Overview, Simulation Lab, Comparison, Experiments, Results, GPU Profiler, Library, Settings and recorded replay | Real persisted outputs; reference-condition matching, N/A reasons, warm-up/INIT/seed accounting |
| 6: measured optimization | Batching, instancing, culling/LOD, bounded buffers, cleanup, chart throttling, demand rendering and three presets | Production browser traces, repeated scene-switch memory checks, render/CUDA contention measurements |
| 7: research validation | E1–E6 and M0/M1/M2/M3/M4a/M4b/M4c/U0/U1 only as defined by recovered rev.3.1 | Reproducible CLI runs, matching M0 conditions, raw results, numerical checks and defensible timing summaries |

No research method is implemented merely by adding a menu item or a plausible-looking ray. A new project can start with infrastructure and a real solver integration after authorization, but cannot claim preservation of an unavailable specification.

## Remaining blockers

- Existing source and rev.3.1 are not in this folder.
- No authoritative street-canyon/B1/B2 assets, Bengaluru provenance, recordings or experiment results are supplied.
- No supported Python/frontend manifests or GPU lease implementation are available.
- Browser rendering capability and CUDA runtime/solver compatibility are unverified.
- Component retain/repair/replace decisions and renderer performance comparisons need runtime evidence.

No files were deleted or production components rewritten. Future substantial changes require local backups as instructed.

