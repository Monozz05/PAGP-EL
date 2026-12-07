# Phase 8 visual evidence

All captures below come from the running local application and actual saved numerical outputs. No concept renders, AI-generated city images or fabricated telemetry are used. PNG/WebM hashes and byte sizes are in visual-inventory.json. Chromium used the reported AMD ANGLE adapter; scientific CUDA work used the NVIDIA GPU.

| Evidence | Content |
|---|---|
| [01](screenshots/01-b2-aerial.png) | Expanded B2 aerial view with whole-city framing |
| [02](screenshots/02-architectural-detail.png) | Building detail and visual-only facade windows |
| [03](screenshots/03-road-network.png) | Acquired road layout and intersections |
| [04](screenshots/04-street.png) | Street-level navigation |
| [05](screenshots/05-moving-vehicles.png) | Authoritative multi-vehicle playback |
| [06](screenshots/06-vehicle-follow.png) | Settled vehicle-follow camera |
| [07](screenshots/07-multiple-receivers.png) | Actual multi-receiver paths |
| [08](screenshots/08-genuine-propagation.png) | Genuine static propagation |
| [09](screenshots/09-rf-geometry.png) | Authoritative RF geometry |
| [10](screenshots/10-materials.png) | Material inspection mode |
| [11](screenshots/11-b2-radio-map.png) | Large-area native radio map |
| [12](screenshots/12-b2-cell-inspection.png) | Selected cell with raw gain, power and coordinates |
| [13](screenshots/13-b2-dynamic-map.png) | Locked recorded-frame map and explicit source identity |
| [14](screenshots/14-b2-profiler.png) | Actual device-wide telemetry and recorded profiler |
| [15](screenshots/15-cpu-cuda-scalability.png) | Measured CPU/CUDA comparisons |
| [16](screenshots/16-performance.png) | Performance preset |
| [17](screenshots/17-balanced.png) | Balanced preset |
| [18](screenshots/18-ultra.png) | Ultra preset |
| [19](screenshots/19-clean-city.png) | Clean full-width city viewport |
| [20](screenshots/20-scene-selection.png) | B1/B2 scene selection |
| [21](screenshots/21-decoded-replay.png) | Decoded actual replay video frame |
| [22](screenshots/22-two-transmitters.png) | Strongest-transmitter identity for two independently powered sources |
| [23](screenshots/23-million-cell-map.png) | Actual 1000 x 1000 map |
| [24](screenshots/24-64-receivers.png) | 64-receiver / 8-vehicle saved scientific workload |
| [25](screenshots/25-intersection-turn.png) | Recorded real-road junction turn |

[b2-replay.webm](screenshots/b2-replay.webm) captures city navigation and actual multi-entity replay. The browser decodes and plays the generated file before capturing frame 21. Frame-state hashes differ during playback. The recording is a visualization of stored scientific frames, not a live solver-rate claim.

Visual review checks city extent, buildings, roads, vehicle alignment, camera framing, selected labels, propagation placement and north-increasing coverage coordinates. The cell probe projects a raw positive outdoor cell into the viewport, selects it and inspects its numerical values. The million-cell map is discrete, without invented interpolation. Sparse grey cells are not filled to create a more attractive coverage claim.

Initial clipped aerial framing, premature follow-camera capture and a decoded video spinner were corrected and recaptured. Initial captures remain in screenshots-first-pass.zip and replay-first-pass.zip. Headed performance captures are under headed/. Earlier-phase regression evidence is redirected under regression/; original phase folders are preserved.

Standalone measured research charts are in analysis/: receivers.png, geometry-size.png, accuracy-cost.png, resource-samples.png, coverage-resolution.png and coverage-samples.png. They use stored measurements and explicit short-pilot limitations.
