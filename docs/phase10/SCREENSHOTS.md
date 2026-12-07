# Phase 10 screenshots and navigation recording

## How they were captured

All images come from the real production build: `vite preview` on 4173 against the GET-only evidence server on 8017. The browser was headless Chrome at 1440×900 with pixel ratio 1.

- Every view opens an existing recording. Nothing was computed, edited or staged for a capture.
- Captions state what the recorded data shows. Frame choices were checked against each recording's per-frame metadata (`path_count`, `full_solver_calls`, `refresh_reasons`).

Tool: `frontend/tools/phase10-screenshots.mjs`, run from `frontend/` as
`node tools/phase10-screenshots.mjs ../docs/phase10/screenshots/final http://127.0.0.1:4173 --video`.

How the capture behaves:
- It waits for each view's real readiness signal (city triangles drawn, coverage texture uploaded, figures decoded, records loaded) and for the shell's actual connection state.
- `--only=<prefix>` recaptures single views and merges them into the manifest.
- Logs: `docs/phase10/logs/screenshots-final-*.log`. Runs 1–2 found the defects listed at the end; run 3 is the final image set and run 4 the video.

## Final set (`docs/phase10/screenshots/final/`)

`manifest.json` holds the URL, caption, elapsed time and page errors for each capture. All 27 are `captured` with no page errors.

| # | File | Shows |
|---|---|---|
| 1 | `01-overview.png` | Overview: quick actions, B1/B2 scene facts, frozen evaluation evidence with verbatim claims, read-only notice |
| 2 | `02-demonstrations.png` | Eleven demonstrations, each verified as "Recording available" before offering Open |
| 3 | `03-scene-b1.png` | Scene Studio, B1 perspective. Scene Studio opens the newest static solve, here `run-7a39a7501f754671`. The browser regression suite created it at 16:38 UTC (a real FULL computation). |
| 4 | `04-scene-b1-selection.png` | B1 building selected: height provenance (estimated or floor count), material assumption, stable OSM identity |
| 5 | `05-scene-b2-aerial.png` | B2 (1279 × 1278 m, 3,157 buildings, 41,406 RF triangles), top-down |
| 6 | `06-scene-b2-street.png` | B2 street-level camera |
| 7 | `07-scene-b2-perspective.png` | B2 perspective; the shadow frustum now covers the whole city |
| 8 | `08-scene-b2-static-solve.png` | `p8-b2-static-verified`: three paths (LOS and reflected) with absolute delays and path gains |
| 9 | `09-immersive-b2.png` | Immersive viewport: shell and side panels hidden; Esc restores them |
| 10 | `10-dynamic-b2-replay.png` | `p8-b2-intersection-recorded` replay at frame 6 (t = 2.5 s), following the recorded vehicle `turn-car` |
| 11 | `11-research-los-obstruction.png` | REFIT LOS blockage, frame 6: the reused LOS path fails validation (0 paths, 1 invalidated, no FULL call) |
| 12 | `12-research-full-fallback.png` | Same run, frame 4: periodic refresh labelled "FULL fallback frame — paths freshly recomputed by Sionna, not reused" |
| 13 | `13-research-discover.png` | DISCOVER, frame 7: the reflection entering the finite wall is found by candidate search without a FULL call (1 discovered) |
| 14 | `14-research-b2-multireceiver.png` | B2, 16 receivers, ADAPT/CUDA, frame 2: mandatory FULL fallback, `near_grazing_outside_verified_reuse_domain` |
| 15 | `15-coverage-b2.png` | B2 native coverage (`p8-coverage-multi-20261207T053548Z`, 5 m cells, 2 transmitters), noncoherent cell averages, zero-estimate cells counted separately |
| 16 | `16-coverage-b1.png` | B1 native coverage (`p8-baseline-coverage`) |
| 17 | `17-comparison.png` | Method Comparison, LOS blockage group: REFIT against FULL shows "Strict FULL pairing" (no ratio displayed) |
| 18 | `18-experiments.png` | Experiments with evidence roles: primary `p9-final-v2`, excluded v1, planning pilot, auxiliary studies |
| 19 | `19-experiments-filtered.png` | Server-side facet filters (CUDA, 16 receivers) applied before pagination |
| 20 | `20-experiments-trial.png` | Deep link `trial=t0253`: inspector with the recorded configuration and process time |
| 21 | `21-results-accuracy.png` | Finding "Electromagnetic accuracy against FULL": claims C2/C3, sealed figure 03, table T05 |
| 22 | `22-results-claims.png` | Claims register, verbatim, with its sha256 |
| 23 | `23-results-backend.png` | Finding "CPU and custom CUDA": operation-level kernel ratios separated from application latency |
| 24 | `24-gpu-profiler.png` | GPU Profiler: live device-wide sample, Phase 9 microbenchmark ("Not defined" for zero-work rows), AUTO unavailable |
| 25 | `25-library.png` | Project Library, research tab, 25-row bounded page. The newest entries are recordings created by the browser regression suite (see INVENTORY.md). |
| 26 | `26-settings.png` | Settings: preferences with their effects, connection, limits, launch commands |
| 27 | `27-api-offline.png` | API unreachable (requests blocked in the browser): explicit banner and per-panel errors, nothing substituted |

The live GPU sample in 24 shows 0.0 MiB in use and 0 % utilization. These are the device-wide sensor values at capture time and are shown as read.

Read-only mode explains the absence of a paired overlay in 11–14 and the disabled compute buttons. Those actions need the normal API.

## Navigation recording

`docs/phase10/screenshots/final/navigation-tour.webm`: 34.4 s, 1440×900, VP8 WebM. It decodes in Chrome (verified: duration 34.399 s, 1440×900).

Route:
1. Overview
2. Explore B2 aerial, with a 3 s orbit
3. Dynamic B2 intersection replay, playing
4. Sidebar: Coverage, Comparison, Experiments, Results, GPU Profiler, Library, Settings, Overview

How it was made: Playwright's video recorder needs a separately downloaded ffmpeg, which was not installed and not downloaded. Instead:
- Chrome DevTools screencast captured JPEG frames of the real session, sampled at up to 10 fps. Frames arrive only when the screen changes, so there are 143 frames in total.
- The frames were replayed onto a canvas at their recorded timestamps and encoded by Chrome's MediaRecorder.
- No frame was altered or synthesized.

## Other Phase 10 visual evidence

| Folder | Content |
|---|---|
| `screenshots/before/` | 12 screenshots plus `audit.json` of the pre-Phase-10 interface (see [UI_AUDIT.md](UI_AUDIT.md)) |
| `screenshots/dev-check-1/` | 14 shell pages at 1440×900 from development, with overflow metrics |
| `browser/shell/responsive/` | Overview at 1280×720, 1366×768, 1440×900 and 1920×1080 plus `layout.json` (all ten workspaces checked for horizontal overflow) |
| `browser/screenshots/final/` | Experiments and results views from `e2e/experiments.spec.ts` |
| `browser/regression/phase8/…` | Screenshots and JSON from the inherited regression specs, redirected from their historical phase folders |

## Defects found by visual review and fixed before the final capture

1. **Immersive mode left a 544 px blank strip.** The `grid-template` shorthand reset `grid-template-areas`. Fixed with longhands, and a regression assertion was added to `e2e/shell.spec.ts`.
2. **The exit-immersive button covered the workspace panel toggles.** It now sits at the top centre.
3. **The Research inspector stayed visible in immersive mode.** It is now hidden there and restored on Esc.
4. **A trial deep link or Inspect left the inspector below the 50-row table.** It now scrolls into view.

Two capture-script issues were also fixed:
- The comparison click raced the debounced search.
- A capture could be taken while the shell still showed "Connecting"; captures now wait for the real status.
