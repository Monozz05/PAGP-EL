# Phase 1 — implemented and verified

WAVE TWIN · 2026-12-06 (Asia/Calcutta). Evidence timestamps are UTC. Report generated from recorded outputs at 2026-12-06T13:45:27.231910+00:00.

The new project now runs an offline, interactive real Bengaluru city and an independently executable, validated static Sionna CUDA reference. Phase 1 stops here; no dynamic or incremental research algorithm has been introduced. The previous project was not modified. No Git/GitHub operations were used.

## Delivered application and scene

Scene Studio provides perspective, orthographic top-down, street, fit/reset and selection-focus cameras; building/TX/RX/path inspection; searchable source objects; visibility layers; architectural, scientific-triangle and material modes; and collapsible panels. Simulation Lab configures static entities and solver settings, submits/cancels asynchronous jobs and displays genuine returned paths. Run Library reopens saved results and exports JSON. Renderer settings show the actual browser adapter and separate display presets. Unsupported future modules are not presented as working features.

The selected area is **Indiranagar, Bengaluru**, around 100 Feet Road: origin **12.9738° N, 77.6405° E**. OpenStreetMap data was acquired on 2026-12-06 and cached with original tags, IDs, bounds, license and checksums. Full [source, geometry and estimation policy](GEOMETRY.md).

| Scene quantity | Actual value |
|---|---:|
| Selection / enclosing extent | 300 × 300 m / **332 × 331 m** |
| Building objects / road centerline segments | **197 / 35** |
| Electromagnetic meshes / triangles | **198 / 2,510** |
| Total canonical meshes / vertices | **275 / 2,736** |
| Additional canonical visual-surface triangles | **946** |
| Explicit tagged heights / levels estimates / class estimates | **0 / 37 / 160** |
| Default transmitter / receivers | **1 / 2** |
| Formatted scene / compact JSON / gzip JSON | 926,052 / 334,460 / ~53,467 bytes |

Windows, paint, pavement and radio housings are decorative; they do not change the EM calculation. Radio placements are configured experimental entities, not surveyed telecom infrastructure. Flat terrain, heights and ITU materials remain explicit modeling assumptions.

## Architecture and scientific reference

The independent Python engine/CLI and FastAPI control plane remain separate from React/Three.js/R3F. GPU initialization occurs only in the dedicated leased worker. One active job and three waiting jobs are permitted; each has persisted state/progress, a 180 s timeout, cancellation and validated result storage. Restart marks interrupted jobs failed. The browser polls active jobs at 900 ms, consumes one current result and hides stale paths after configuration edits. Large exports fail above 5,000 valid paths instead of silently truncating scientific output.

One canonical ENU mesh serves both consumers: PLY with unchanged triangle order for Sionna; (E,U,−N) buffers with source pick IDs for Three.js. The adapter checks actual loaded float32 vertices and triangle IDs. Each path identifies its source objects/primitives and passes surface, specular-direction and delay/length checks before persistence. [Architecture](../ARCHITECTURE.md), [contracts](../DATA_CONTRACTS.md).

Default full recomputation: Sionna RT 2.2.1 / Mitsuba 3.9.1 / Dr.Jit 1.5.0, `cuda_ad_mono_polarized`, 3.5 GHz, 30 dBm TX, aligned single-element isotropic V antennas, depth 2, 100,000 samples and candidate capacity, seed 91, deterministic mode. LOS/specular reflection are enabled; diffuse scattering, refraction and diffraction are disabled. CIR coefficients already contain carrier phase; absolute delays use `normalize_delays=False`.

## Numerical validation and actual results

| Check | Recorded outcome |
|---|---|
| Original CUDA/NumPy reference | 8,192 FP64 segments; maximum error **4.54747e-13 m**; rerun passed |
| Free-space Sionna reference | 10/40/20 m LOS; amplitude, complex coefficient and delay assertions passed; max relative amplitude error **8.62169e-8** |
| Finite planar reflector | Image-source point residual **0.018120 mm**; length residual **2.32152e-11 m**; correct wall/primitive identity |
| Opaque blocker | **0 direct LOS paths** with the wall, **1** without it |
| Urban solver/renderer geometry | Maximum loaded-coordinate error **7.6133 µm**, unchanged triangle order |
| Urban path surfaces / delay-length | Maximum residual **3.9142 µm / 16.8974 µm** |
| Independent same-seed worker | Same topology/geometry set; max absolute coefficient difference **0.0** |

Controlled reflection validates geometry, length and delay, **not an independently matched reflected amplitude**. See [controlled fixtures](controlled-validation-01.json), [original GPU recheck](compatibility-recheck.json) and [urban baseline](urban-baseline-01.json).

The initial urban baseline contains **8 actual paths**:

| Receiver | LOS | Reflected | Coherent power (dBm) | Incoherent power (dBm) | RMS delay spread (ns) |
|---|---:|---:|---:|---:|---:|
| rx-01 | 1 | 6 | -66.9698 | -48.1414 | 21.0641 |
| rx-02 | 0 | 1 | -69.2185 | -69.2185 | 0.0000 |

Coherent power uses 30 dBm + 10 log10(|Σa|²); incoherent power uses 30 dBm + 10 log10(Σ|a|²). Destructive carrier interference explains why these differ. Neither is a measured field value.

The [sampling pilot](sampling-20261206T132504Z/comparison.json) compares 100k/200k/500k at depth 2, seed 91, two receivers. All budgets found eight matched paths; maximum coherent-power difference was below 0.01 dB and common-path coefficient relative L2 below 0.0004. This limited stability result does not prove completeness or general convergence. It is not a speedup experiment.

## Measured rendering and worker behavior

Final [raw performance evidence](performance-1796564443389.json): Chrome **158.0.8127.37**, viewport **1440 × 1000**, actual render canvas **888 × 555**, device DPR **1**. Browser adapter: **AMD Radeon integrated graphics, ANGLE/D3D11**. Sionna worker: **NVIDIA RTX 3060 Laptop, 6 GiB**. No OS adapter preference was changed.

Three 2.5 s fixed-radius camera orbits per preset, after 0.7 s warm-up. Metrics use intervals between actual R3F render callbacks, separately from solver rate. They are headless-session observations, not a visible-display or high-DPI guarantee.

| Preset | Mean camera callback FPS | Median frame ms | p95 frame ms | Draw calls | Rendered triangles |
|---|---:|---:|---:|---:|---:|
| Performance | 165.0 | 6.10 | 6.20 | 31 | 4,292 |
| Balanced | 165.0 | 6.10 | 6.20 | 41 | 22,174 |
| Ultra | 165.0 | 6.10 | 6.20 | 41 | 22,174 |

- Camera FPS before / during the real worker / after: **165.0 / 164.4 / 165.2**. The active interval includes initialization, tracing and response handling, not just GPU kernels.
- First scene/result readiness with a rendered frame: **1202.7 ms**. Earlier retained benchmark files included a 700 ms settling wait in that one metric; the final timer excludes it.
- Idle: **0 new frames in 1500 ms**.
- Repeated material-mode changes: **32 → 32 resident geometries**, with no accumulation observed.
- Automated tab/layer interaction during computation: **113.2 ms total wall time**, including automation overhead.
- Actual worker timing: scene/runtime initialization **5.103 s**; initial trace/JIT **0.224 s**; synchronized steady full trace **132.8 ms**; extraction/validation **18.7 ms**; total worker compute **5.478 s**. Initialization, queueing and rendering are not folded into the steady trace value.
- GPU memory sample: **253 MiB device-wide**. This is neither worker allocation nor peak VRAM.
- Cancellation occurred at **Initial full trace / kernel warm-up**, after CUDA scene initialization. The cancelled job had no exposed completed result; a subsequent GPU job completed, verifying lease release.

Earlier retained navigation runs ranged around 130–165 FPS. This variation and the final near-refresh-limited rate prevent conclusions about relative preset performance. The tested compact scene exceeds 30 FPS minimum / 60 preferred. No claim is made for larger scenes, sustained thermals, high-DPI rendering or browser/CUDA contention on the same GPU. [Separate navigation trace](navigation-trace.zip).

## Tests, screenshots and reproduction

| Command | Actual result |
|---|---|
| `.venv\Scripts\python.exe scripts\verify.py` | All seven checks exit 0; [commands/logs](verification-20261206T133700Z/verification.json) |
| `python -m pytest -q` | **48 passed** |
| `npm.cmd test` | **17 passed** |
| `npm.cmd run test:browser` | **8 passed**, 0 failed/skipped; [report](browser-tests.json) |
| `ruff check src tests`, `npm run lint`, `npm run typecheck` | Passed |
| `pip check`, `npm run build` | Passed; Vite retains a >500 kB lazy renderer advisory |
| `wave_twin validate-static`, `wave_twin compatibility` | Actual controlled CUDA checks passed under the lease |
| `python scripts/phase1_convergence.py` | Three actual sampling budgets completed |

Tests cover geodesy, concave/holed manifold meshes, provenance, material roles, offline reproducibility, coordinate/primitive alignment, placement rejection, finite contracts, job queue/failure/cancel/timeout, GPU import isolation, path data, native viewport picking, camera modes, layers, stale-result rejection, backend failure, narrow layout and renderer resource cleanup. Synthetic supervisor children use isolated temporary test storage. Production urban results are generated by Sionna.

Actual screenshots in [screenshots](screenshots): 01 overview, 02 detail, 03 top-down, 04 street, 05 scientific triangles, 06 materials, 07 building inspector, 08a TX, 08b RX, 09 LOS, 10 reflection/interaction points, 11 completed solve, 12 collapsed panels and 13 narrow workstation. They were visually inspected. Street-camera mast occlusion and obstructed receiver close-up framing were corrected; selected labels remain limited and no external imagery is used.

From `C:\Users\Manjo\Desktop\7thSemEL2`, use two terminals:

```powershell
.\.venv\Scripts\python.exe -m wave_twin serve
```

```powershell
npm.cmd run dev
```

Open **http://127.0.0.1:5174**; API **http://127.0.0.1:8010**, API docs `/docs`. These ports avoid existing older-project services. Temporary QA servers are stopped after testing. [README commands](../../README.md) cover offline import, CLI solve, controlled validation and result registration. Use fresh output names for scientific evidence.

## Files, limitations and next gate

New core modules: `acquisition.py`, `geodesy.py`, `meshing.py`, `scene_import.py`, `urban_contracts.py`, `static_engine.py`, `static_validation.py`, `static_worker.py`, `jobs.py`. Updated API/CLI/schema exports retain Phase 0 functionality. New frontend modules implement CityWorkspace, CityViewport, geometry batching, runtime contracts and styles; the earlier workspace remains separate. Tests, raw/processed data, generated contracts, evidence and practical documentation were added. See [source change/hash inventory](source-inventory.json). Pre-change source backup: [inventory](../../backups/before-phase1-20261206T124006Z/inventory.json), with verified ZIP contents. Shapely 2.1.2 is the only added runtime dependency; existing pins were retained.

No remaining blocker prevents the demonstrated Phase 1 workflows. Limits: uncertain heights/materials/road widths; finite city and candidate sampling; LOS/specular-only model; no independent reflected-amplitude or field calibration; CPU Sionna/LLVM and offline nvcc/MSVC remain unverified; no dynamic frames, moving vehicles, coverage, incremental algorithms, general experiment dashboard or large-scale study. Automatic LOD/quality adaptation and high-DPI performance are not established by these measurements. Existing LLVM, CUDA_PATH and TestClient deprecation warnings remain documented in [environment notes](../ENVIRONMENT.md).

Recommended next phase: authoritative receiver/obstruction motion using full recomputation, followed by bounded frame transport and deterministic replay controls. **Do not advance beyond this Phase 1 report under the current request.**
