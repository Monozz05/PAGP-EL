# Phase 5 actual visual verification

Captured from the built local application using installed Chrome and the real API/immutable scientific recordings. All 15 requested application screenshots were visually inspected, along with the decoded native WebGL playback. The controlled screenshots are explicitly labelled fixtures; urban screenshots use actual Indiranagar geometry. No mock scientific states or image-generation assets were used.

| Screenshot | Evidence |
|---|---|
| [01-adapt-selection.png](screenshots/01-adapt-selection.png) | ADAPT method selection |
| [02-policy-configuration.png](screenshots/02-policy-configuration.png) | Frozen/configurable policy |
| [03-receiver-risk.png](screenshots/03-receiver-risk.png) | Receiver-risk visualization |
| [04-low-risk-receiver.png](screenshots/04-low-risk-receiver.png) | Selected low-risk receiver |
| [05-high-risk-receiver.png](screenshots/05-high-risk-receiver.png) | Selected high-risk receiver (controlled alternating case) |
| [06-feature-contributions.png](screenshots/06-feature-contributions.png) | Feature contributions |
| [07-budget-allocation.png](screenshots/07-budget-allocation.png) | Per-receiver budget allocation |
| [08-search-backlog.png](screenshots/08-search-backlog.png) | Budget-one deferred backlog |
| [09-independent-discovery.png](screenshots/09-independent-discovery.png) | Independently discovered finite reflection |
| [10-mandatory-fallback.png](screenshots/10-mandatory-fallback.png) | Mandatory grazing FULL fallback |
| [11-full-versus-adapt.png](screenshots/11-full-versus-adapt.png) | FULL versus ADAPT |
| [12-fixed-versus-adapt.png](screenshots/12-fixed-versus-adapt.png) | ROUND_ROBIN versus ADAPT |
| [13-accuracy-cost.png](screenshots/13-accuracy-cost.png) | Recorded accuracy versus measured cost |
| [14-urban-playback.png](screenshots/14-urban-playback.png) | Actual urban multiple-receiver replay |
| [15-clean-city.png](screenshots/15-clean-city.png) | City with controls and scheduler/chart panels collapsed |

[Actual playback](screenshots/urban-adaptive-playback.webm) is a native VP8 recording of the actual WebGL canvas. [Decoded video inspection](screenshots/video-inspection.png) verifies the produced file opens and contains the captured city. The browser test asserts nonzero dimensions and meaningful file size; it does not substitute an animation or synthetic results.

Visual review checked alignment of current receiver/path endpoints, the reflected finite-face point, selected surface, low/high risk text/colour, long diagnostics wrapping, one active legend, chart units and compact controls. It found and fixed scheduler-panel persistence across frames, stale entity camera focus on another recording, a chart-axis label overlap and compact-button clipping. The final corrected reflection, chart and clean-city screenshots were reopened and inspected. Low/high visual bins (<0.2 / >=0.4) are inspection categories, distinct from the configurable sustained FULL threshold (default 0.65).

Final live ADAPT browser measurement: **158.70 mean render callbacks/s**, 1755 intervals; median 6.100 ms and p95 8.000 ms; control interaction 181.11 ms. Actual adapter: ANGLE (AMD, AMD Radeon(TM) Graphics (0x00001638) Direct3D11 vs_5_0 ps_5_0, D3D11). 26 draw calls, 21634 rendered triangles, 24 geometries, 3 textures at the sampled state. This spans the real worker lifecycle including initialization and is independent of simulation update rate; it is not a portable FPS guarantee. [Raw measured callbacks](screenshots/adaptive-renderer.json).

Full regression retained camera presets, on-demand idle rendering, job cancellation and bounded resources. Browser report: browser-full-regression-passed.json (18 checks); browser-all-tests.json is the final adaptive-only rerun (2 checks). Prior phase screenshots remain unchanged under their original directories; new regression captures go under phase5/regression.
