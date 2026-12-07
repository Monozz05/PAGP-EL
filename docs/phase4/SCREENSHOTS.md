# Actual Phase 4 visual evidence

Captured from the running local production build in Chrome at 1440 x 1000. Controlled scenes are labeled numerical fixtures; the urban scenes use unchanged canonical Indiranagar geometry. These are application screenshots of genuine recorded/worker results, not mockups. The selected active path is highlighted white; deselect it to see its provenance colour. Dashed candidate overlays are intermediate diagnostics and never active electromagnetic output.

| # | Evidence | What it demonstrates |
|---|---|---|
| 1 | [DISCOVER selection](screenshots/01-discover-selection.png) | Method/search controls, initial FULL provenance, diagnostics off |
| 2 | [Initial LOS](screenshots/02-initial-los.png) | Current validated continuing LOS before obstruction |
| 3 | [LOS disappearance](screenshots/03-los-disappearance.png) | Vehicle blockage; no active path drawn through it |
| 4 | [Restored LOS](screenshots/04-restored-los.png) | Independent restoration at frame 11; no FULL call |
| 5 | [New reflection](screenshots/05-new-reflection.png) | Finite-face entry at frame 7; NumPy coefficient provenance |
| 6 | [Selected surface](screenshots/06-selected-surface.png) | Canonical connected reflecting face highlighted with the selected path |
| 7 | [Candidate inspector](screenshots/07-candidate-inspector.png) | One selected accepted attempt, rank and surface identity |
| 8 | [Rejected candidate](screenshots/08-rejected-candidate.png) | Dashed blocked LOS and actual vehicle blocker; zero active paths |
| 9 | [Provenance colours](screenshots/09-provenance-colours.png) | Magenta restored path, single active legend |
| 10 | [Budget configuration](screenshots/10-search-budget.png) | Zero reflection budget, explicit truncation and missing reflection |
| 11 | [FULL versus DISCOVER](screenshots/11-full-versus-discover.png) | Matched paths, birth recall, coefficient/channel error and elapsed time |
| 12 | [REFIT versus DISCOVER](screenshots/12-refit-versus-discover.png) | Explicit incomplete-method comparison; null birth metric with reason |
| 13 | [Actual urban playback](screenshots/13-urban-discovery-playback.png) | Frozen held-out route, current city geometry, one independent reflection birth |
| 14 | [Measured timing](screenshots/14-computation-times.png) | Actual paired per-frame and component timings, not renderer FPS |
| 15 | [Grazing fallback](screenshots/15-grazing-fallback.png) | Unchanged adverse urban case with explicit uncertainty/FULL reason |

[Short actual viewport playback](screenshots/urban-discovery-playback.webm): Chrome `canvas.captureStream(30)` and MediaRecorder VP8, with a 4.5-second capture window. On-demand rendering ends the encoded track at its last rendered frame. The source is exact recorded urban replay, including scientific 0.25 s state updates; no synthesized frames or channel interpolation. The clip contains the 3D canvas; the screenshots preserve the surrounding inspector and timeline. Native capture avoids an unavailable optional Playwright FFmpeg binary. [Decoded video inspection](screenshots/video-inspection.png) is a frame from playing the saved byte stream in Chrome.

Visual inspection checked path/entity alignment, the reflection point on the finite wall, disappearance versus diagnostic-only obstruction, canonical surface highlighting, readable single-mode legends, inspector scrolling, truncation labels and the clean urban geometry. A misleading LOS missing-rank label and a clipped long fallback reason were corrected during inspection and recaptured. City rendering, camera/layer selection and narrow-layout regressions also pass; no new decoration alters radio geometry.

[Discovery renderer measurements](screenshots/discovery-renderer.json) record actual R3F callback intervals during a genuine leased DISCOVER worker lifecycle, browser adapter and interface interaction latency. Initialization and CPU work are included in that active-job interval. This is separate from numerical solver/frame throughput; on-demand idle intervals are not interpreted as FPS. The full browser regression separately exercises all three graphics presets, cancellation and resource cleanup.
