# Phase 2 milestone report

Date: 6 December 2026. Workspace: `C:\Users\Manjo\Desktop\7thSemEL2`.

WAVE TWIN now provides a dynamic urban full-recomputation reference: deterministic road vehicles and receivers, actual Sionna CUDA geometry updates and paths, scenario configuration, computation controls, persistent recordings and independent replay. Phase 0/1 functionality is retained. Phase 3 incremental methods and coverage computation have not been implemented.

The local source checkpoint is `backups/before-phase2-20261206T135342Z/source.zip`, with 109 hash-verified files in its inventory. No Git/GitHub operations were used and the previous project was not modified. The cached Indiranagar source geometry and original scene hash are unchanged.

## Delivered architecture and behavior

- An independent Python motion engine reconstructs each timestamp. CPU-only scenario validation, CLI execution and FastAPI interfaces share the same contracts. Schema 2.0 composes the unchanged static scene/frame contracts.
- One dedicated worker and one Sionna scene persist through a recording under the existing GPU lease. Every requested frame executes a fresh full PathSolver call. The API never initializes CUDA.
- Sionna RT 2.2.1 object orientation/position setters update mesh vertices and notify Mitsuba parameters. Each frame independently checks solver vertices and triangle order against CPU-transformed cuboids. Exact internal BVH refit versus rebuild is not exposed; lazy update work remains included in synchronized trace timings.
- Simulation time starts at zero and includes both endpoints: `N = round(duration / step) + 1`. Browser time, playback time, monotonic execution timings and UTC recording timestamps remain separate.
- Constant speed, explicit waypoint times, waits, stationary poses, closed loops, end holds and multiple independent routes are supported. Mounted receivers use the parent's ENU yaw transform and an exterior antenna offset. Vehicle heading changes at piecewise-linear turns; this is not a steering model.
- Nine conservatively validated local road routes derive from cached OSM centerlines and their connectivity. Swept vehicle envelopes reject buildings and boundary crossings; road widths are modeled and lane offset is zero. No real-world traffic-rule or lane-survey accuracy is asserted.
- Original procedural car, van and bus assets include body/cabin, glazing, wheels/hubs and front/rear lights. They share instanced material groups and require no external downloads. These project-authored assets have no third-party model attribution requirement; a distribution license is not asserted. RF geometry is an explicitly separate closed cuboid with documented dimensions and homogeneous ITU-metal assumptions. Scientific mode displays that cuboid.
- The workstation provides scenario/entity editors, advanced validated JSON, immutable scenario saves, vehicle/receiver/path inspectors, perspective/top/street/follow cameras, route overlays, display presets and collapse controls. Isotropic vertical SISO is the only supported antenna setting; it is explicit rather than a nonfunctional selector.
- Computation pause/resume/cancel operates at frame boundaries. An in-flight native trace finishes first. Recorded play/pause/restart/seek/step/loop/speed does not invoke Sionna. Optional visual interpolation hides computed paths; exact inspection uses one authoritative frame.
- Ordered endpoint/object/primitive topology produces continuing, appearing, disappearing and uncertain observations. This is not incremental reuse. Duplicate signatures are uncertain; triangle seams can create apparent births/deaths.

Details, mathematical conventions, API bounds and source locations are in [IMPLEMENTATION.md](IMPLEMENTATION.md), [architecture](../ARCHITECTURE.md) and [data contracts](../DATA_CONTRACTS.md).

## Scientific validation and saved demonstrations

[Raw validation](validation-20261206T140205Z/validation.json) contains **eight successful CUDA runs and 136 genuine computed frames**. Each demonstration spans 4 s at 0.25 s steps, including 0 and 4 s: 17 frames. These are short numerical checks and demonstrations, not a completed research study or physical-world validation.

All runs use 3.5 GHz, 30 dBm, global vertical isotropic SISO, seed 91, 50,000 source samples and 100,000 candidate capacity. Maximum reflection depth is 2 for urban cases, 0 for free space and 1 for the controlled blocker/reflection cases. Diffraction, diffuse reflection and refraction are disabled. Complete configurations and software versions are embedded in each recording.

| Saved scenario | Vehicles / receivers | Paths per frame | Observed result |
|---|---:|---:|---|
| `free-space-motion` | 0 / 2 | 2 | Independently moving receivers match distance-dependent analytic coefficients and delay |
| `controlled-obstruction` | 1 / 1 | 0–2 | Moving cuboid removes and restores LOS at CPU-predicted states |
| `controlled-reflection` | 0 / 1 | 1–2 | Finite-wall image-source reflection exists only while its point is on the face |
| `urban-traffic` | 3 / 1 | 7–8 | Car, van and bus move on validated routes; actual scene/path updates |
| `urban-moving-receiver` | 0 / 1 | 6 | Moving pedestrian receiver changes propagation coefficients and geometry |
| `urban-mounted` | 1 / 1 | 5–8 | Roof receiver follows the car with changing multipath |
| `urban-multiple` | 3 / 3 | 14–19 | Stable independent receiver associations and moving vehicle geometry |
| `urban-obstruction` | 1 / 1 | 1–11 | Urban vehicle blocks LOS while reflected paths remain |

Recordings are `data/dynamic-runs/phase2-<scenario>-20261206T140205Z/`; configurations are in `data/scenarios/`. The unchanged real scene contains 197 buildings, 35 road segments and 2,510 RF triangles over approximately 332 × 331 m.

Measured numerical results:

- Moving free space: maximum relative amplitude error **1.195e-7**, relative complex coefficient error **1.256e-4**, absolute delay error **5.166e-15 s** over both receivers and all 17 states.
- Controlled blocker: LOS agrees with independent CPU oriented-box intersection in every frame. LOS is present at indices 0–5, absent at 6–10, restored at 11–16. The urban blocker produces the same availability transition; reflected paths remain during its LOS blockage.
- Finite wall: reflection point remains valid at indices 0–10 and leaves the face at 11–16. Maximum image-source point residual is **8.392e-5 m**; maximum delay-equivalent length residual is **4.569e-6 m**. This checks geometry and delay, not an independent reflected-amplitude reference.
- Maximum recorded moving geometry coordinate residual across the eight runs: **9.748e-6 m**, below the enforced 1 mm tolerance. Triangle ordering and endpoint/receiver association checks pass.

No particular path count was required for presentation. Finite sampling may miss paths. The measured agreement does not establish calibrated materials, surveyed heights, real-world channel accuracy, Doppler fidelity or research novelty.

## Initialization and steady-state execution

These are actual serial demonstration measurements. First-frame totals include the first trace/JIT; steady medians exclude only index zero. Frame totals cover geometry update, synchronized tracing, extraction/validation/tracking and serialization/frame write. They exclude process launch, queue delay, pause and metadata-index replacement. Worker wall totals include setup and status handling; early demonstration recordings predate the separate CPU-preflight timing field.

| Scenario | GPU imports s | Scene setup s | First frame ms | Steady median frame ms | Worker wall s |
|---|---:|---:|---:|---:|---:|
| Free space | 2.901 | 0.116 | 550.1 | 22.2 | 4.085 |
| Controlled blocker | 2.270 | 0.178 | 323.6 | 25.6 | 3.309 |
| Finite reflection | 2.324 | 0.201 | 834.0 | 22.9 | 3.962 |
| Urban traffic | 2.817 | 1.022 | 1356.0 | 167.4 | 8.099 |
| Urban moving RX | 2.259 | 0.894 | 1306.6 | 115.3 | 6.486 |
| Urban mounted RX | 2.288 | 0.926 | 1282.5 | 138.5 | 7.059 |
| Urban multiple | 2.264 | 0.885 | 1481.0 | 190.7 | 8.034 |
| Urban blocker | 2.273 | 0.843 | 458.8 | 129.3 | 6.067 |

For urban multiple, component medians are 49.25 ms geometry update, 128.76 ms synchronized trace, 10.66 ms extraction/validation/tracking and 1.58 ms serialization/frame write. Medians of components need not sum to the median total. No warm-up frames were silently discarded or scientific timestamps skipped.

[measurements.json](measurements.json) provides all component distributions' descriptive summaries, raw-evidence links, frame byte totals, end-of-run device-wide GPU snapshots and the latest browser/lifecycle sample. Run `scripts/phase2_summarize.py` to derive those tables from evidence without launching a solver. Device-wide VRAM snapshots are not per-process allocation measurements or fabricated continuous telemetry.

## Rendering, lifecycle, storage and replay

Browser performance is measured independently of simulation throughput. The workload uses headless installed Chrome, a 1440 × 1000 browser, DPR 1 and an approximately 836 × 408 canvas. Chrome selected AMD integrated ANGLE/D3D11; Sionna used NVIDIA RTX 3060 CUDA. Rendering measurements count actual render callbacks during scripted camera motion or playback; they do not establish visible-window, vsynced or high-DPI FPS. Sampling is short and subject to ordinary Windows scheduling.

Final [raw browser sample](performance-1796573116780.json):

| Activity | Mean render callbacks/s | Median frame ms | p95 frame ms | Samples |
|---|---:|---:|---:|---:|
| Camera navigation before compute | 164.7 | 6.1 | 6.6 | 329 |
| Camera navigation during CUDA compute | 149.1 | 6.1 | 10.7 | 298 |
| Camera navigation while computation paused | 161.9 | 6.1 | 6.9 | 324 |
| Recorded visual playback | 156.9 | 6.1 | 10.4 | 472 |
| Camera navigation after cancellation | 162.6 | 6.0 | 6.5 | 325 |

The idle sample rendered **0 frames in 1.5 s**. Resident geometry counts were **39 before and 39 after 12 seeks**; the cache held **3 frames / 44,954 bytes**. The baseline sample used 58 draw calls, 24,430 triangles and 3 textures. These observations establish bounded resources for this exercised sequence, not indefinite leak freedom. Full static-regression measurements, including all three presets, are retained separately in [phase1-regression](phase1-regression).

Immutable, checksummed JSON frames are indexed only after atomic write. Reads validate length, SHA-256, schema, scene/scenario identity, timestamps and reconstructed poses. The eight demonstration records total 937,597 frame bytes, excluding manifests and logs. Static city geometry is not repeated in frame payloads. The client bounds its cache at three frames / 12 MiB, with one request in flight; each frame is capped at 4 MiB and range responses at two frames. Availability-event responses contain at most 16 metadata entries. Slow/disconnected clients cannot accumulate a broadcast history queue.

Real-worker tests exercise pause with a stable committed count, resume with additional frames, cancellation preserving the committed prefix and a subsequent successful CUDA job proving lease recovery. Test fixtures separately cover failure, timeout, restart, queued cancellation, corruption and transport limits. Browser tests reopen records, verify seeking makes no simulation POST requests, and exercise fast repeated seeks and resource cleanup. Actual observed cache and resource counts are reported above.

The final real lifecycle run `dynamic-54bad64e9e0c4d5a` preserved **16 of 81 requested frames** after pause/resume/cancel. Its CPU preflight was 0.147 s, GPU imports 2.845 s, scene setup 1.099 s and worker elapsed 14.140 s including pause/status overhead. The fresh two-frame recovery run `dynamic-86e71e0eb6b446a9` completed. These partial-run timings are separate from the complete 17-frame scientific demonstrations above.

A reproducible Windows metadata replacement failure was fixed: a reader briefly held a file open while `os.replace` ran. Replacement now retries transient `PermissionError` for a bounded interval under one second. The failed two-frame recording `dynamic-b8a543c770d34f5f` remains preserved; later real lifecycle checks pass. This retry does not overwrite immutable scientific frames. Repeated geometry buffering during scenario validation was also removed; the same 81-frame configuration's observed CPU validation changed from about 5.2 s to 72 ms. This is a local implementation diagnostic, not a proposed-method speedup result.

## Verification

[Final software evidence](verification-20261206T160259Z/verification.json) records exact commands, durations and exit codes. `scripts/verify.py` returned 0; all seven child checks returned 0:

| Command | Result |
|---|---|
| `.venv\Scripts\python.exe -m ruff check src tests` | Passed |
| `.venv\Scripts\python.exe -m pytest -q` | **76 passed**, retained 48 plus 28 Phase 2 tests |
| `.venv\Scripts\python.exe -m pip check` | No broken requirements |
| `npm.cmd ls --all --json` | Dependency tree passed, exit 0; [record](verification-20261206T160259Z/npm-dependency-check.json) |
| `npm.cmd run typecheck` | Passed |
| `npm.cmd run lint` | Passed |
| `npm.cmd test` | **23 passed**, retained 17 plus 6 Phase 2 tests |
| `npm.cmd run build` | Production build passed |
| `npm.cmd run test:browser` | **12 passed**, 0 skipped/flaky/failed; [full report](browser-all-tests.json) |
| `.venv\Scripts\python.exe scripts\phase2_validate.py` | **8 CUDA runs / 136 frames passed**; commands and exits in numerical evidence |

Python/JSON/TypeScript contracts were regenerated with `python -m wave_twin export-contracts` and `npm.cmd run contracts`. The final Phase 2 browser rerun, after route contrast and monitoring-label refinement, passed **4/4 with zero skipped/flaky/failed**: `node_modules\.bin\playwright.cmd test --config frontend/phase2.playwright.config.ts`, exit 0, [browser-tests.json](browser-tests.json). No dependency was added or upgraded in Phase 2. Existing LLVM/CUDA_PATH, TestClient deprecation and Vite chunk-size warnings remain nonblocking for the exercised paths.

## Visual evidence

Actual application captures in [screenshots](screenshots) were inspected for model/road alignment, path endpoints, camera framing, labels, controls and narrow-layout overflow. The final refinements distinguish latest-computed monitoring from the selected replay frame and make route overlays more legible.

| Requirement | Screenshot |
|---|---|
| City with vehicles | [01-urban-multiple.png](screenshots/01-urban-multiple.png) |
| Street-level car | [02-street-vehicle.png](screenshots/02-street-vehicle.png) |
| Vehicle follow / inspector | [03-vehicle-follow.png](screenshots/03-vehicle-follow.png), [13-vehicle-inspector.png](screenshots/13-vehicle-inspector.png) |
| Receiver follow / inspector | [04-receiver-follow.png](screenshots/04-receiver-follow.png), [14-receiver-inspector.png](screenshots/14-receiver-inspector.png) |
| Routes / scenario configuration | [05-route-overlays.png](screenshots/05-route-overlays.png), [06-scenario-configuration.png](screenshots/06-scenario-configuration.png) |
| LOS entry, blockage, restoration | [07](screenshots/07-unobstructed-los.png), [08](screenshots/08-blocked-los.png), [09](screenshots/09-restored-los.png) |
| Actual reflected path | [10-dynamic-reflection.png](screenshots/10-dynamic-reflection.png) |
| Live progress / timeline | [11-live-simulation-progress.png](screenshots/11-live-simulation-progress.png), [12-timeline-playback.png](screenshots/12-timeline-playback.png) |
| Completed record | [15-completed-saved-run.png](screenshots/15-completed-saved-run.png) |
| Van, bus, RF cuboid | [16](screenshots/16-van-model.png), [17](screenshots/17-bus-model.png), [18](screenshots/18-moving-rf-cuboid.png) |
| Narrow workstation | [19-narrow-workstation.png](screenshots/19-narrow-workstation.png) |

Four actual playback captures are `screenshots/playback-sequence-0.png` through `playback-sequence-3.png`. The local [recorded-playback-trace.zip](recorded-playback-trace.zip) contains Playwright screenshots and DOM snapshots of playback, not a fabricated concept video. View locally with `node_modules\.bin\playwright.cmd show-trace docs\phase2\recorded-playback-trace.zip`.

## Changed files

[source-changes.json](source-changes.json) is the complete file/hash comparison with the pre-Phase 2 checkpoint: **47 added, 27 changed, 0 removed** source/contract/document files. Datasets, dependencies, runtime files and bulky evidence are excluded from that source comparison.

Principal additions are `dynamic_contracts.py`, `motion.py`, `dynamic_scenes.py`, `path_tracking.py`, `dynamic_engine.py`, `dynamic_worker.py`, `dynamic_storage.py`, `dynamic_jobs.py`, `dynamic_api.py`, `DynamicWorkspace.tsx`, `DynamicObjects.tsx`, `dynamic-api.ts`, `playback.ts`, `vehicle-geometry.ts`, dynamic styles, Python/frontend/browser tests and validation/report scripts. Existing API/CLI/storage/schema export, viewport/app entry points and regression URLs were extended. Root documentation and AGENTS.md now describe the dynamic milestone and permanent integrity rules.

## Limits and next phase

No outstanding blocker remains for the exercised Phase 2 acceptance criteria. This does not imply every operating scale or hardware configuration has been verified:

- Only the existing small Indiranagar urban scene and controlled fixtures were exercised. Larger scenes, long-duration endurance, many simultaneous receivers, high-DPI adaptive quality and browser/Sionna contention on the same GPU remain unverified.
- Frames are discrete, piecewise-linear snapshots without Doppler, acceleration/steering, legal traffic behavior or continuous intervehicle collision avoidance. Vehicle models and building heights/materials remain documented approximations.
- Waypoint editing is supported through validated JSON and route selection; there is no 3D waypoint-dragging editor. Antenna patterns beyond the validated isotropic vertical setting are unsupported. The desktop layout is tested down to 760 px, not phone-sized screens.
- The finite sampling budget does not guarantee complete multipath discovery. Correspondence is conservative observed topology, not proof of path reuse. Independently validated reflected coefficients and calibrated urban measurements remain later work.
- Computational cancellation/pause waits for a native call boundary. The supervisor can terminate timed-out processes, preserving committed data. Competing independently submitted static/dynamic workers may fail explicitly as GPU-busy rather than transparently requeue.
- JSON storage is intentionally bounded and inspectable for this milestone; it is not yet a large-scale compressed channel archive. CPU LLVM execution and offline nvcc/MSVC builds remain unverified. No new custom CUDA kernel was introduced without a measured need.

Recommended Phase 3: first strengthen independent reflection-coefficient and finite-face topology references, then implement conservative path validation/reuse progressively against these identical FULL recordings. Measure missed path births, coefficient error, initialization and total latency before adding discovery/scheduling or claiming speedup. **Stop here: no Phase 3 implementation was performed.**

## Launch and reproduce

Open two PowerShell terminals in `C:\Users\Manjo\Desktop\7thSemEL2`:

```powershell
.\.venv\Scripts\python.exe -m wave_twin serve
```

```powershell
npm.cmd run dev
```

Open **http://127.0.0.1:5174**; API/docs are **http://127.0.0.1:8010/docs**. The default dynamic workspace can open included records immediately. The static workspace remains `/?workspace=static`. Do not stop unrelated services on ports 8000/5173.

```powershell
.\.venv\Scripts\python.exe -m wave_twin scenarios
.\.venv\Scripts\python.exe -m wave_twin dynamic --scenario urban-multiple --run-id my-fresh-phase2-run
.\.venv\Scripts\python.exe scripts\phase2_validate.py
.\.venv\Scripts\python.exe scripts\verify.py
npm.cmd run test:browser
.\.venv\Scripts\python.exe scripts\phase2_summarize.py
```

Use a fresh run ID for each CLI solve. Core operation uses only installed local dependencies and cached geometry, without paid APIs, external imagery, tokens or runtime asset downloads.
