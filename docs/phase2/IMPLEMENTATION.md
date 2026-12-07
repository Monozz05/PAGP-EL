# Dynamic reference implementation

Phase 2 extends the verified static pipeline. It does not implement an incremental algorithm, channel extrapolation, Doppler, traffic simulation or a coverage map.

## Time and movement

`ClockConfig` uses a start time of zero, positive duration and fixed step in seconds. Duration must be an integer multiple of step (ratio tolerance 1e-8). Frames include both endpoints: `N = round(duration / step) + 1`; index `i` means `t = i * step`. Current bounds are 2–240 frames, duration ≤120 s and step ≥0.05 s. The default demonstrations use 4 s / 0.25 s = 17 frames. They are short demonstrations, not large research workloads.

Simulation time is independent of wall time, CUDA execution, rendering callbacks and playback time. UTC timestamps describe recording events. Timings use monotonic wall clocks. The browser cannot determine authoritative motion.

`Trajectory` supports constant speed or explicit timestamps, with piecewise-linear ENU positions. Timed waypoints start at zero and strictly increase; repeated positions with distinct timestamps implement a wait. Zero-length constant-speed segments are rejected. One point is stationary. Beyond the last point, motion holds unless an explicitly closed loop is configured. A loop wraps modulo its total duration without a position teleport. Turns change heading at the waypoint; heading uses outgoing segments and waits retain the preceding nonzero heading. There is no steering/acceleration/traffic-law model.

Vehicle local axes are x forward, y left, z up. A vehicle pose is its ground anchor, not its RF cuboid center. Yaw is measured from east toward north. Renderer mapping remains `(E,N,U) → (E,U,-N)`, including rotations. Mounted antennas use `parent_position + Rz(yaw) * local_offset`. Their phase centers must be outside the parent RF solid with 5 cm clearance. Antennas remain global vertical isotropic SISO; body heading is not a new antenna pattern. Receiver initial positions in the composed static configuration are normalized from the trajectory definition.

CPU reconstruction is deterministic and tested to 1e-12 m for the exercised arithmetic. Solver geometry uses float32 and is checked against authoritative CPU vertices to 1 mm. Actual measured errors are much smaller; see the report. Whole independent receiver routes are checked against buildings; whole vehicle routes use conservative swept disks against buildings and boundaries. Individual computed states also reject overlapping vehicles and radios inside solids. This is not continuous traffic collision avoidance between every pair of vehicles.

## Roads and models

The unchanged cached OSM geometry supplies centerlines. Eligible ground roads exclude footways, paths, pedestrian ways and steps. Shapely line union splits intersections into a local graph; endpoints use deterministic 1 mm node keys. Nine conservatively cleared demonstration routes are retained. Source direction is recorded, not asserted as legally correct traffic direction. Current route offsets are zero. Configurable JSON waypoints and the route selector can change travel direction/segments; inferred lane widths and centerline placement are not surveyed lanes. Route validation rejects off-road vehicle centerlines/width envelopes, building intersections and boundary exits.

Original procedural car, van and bus assets are generated locally in `vehicle-geometry.ts`, with body, cabin, glazing, wheels/hubs, roof and front/rear lamps. Default RF dimensions are car 4.4×1.8×1.5 m, van 4.8×1.9×2.4 m and bus 8×2.2×3.2 m; the controlled blocker uses 4.8×2×2.8 m. Colors and supported dimensions are configurable. Vehicles sharing model/dimensions use instanced geometry grouped by material. No external model files, third-party asset license or runtime downloads are involved. These are project-authored assets; no separate distribution license is asserted.

RF vehicles are closed, outward-wound cuboids with stable IDs and homogeneous **ITU metal**, thickness 0.1 m, using the installed Sionna model. This is a simplified conductive-body assumption, not measured vehicle material properties. Decorative wheels, windows, housings and detailed body geometry do not enter the RF solver. Scientific mode exposes the actual cuboid envelope. The urban ground/building assumptions from Phase 1 are unchanged.

## Persistent solver

`dynamic_worker.py` acquires the existing OS-backed GPU lease before importing Sionna, Mitsuba or Dr.Jit. One worker and one `FullSession` persist through a run. Static buildings are loaded once with the original unmerged object/primitive mapping. Vehicles are initially added as canonical local cuboids in the same scene.

The installed Sionna RT 2.2.1 `SceneObject.orientation` and `position` setters transform mesh vertices through `scene.mi_scene_params`, then call `params.update()`. That notifies Mitsuba of the geometry change. Sionna's additional `scene_geometry_updated()` callback updates its optional preview; it is not itself evidence of acceleration-structure refitting. The exact internal GPU refit/rebuild choice is not exposed or claimed here. [Scene object API](https://nvlabs.github.io/sionna/rt/api/scene_object.html).

Every frame checks loaded float32 vertices and unchanged triangle order against independently transformed CPU cuboids, updates all radio endpoints, synchronizes, and runs a fresh deterministic `PathSolver`. Moving-blocker CPU intersection checks verify the *effect* of the updated geometry. There is no cached-path injection or result reuse. Existing extraction validates primitive surfaces, specular law and length/delay consistency using current posed meshes.

The physics retains LOS/specular only, isotropic V SISO, 3.5 GHz default, 30 dBm default and absolute delays from `cir(normalize_delays=False)`. Carrier phase is already in the complex baseband coefficient. Each frame uses the configured fixed seed. No motion-induced Doppler or within-frame temporal evolution is modeled.

Timing fields separate worker preflight, GPU imports, scene construction, per-frame geometry update, synchronized full trace, extraction/validation/tracking and serialization/atomic frame write. Lazy acceleration work occurring during tracing stays inside the trace timing. The first trace includes JIT; steady-frame distributions exclude index zero. A run's worker wall total includes any computational pause and status handling. Per-frame compute/write excludes pause, queue delay, process launch and metadata-index commit. Metadata timings and raw frame timings are retained rather than collapsed into one unexplained speed number.

## Correspondence and integrity

Tracking keys use endpoint IDs, interaction kind and the ordered stable object/primitive sequence. Exactly one old and one current candidate with the same key are reported as continuing. New keys appear; absent keys disappear; multiple candidates with a key are uncertain. Frame-local solver indices are never used as cross-frame identities. Strict primitive matching can report an apparent birth/death at a triangulation seam. This is conservative observed correspondence, not proof of physical identity and not incremental reuse.

Schema 2.0 composes the unchanged `SimulationFrame`. Each envelope adds scenario/state hashes, obstacle poses, path details, link metrics, correspondence, measured timings and a recording timestamp. Static scene identity remains fixed; scenario identity includes vehicle dimensions/material assumptions and trajectories; state identity includes all current radio/vehicle poses.

`data/dynamic-runs/<id>/run.json` holds metadata and a contiguous committed frame index, independent of large frame payloads. Each `frames/00000.json` is written once, checksummed and atomically committed before its metadata index is extended. A completed run must contain every requested timestamp. Failed/cancelled runs preserve their committed prefix. Orphan temporary/unindexed frames are never exposed as committed. Reads check byte length, SHA-256, schema, IDs, clocks and reconstructed poses. Corrupt data is reported explicitly.

Windows readers may briefly prevent atomic replacement of metadata. `atomic_json` retries only transient `PermissionError` from replacement, with a bounded delay of under one second; it still fails explicitly if the error persists. Immutable frames are never overwritten. The observed race and corrective test are recorded in the report.

## Jobs and transport

Dynamic supervision permits one active child and three queued requests. Static and dynamic workers also share the existing GPU lease: competing work cannot overlap GPU state; a separately submitted worker can fail explicitly as GPU-busy, rather than silently switching solvers. No automatic retry creates duplicate scientific runs.

Computation pause/resume/cancel uses a small atomic control file checked at frame boundaries. Pause retains the worker/context; resume continues the next uncomputed index. Cancellation preserves the last complete frame and exits. An executing native call is not paused. The supervisor imposes a 1,200 s run timeout and 180 s stalled-state limit; paused intervals avoid the stalled limit but retain the overall limit. Shutdown requests cancellation, then can force termination after a short grace. Forced stops are reported separately. Restart marks interrupted jobs failed; replay of committed frames does not initialize CUDA.

Live transport is pull-based HTTP. The client has one non-overlapping progress request every 800 ms while active and one frame fetch in flight. `/events?after=N` is a bounded cursor/acknowledgment endpoint returning at most 16 availability records, without path geometry. Frame retrieval is individual or at most two per response. There is no historical broadcast backlog when a client is slow or disconnected. Each frame is limited to 4 MiB; browser cache holds at most three / 12 MiB. Current/next display references are also bounded; full recordings remain on disk. Static city geometry is fetched once and referenced by identity, not repeated per frame.

## Playback and rendering

Exact playback displays only stored authoritative states. Play/pause/restart/previous/next/seek/loop/speed never start a solver. Unavailable frames are not extrapolated; live monitoring can follow the latest committed frame. A partial run is visibly labeled failed/cancelled and can still be replayed.

Optional smooth visual motion interpolates positions and shortest yaw angles between two available frames. It is labeled presentation-only, hides all computed paths, and never interpolates channel values/path existence. Scientific mode stays exact. Pausing or scrubbing shows the exact selected frame. Follow cameras track selected vehicles/receivers with eased camera motion and an explicit exit control. They are camera tools, not autonomous obstacle-avoiding navigation.

The static city retains batching, shared geometry, frustum culling and explicit cleanup. Vehicles use instanced material groups; instance transforms update imperatively. Path buffers remain batched. There are no per-render scientific state updates. Idle rendering is demand-driven; renderer telemetry updates a text node without rerendering the workspace. Performance/Balanced/Ultra retain display-only DPR/shadow caps; optional adaptation lowers DPR in sustained slow playback, without changing physics. Adaptation's effectiveness on high-DPI hardware is not established by DPR-1 benchmarks.

## Reproduction

Use README launch commands. `wave-twin scenarios` lists definitions; `wave-twin dynamic --scenario <id-or-json-path> --run-id <fresh-id>` creates an independent recording. The eight included presets cover controlled free-space motion, controlled obstruction, finite reflection, urban traffic, walking RX, mounted RX, multiple entities and urban vehicle obstruction. Scenario saves require a new ID when contents change.

`scripts/phase2_validate.py` creates fresh real CUDA recordings and independent numerical checks. It also accepts an existing validation timestamp to resume a reporting pass without recomputing completed immutable runs. `scripts/verify.py` records software checks; `npm.cmd run test:browser` exercises all retained and new browser workflows. Never remove failed recordings as incidental cleanup.
