"""Worker-owned backend. CUDA is lazy, lease-checked, bounded and synchronous."""

import os
import time
from pathlib import Path

import numpy as np

from wave_twin.gpu.contracts import ExecutionDiagnostics
from wave_twin.gpu.visibility import BatchedVisibility, CombinedVisibility, numpy_flags
from wave_twin.paths import RUNTIME_ROOT
from wave_twin.storage import content_hash
from wave_twin.topology import Visibility


class Backend:
    def __init__(self, config, lease=None):
        self.config = config
        self.cuda = None
        self.cache = {}
        self.fallbacks = []
        self.timings = {}
        self.counts = dict(
            calls=0, work_items=0, segments=0, reference_resolutions=0, max_grid_blocks=0
        )
        self.initialization = {}
        self.completed_launches = 0
        self.capacity = 0
        self.buffers = None
        self.scene_bytes = 0
        if config.backend == "CUDA":
            # Checking the actual acquired lock prevents API/test accidental init.
            if lease is None or lease._lock is None or not lease._lock.is_locked:
                raise RuntimeError("Custom CUDA requires an acquired worker GPU lease")
            try:
                self._initialize()
            except Exception as exc:
                if config.strict:
                    raise
                self.fallbacks.append(f"CUDA initialization failed: {type(exc).__name__}: {exc}")
                self.cuda = None

    def _initialize(self):
        os.environ["CUPY_CACHE_DIR"] = str(RUNTIME_ROOT / "cupy-cache")
        began = time.perf_counter()
        import cupy as cp

        cp.cuda.Device(0).use()
        cp.cuda.runtime.free(0)
        self.initialization["cuda_context"] = time.perf_counter() - began
        self.cuda = cp
        self.stream = cp.cuda.Stream(non_blocking=True)
        self.pool = cp.cuda.MemoryPool()
        self.pool.set_limit(size=self.config.memory_limit_mb * 1024 * 1024)
        began = time.perf_counter()
        self.kernel = cp.RawKernel(
            (Path(__file__).parent / "kernels/visibility.cu").read_text(),
            "visibility_pairs",
            options=("--std=c++17", "--fmad=false"),
        )
        self.kernel.compile()
        self.initialization["nvrtc_compile_or_cache_load"] = time.perf_counter() - began
        self.events = [cp.cuda.Event() for _ in range(4)]

    def add_time(self, name, value):
        self.timings[name] = self.timings.get(name, 0.0) + value

    def begin_frame(self):
        self.completed_launches = 0
        self.timings = {}
        self.counts = dict.fromkeys(self.counts, 0)
        # Failure persists in subsequent frame diagnostics rather than disappearing.

    def upload(self, triangles):
        data = np.ascontiguousarray(triangles.reshape(-1, 9).T)
        if data.nbytes > self.config.memory_limit_mb * 1024 * 1024 // 2:
            raise MemoryError("Static/dynamic geometry exceeds bounded custom backend capacity")
        began = time.perf_counter()
        with self.stream, self.cuda.cuda.using_allocator(self.pool.malloc):
            result = self.cuda.asarray(data)
        self.stream.synchronize()
        self.add_time("scene_upload_and_allocation", time.perf_counter() - began)
        return result

    def visibility(self, meshes, *, dynamic=False, combined=False):
        if self.config.backend == "REFERENCE":
            return Visibility(meshes)
        if combined:
            static = self.cache["static"][1]
            ids = set(static.objects)
            moving = self.visibility([m for m in meshes if m.id not in ids], dynamic=True)
            return CombinedVisibility(meshes, self, static, moving)
        # At most one static and one dynamic scene representation retained.
        key = "dynamic" if dynamic else "static"
        signature = tuple(content_hash(m) for m in meshes)
        previous = self.cache.get(key)
        if previous is not None and previous[0] == signature:
            return previous[1]
        result = BatchedVisibility(meshes, self)
        self.cache[key] = (signature, result)
        self.scene_bytes = sum(
            v.device.nbytes for _, v in self.cache.values() if v.device is not None
        )
        return result

    def flags(self, reference, segments):
        n, ns = len(reference.triangles), len(segments)
        pairs = n * ns
        if pairs > self.config.max_pairs:
            raise MemoryError(f"Pair capacity exceeded: {pairs} > {self.config.max_pairs}")
        if pairs == 0:
            return np.zeros((ns, n), np.uint8)
        self.counts["calls"] += 1
        self.counts["work_items"] += pairs
        self.counts["segments"] += ns
        if self.cuda is None:
            began = time.perf_counter()
            result = numpy_flags(reference, segments)
            self.add_time("optimized_cpu_pairs", time.perf_counter() - began)
            return result
        try:
            return self.cuda_flags(reference.device, segments, n)
        except Exception as exc:
            if self.config.strict:
                raise
            self.stream.synchronize()
            self.fallbacks.append(
                f"CUDA operation failed; CPU resolution: {type(exc).__name__}: {exc}"
            )
            began = time.perf_counter()
            result = numpy_flags(reference, segments)
            self.add_time("optimized_cpu_pairs", time.perf_counter() - began)
            return result

    def cuda_flags(self, geometry, segments, n):
        cp = self.cuda
        ns, pairs = len(segments), len(segments) * n
        if pairs > self.config.max_pairs:
            raise MemoryError("Pair capacity exceeded")
        if pairs == 0:
            return np.zeros((ns, n), np.uint8)
        block = self.config.block_size
        grid = min(65535, (pairs + block - 1) // block)
        began = time.perf_counter()
        with self.stream, cp.cuda.using_allocator(self.pool.malloc):
            if self.buffers is None or pairs > self.capacity or ns > self.buffers[0].shape[0]:
                self.buffers = (cp.empty((ns, 6), np.float64), cp.empty(pairs, np.uint8))
                self.capacity = pairs
            self.add_time("allocation", time.perf_counter() - began)
            x, out = self.buffers
            e0, e1, e2, e3 = self.events
            e0.record()
            x[:ns].set(np.ascontiguousarray(segments.reshape(ns, 6)), stream=self.stream)
            e1.record()
            self.kernel((grid,), (block,), (geometry, x, out, np.int32(n), np.int32(ns)))
            e2.record()
            result = out[:pairs].get(stream=self.stream).reshape(ns, n)
            e3.record()
            e3.synchronize()
        for name, a, b in [("h2d", e0, e1), ("kernel", e1, e2), ("d2h", e2, e3)]:
            self.add_time(name, cp.cuda.get_elapsed_time(a, b) / 1000)
        self.counts["max_grid_blocks"] = max(self.counts["max_grid_blocks"], grid)
        self.completed_launches += 1
        self.add_time("cuda_operation_wall", time.perf_counter() - began)
        return result

    def diagnostics(self, full):
        used = self.counts["calls"] > 0
        actual = (
            "CUDA_HYBRID"
            if self.completed_launches > 0
            else "CPU"
            if used
            else "SIONNA_ONLY"
            if full
            else "NO_VISIBILITY_WORK"
        )
        if self.config.backend == "REFERENCE" and not full:
            actual = "REFERENCE"
        return ExecutionDiagnostics(
            requested=self.config.backend,
            actual=actual,
            strict=self.config.strict,
            config_sha256=content_hash(self.config),
            kernels=["visibility_pairs"] if self.completed_launches > 0 else [],
            **self.counts,
            block_size=self.config.block_size if self.cuda is not None else 0,
            device_buffer_bytes=self.scene_bytes
            + (sum(v.nbytes for v in self.buffers) if self.buffers else 0),
            pool_reserved_bytes=self.pool.total_bytes() if self.cuda is not None else 0,
            timings_s=self.timings,
            fallback_reasons=self.fallbacks[-8:],
            cpu_operations=[
                "candidate filtering/ranking",
                "image reconstruction/finite membership",
                "ambiguity and endpoint resolution",
                "coefficients",
                "scheduling",
                "cache",
                "serialization",
            ],
        )

    def close(self):
        if self.cuda is not None:
            self.stream.synchronize()
            for _, view in self.cache.values():
                view.device = None
            self.cache.clear()
            self.buffers = None
            self.pool.free_all_blocks()
            self.scene_bytes = 0
            self.capacity = 0
