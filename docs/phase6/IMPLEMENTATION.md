# Custom CUDA visibility implementation

Phase 6 is authorized. The scientific methods and ADAPT policy are unchanged. Execution selection is a separate `ExecutionConfig` attached to requests/runs; its hash is attached to frame diagnostics. Historical method/scenario hashes and recordings remain intact. `REFERENCE` runs the readable scalar visibility implementation, `CPU` uses a vectorized NumPy predicate stage, and `CUDA` uses the custom C++ predicate kernel followed by the same canonical CPU resolution. AUTO is deliberately unavailable pending a defensible pipeline crossover policy.

## Source and mathematical boundary

- `src/wave_twin/gpu/kernels/visibility.cu`: explicit CUDA C++ AABB and double-sided segment/triangle predicates.
- `gpu/visibility.py`: optimized CPU predicates, canonical scalar resolution, visibility adapters.
- `gpu/backend.py`: acquired-lease check, lazy CuPy/NVRTC, stream, bounded pool, persistent geometry and reusable input/output buffers, completed timings, diagnostics.
- `gpu/contracts.py`, `telemetry.py`, `reports.py`: versioned diagnostics, bounded recorded benchmark access and throttled real device sensors.
- `incremental.py`: optional visibility factory; all method decisions still run through the existing engine. `research_worker.py` owns the backend alongside its persistent Sionna session.

The established `topology.Visibility` and `triangle_hit` remain readable correctness references. Both accelerated backends conservatively eliminate impossible triangle pairs, then resolve all surviving relevant pairs with that original scalar function. Reflection endpoint exceptions are applied only to the intended object/primitive at its intended endpoint. Internal seams remain opaque. Coplanarity uses the existing Shapely reference, rather than an unverified CUDA polygon-distance replacement.

The broad-phase physical margin remains 1e-7 m; the CUDA implementation adds a numerical resolution halo, not an acceptance relaxation. Near-parallel determinants, degenerate triangles and boundary barycentrics go to reference resolution. Nonfinite production segment input is uncertain before launch. The kernel also reports nonfinite pairs conservatively for direct diagnostic probes. The float64 image-source reconstruction, finite-face membership, cos(incidence)>=0.2 guard, 1 mm comparison gate, finite-slab coefficients, polarization and carrier/delay conventions remain unchanged.

REFIT preserves its original segment-first obstruction ordering, including dynamic obstacles before the next segment. DISCOVER/ROUND_ROBIN/ADAPT preserve their existing whole-static-then-dynamic visibility ordering. This distinction matters for reproducible blocker identity and uncertainty/FULL decisions; a common physics implementation does not authorize silently changing it.

## Parallel architecture for academic evaluation

For S segments and T canonical electromagnetic triangles, work index `i` maps to segment `i/T` and triangle `i%T`. Threads use a grid-stride loop with 64-bit work indexing. Triangle vertices are nine contiguous float64 coordinate planes (SoA); neighboring threads read neighboring triangle elements. Each segment has six float64 endpoint coordinates. One uint8 flag per pair is returned: certified miss, potential hit, or reference resolution needed. Stable host traversal restores canonical triangle/segment ordering. No floating atomics, unordered insertion or scheduling changes are used.

The kernel performs slab-AABB rejection before determinant/barycentric calculations. Branch divergence arises at broad-phase rejection, near-parallel/degenerate checks and potential hits. Exhaustive pair dispatch is readable and bounded; it is not a BVH. CPU broad phase is reapplied to potential flags to preserve exact historical candidate semantics. Shared-memory tiling was not added: repeated segment loads can use hardware caching while per-triangle coordinates are coalesced, and measured small-batch launch/resolution costs must be addressed before adding synchronization complexity.

NVRTC compiles C++17 with `--fmad=false`, without fast math. Float64 avoids introducing a new precision-dependent model on the consumer GPU. Reference resolution intentionally retains CPU work; this is hybrid acceleration, not an all-GPU tracer. Geometry/coefficients/risk scores do not pass through Sionna/CuPy zero-copy interfaces.

## Ownership, memory and resource coordination

Every custom CUDA initialization requires the acquired `GpuLease` object. API imports, telemetry, benchmark access and replay are CPU-only. A private nonblocking stream and private bounded CuPy pool belong to one worker. Static RF triangles upload once per unchanged scene; dynamic meshes are content-identified and replaced when transforms change. Decorative meshes are excluded. Object/primitive identities remain on CPU for resolution; plane/material information stays with the CPU reconstruction and EM routines because the implemented kernel does not consume it.

At most static and dynamic geometry entries are retained. Segment/flag buffers grow only to bounded capacity. Default maximum pairs is 2,000,000, configurable up to 4,000,000; default custom pool limit is 256 MiB, at most 512 MiB. Oversized geometry/pair work fails explicitly before an unsafe allocation. Sionna/Dr.Jit memory is additional and device-wide sensors are not per-worker allocation measurements.

Custom output transfer and completion precede CPU use and any subsequent FULL solve; Sionna's existing explicit Dr.Jit completion precedes return. No concurrent Sionna/custom execution or zero-copy interoperability is claimed. Strict CUDA errors fail the job. Explicit non-strict mode records a CPU fallback reason only when reference resolution can safely continue; context/synchronization failure still fails the recording. Committed frames are immutable, and a failed/cancelled subprocess preserves its prefix and releases its OS lease.

## Measurement and UI

CUDA events bracket H2D, kernel and D2H stages on the owned stream. The last event is synchronized; wall time includes completed transfer/allocation/dispatch overhead. Event intervals can include launch submission gaps; they are not Nsight hardware instruction traces. Context initialization, compilation-or-disk-cache load, static upload/allocation and frame timings are separate. Visibility total, kernel/transfer subscopes and complete engine/frame durations are nested, not additive.

The workstation provides independent backend selection and actual recorded execution diagnostics. Its GPU Profiler shows real device-wide `nvidia-smi` sensors at no more than one sample per five seconds, recorded benchmark selection, linear-axis crossover/transfer/kernel/memory charts and exact values. Unsupported sensors retain reasons. A logical thread mapping schematic is explicitly not a warp trace. The 3D scene continues to consume authoritative frames without changing renderer geometry or physics.

CuPy guidance used for implementation: [CUDA-event timing](https://docs.cupy.dev/en/stable/user_guide/performance.html), [RawKernel compilation](https://docs.cupy.dev/en/stable/reference/generated/cupy.RawKernel.html), and [memory-pool ownership](https://docs.cupy.dev/en/stable/user_guide/memory.html). Installed versions were retained; no system toolkit installation was required.
