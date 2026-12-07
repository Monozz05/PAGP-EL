# Phase 10 frontend performance (before and after)

## Scope

These are rendering and interface measurements of the real production build:
- `vite preview` on 4173;
- the GET-only evidence server on 8017;
- headless Chrome 158.0.8127.37 at a 1440×900 viewport;
- WebGL through ANGLE on the integrated AMD Radeon adapter (Direct3D 11).

**Not measured: solver throughput.** No solver job was started. Phase 10 changed no scientific source (the fingerprint matches; see [INVENTORY.md](INVENTORY.md)). Solver and kernel timings remain those of Phase 9 (`docs/phase9/REPORT.md`, claims C9–C12).

Tool: `frontend/tools/phase10-perf.mjs`.

| Label | File | Captured (UTC) |
|---|---|---|
| Before | `docs/phase10/performance/before-20261207T124109Z.json` | 12:42 |
| After | `docs/phase10/performance/after-20261207T164200Z.json` | 16:43 |

The earlier before-attempt `before-20261207T123659Z-invalid-b2-ready-timeout.json` was kept but is invalid: its B2 readiness wait timed out.

### Meaning of the frame metrics

- `rendered_frames` counts render-loop callbacks (rendering FPS). It does not count frames presented on a display.
- Headless Chrome is not vsync-limited here: about 165 callbacks per second for every scene. A callback interval near 6.1 ms means the renderer kept up. It is not a GPU capacity figure.
- Display FPS on a physical monitor was not measured.

## Comparability limits

Read every row below with these limits in mind:

1. **One sample per scenario.** Orbit rows have three repeats inside that one run. Differences under roughly 20 % in load times are within the run-to-run variation seen between repeats.
2. **The 3D canvas got smaller after.** The shell sidebar takes width:
   - Scene Studio: 888×455 before, 676×474 after (−21 % pixels).
   - Coverage: 870×834 before, 658×852 after.
   - Fewer pixels make fill-rate-bound work cheaper.
3. **The B2 shadow frustum now covers the whole city** (audit A12). Before, the shadow camera covered ±235 m, so most of B2 cast no shadow. After, more buildings render into the shadow map:
   - draw calls: 126 → 170;
   - triangles: 75,658 → 97,418.

   The increase is the real cost of correct shadows, not a regression elsewhere. The RF geometry is unchanged.
4. **The GPU Profiler changed shape.**
   - Before: a dialog opened from the Research workspace; the 8,749 ms timing includes loading that workspace.
   - After: its own workspace.

   The two numbers measure different things.
5. **Dynamic playback** pins the same recording in both runs: `dynamic-8f003da0ec694181`, frames 0–21. The after-run opens it by deep link, because the default selection now prefers completed recordings.

## Results

| Scenario | Metric | Before | After | Note |
|---|---|---|---|---|
| Initial load (`/`) | Load event | 109 ms | 75 ms | `/` is now the Overview, not the 3D Dynamic workspace |
| | Script + CSS transferred | 399.5 KB (15 files) | 88.0 KB (6 files) | 3D code loads only when a 3D workspace opens |
| | Network idle | 1,251 ms | 2,094 ms | **Slower.** Overview fetches its sources in parallel: overview, scenes, three library summaries, telemetry, claims. |
| | JS heap used | 21.1 MB | 3.3 MB | |
| B1 Scene Studio | Scene ready | 785 ms | 1,035 ms | **Slower** (single sample). The cause was not isolated. |
| | Orbit callback interval p50 / p95 / max (repeat 1) | 6.1 / 6.7 / 7.1 ms | 6.1 / 6.2 / 6.7 ms | 414 callbacks in 2.5 s in both |
| | Draw calls / triangles | 42 / 14,536 | 42 / 14,536 | Unchanged |
| B2 switch from B1 | Ready | 1,285 ms | 1,170 ms | |
| | Orbit p50 / p95 / max (3 repeats) | 6.1 / 6.6 / 6.9–7.2 ms | 6.1 / 6.2 / 6.4–12.7 ms | One 12.7 ms maximum interval in repeat 2. No long tasks. |
| | Draw calls / triangles | 126 / 75,658 | 170 / 97,418 | Larger shadow frustum (limit 3) |
| B2 street level | Orbit p50 / p95 | 6.1 / 6.6–6.9 ms | 6.1 / 6.2 ms | Draw calls 67–86 → 108–127 (shadows) |
| Dynamic playback (5 s) | Ready | 869 ms | 998 ms | Same recording |
| | Callbacks; p50 / p95 / p99 / max | 423; 6.0 / 10.0 / 16.7 / 19.1 ms | 448; 6.1 / 8.7 / 12.1 / 15.1 ms | Three-frame cache in both; 58 draw calls; no long tasks |
| B2 coverage map | Ready | 3,861 ms | 2,308 ms | Map texture 160,000 B in both |
| | Texture preparation / upload | 5.4 / 1.6 ms | 2.6 / 1.0 ms | |
| | Idle callbacks in 1.5 s | 1 | 0 | Render-on-demand while idle |
| Experiment results | First table | 3,401 ms | 1,100 ms | Cause not isolated. Phase 10 changed the experiment detail requests (server-side filters). |
| GPU Profiler | Open | 8,749 ms (dialog via Research) | 351 ms (workspace) | Not comparable (limit 4) |
| Full-page workspace loads | static / coverage / experiments / research / static | 820 / 3,501 / 910 / 2,161 / 697 ms | 811 / 2,057 / 275 / 2,080 / 425 ms | |
| In-app sidebar switching | Scene / Coverage / Experiments / Results / GPU / Library / Scene / Overview | Not available before | 570 / 2,155 / 1,363 / 851 / 883 / 1,201 / 211 / 41 ms | Revisiting Scene reuses the loaded chunk |

No page errors and no long tasks were recorded in either run.

## Changes that affect rendering or load

- **Lazy workspaces:** each workspace is a separate chunk. The Overview needs no three.js.
- **Pixel-ratio cap** (Settings) for every city view. The default "preset" keeps each quality preset's maximum (Performance 1, Balanced 1.5, Ultra 2); the cap can lower it to 1, 1.25 or 1.5. The measured pixel ratio was 1 in both runs, the headless device pixel ratio.
- **Shadow frustum scaled to scene size.** Correct B2 shadows cost about 44 extra draw calls.
- **Coverage polling:** 15 s when idle instead of 1.2 s (A11). Active-job polling is unchanged.
- **GPU telemetry** polls every 5 s, only while the GPU Profiler is open.
- **Bounded resources unchanged:**
  - three-frame playback cache;
  - two-frame response limit;
  - 4 MiB per-frame budget;
  - 25-row library pages (API maximum 50);
  - experiment pages of 50.

## Rendering limits observed

- B2 at the balanced preset renders 96–106 geometries and about 97 k triangles per frame, with no long tasks on the integrated adapter.
- The B2 scene response (`/api/scenes/bengaluru-indiranagar-1200`, 5,269,911 bytes) is served locally in 0.14 s (curl, warm). A rendered B2 after switching from B1 takes about 1.2 s.
- The production bundle has two chunks over 500 kB minified: three.js plus the drei `extends` chunk (535 kB), and `coordinates` (383 kB). Both load only with a 3D workspace.
- Display-refresh FPS on a physical monitor and discrete-GPU rendering were not measured. Everything above is headless Chrome on the integrated adapter.
