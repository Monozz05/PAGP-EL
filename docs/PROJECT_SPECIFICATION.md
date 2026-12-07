# WAVE TWIN V2
Fresh project specification · 2026-12-07 · Phase 4

## Objective and scope

Build a local GPU-accelerated wireless digital twin for Bengaluru urban environments. Proposed research title: **Topology-Aware Incremental GPU Ray Tracing for Dynamic Urban Wireless Digital Twins**. This is an independent design; no old method definitions or rev.3.1 contracts apply. The historical docs/rebuild directory records the initially empty workspace and is superseded by these documents.

The final product couples a central, navigable 3D city with an independently executable research engine. It must support real building footprints, documented heights, roads/pavements/intersections, material inspection, configurable transmitters/receivers, authoritative receiver/vehicle motion, computed rays and interactions, signal metrics, coverage, playback and replay.

The workstation will offer Overview, Scene Studio, Simulation Lab, Coverage Analysis, Method Comparison, Experiments, Results, GPU Profiler, Project Library and Settings. Add these with working capabilities, not empty navigation destinations.

## Acceptance principles

- The exact scene geometry, material assignments and object poses used for simulation are identifiable in visualization. Visual-only details never silently enter the EM model.
- Core operation works locally after assets and dependencies are cached. No paid API, imagery service or token is required.
- All research outputs identify their solver/method, scene/configuration, versions and random seeds. Invalid/missing quantities have explicit reasons; test fixtures are segregated.
- Start with a validated full-recomputation reference. Introduce incremental methods only after their geometry and coefficient updates pass numerical tests.
- Sionna agreement is numerical validation, not measurement-based physical validation. No research novelty or speedup is claimed in Phase 0.
- Presets affect display only. Rendering FPS, simulation throughput and CUDA kernel duration are distinct measurements.
- Keep current-frame entity poses, rays, metrics and coverage aligned; recorded playback cannot invent motion.

## Milestone delivered versus future product

Phase 0 establishes the isolated environments, independent CLI, local API, process lease, CPU references, a small CUDA kernel, actual Sionna free-space compatibility, schema generation and a tested Three.js/R3F workspace. The viewport has camera controls, panel toggles, three graphics presets and an inspector for a recorded solver test link.

Phase 1 adds the real 332 × 331 m Indiranagar city, shared canonical meshes, cached OSM provenance and validated static CUDA jobs. [Phase 1 evidence](phase1/REPORT.md) is preserved. Phase 2 adds deterministic receiver/vehicle motion, validated moving RF cuboids, persistent full-recomputation workers, scenario editing, bounded live monitoring, immutable recordings, playback and entity follow. See [Phase 2 evidence](phase2/REPORT.md). Phase 3 implements conservative REFIT, DISTANCE and paired FULL comparisons; see [Phase 3 evidence](phase3/REPORT.md). Phase 4 adds independent LOS and static single-reflection DISCOVER, bounded search, restoration history and comparison metrics; see [Phase 4 evidence](phase4/REPORT.md). Coverage, adaptive scheduling and custom incremental CUDA remain future work.

## Geographic input policy

Use locally cached OpenStreetMap building footprints and roads as a candidate source, retaining raw extract, acquisition date, bounding box, source IDs, checksum and attribution. OSM data requires attribution and is distributed under ODbL; retain and review the applicable terms with each distributed dataset. [OSM copyright and attribution](https://www.openstreetmap.org/copyright).

Heights follow an explicit hierarchy: source height tag with units; levels × 3.2 m; otherwise a deterministic, documented building-class estimate. Defaults are labeled estimated, never measured. The scene retains original tags and estimation methods. Sensitivity studies remain future work. Do not describe a modeled material as surveyed unless supported by data. Derived pavements, windows and road paint are visual-only.

Choose compact, medium and large Bengaluru extracts in the asset milestone after inspecting data completeness. No footprint accuracy, building-height accuracy, or site calibration is claimed yet.

