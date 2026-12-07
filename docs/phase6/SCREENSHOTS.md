# Actual Phase 6 visual verification

Captured through installed Chrome against the local production build and genuine research API. Images were inspected using the image viewer. No mock scientific output, generated benchmark illustration or external imagery was used.

| Requested evidence | Image |
|---|---|
| CPU backend selection | [01](screenshots/01-cpu-selection.png) |
| CUDA backend selection | [02](screenshots/02-cuda-selection.png) |
| Genuine incremental CUDA, actual kernel and work counts | [03](screenshots/03-genuine-cuda.png) |
| Current urban receiver/propagation geometry | [04](screenshots/04-urban-propagation.png) |
| GPU Profiler workspace | [05](screenshots/05-gpu-profiler.png) |
| Actual device-wide telemetry | [06](screenshots/06-device-telemetry.png) |
| Kernel timing inspection | [07](screenshots/07-kernel-inspector.png) |
| Thread/block/grid diagnostics | [08](screenshots/08-thread-block-launch.png) |
| Matched CPU/CUDA complete-frame comparison | [09](screenshots/09-cpu-gpu-comparison.png) |
| Predicate crossover by workload | [10](screenshots/10-crossover.png) |
| Host-device transfer measurements | [11](screenshots/11-transfer-overhead.png) |
| Complete frame timing scopes | [12](screenshots/12-frame-breakdown.png) |
| Numerical mismatch counts and null empty-work ratios | [13](screenshots/13-numerical-correctness.png) |
| Explicit Sionna FULL in CUDA-requested run | [14](screenshots/14-full-fallback.png) |
| Clean urban viewport, compute panels collapsed | [15](screenshots/15-clean-city.png) |

[Recorded playback](screenshots/cuda-recorded-playback.webm) is native Chrome capture of the actual WebGL canvas during exact replay. Browser checks decode the video and verify nonzero dimensions; [decoded inspection](screenshots/video-inspection.png) is an actual video frame. Some requested measurements appear together in one inspector and therefore share similar captures.

The final live run is recorded in [renderer.json](screenshots/renderer.json): research-1ab6f9d8a00c4444, about 125.18 average render callbacks/s during its computation/initialization, 129.83 ms tested control response, 880×719 canvas at DPR 1, 23 draw calls, 21,442 triangles, 21 geometries and 3 textures at the measurement endpoint. Chrome reports AMD ANGLE; Sionna/custom CUDA uses NVIDIA. These are short headless renderer observations, not solver FPS, visible-window guarantees, high-DPI tests or thermal endurance results.

The complete regression separately records original rendering presets, actual GPU-job interaction, cancellation, zero idle render callbacks and stable resource counts. A selected-entity HTML label initially appeared above the profiler; the final stacking fix was inspected. The accuracy-cost scientific plot was also inspected and revised to use distinct marker/legend entries instead of overlapping point labels.

Earlier successful captures are preserved in `screenshots-first-pass.zip`, `screenshots-full-regression.zip` and `screenshots-final-live.zip`. `screenshots-inventory.json` records the final files and hashes. The last recorded-only recheck refreshes images 13 and 15 without computing new scientific data.
