# Actual Phase 7 visual evidence

All images below are genuine local application captures or decoded native capture. They were visually inspected; numerical plots are separately generated from stored solver arrays.

| View | File |
|---|---|
| workspace | [01-workspace.png](screenshots/01-workspace.png) |
| perspective | [02-perspective.png](screenshots/02-perspective.png) |
| top down | [03-top-down.png](screenshots/03-top-down.png) |
| street | [04-street.png](screenshots/04-street.png) |
| cell inspection | [05-cell-inspection.png](screenshots/05-cell-inspection.png) |
| height | [06-height.png](screenshots/06-height.png) |
| resolution | [07-resolution.png](screenshots/07-resolution.png) |
| opacity | [08-opacity.png](screenshots/08-opacity.png) |
| fixed scale | [09-fixed-scale.png](screenshots/09-fixed-scale.png) |
| before | [10-before.png](screenshots/10-before.png) |
| during | [11-during.png](screenshots/11-during.png) |
| after | [12-after.png](screenshots/12-after.png) |
| retrieval | [13-retrieval.png](screenshots/13-retrieval.png) |
| statistics | [14-statistics.png](screenshots/14-statistics.png) |
| profiler | [15-profiler.png](screenshots/15-profiler.png) |
| clean city | [16-clean-city.png](screenshots/16-clean-city.png) |
| video inspection | [17-video-inspection.png](screenshots/17-video-inspection.png) |

[Native navigation video](screenshots/coverage-navigation.webm), [discrete numerical PNG export](screenshots/exported-map.png), [renderer and texture measurements](screenshots/renderer.json), [live generation/cache evidence](screenshots/generation.json).

The decoder check verifies nonzero native video dimensions and captures an actual decoded frame. Cell inspection reports raw stored values rather than pixel colors. Street view shows the physical measurement plane, not an implied ground-only map. Controlled fixture screenshots are labeled as controlled geometry, not Bengaluru. Static and dynamic source labels remain explicit. Earlier loading-state captures and failed video are retained in the phase's audit archives, not counted as final visual evidence.

The GPU profiler shows recorded native solver timing and recorded device information. Live sensor values can be temporarily unavailable during polling and are not fabricated. Independent custom incremental benchmarks remain separately labeled.
