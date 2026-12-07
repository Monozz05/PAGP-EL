"""Batched float64 visibility, preserving scalar reference resolution semantics."""

import time

import numpy as np

from wave_twin.topology import ENDPOINT_TOL_M, Visibility, triangle_hit


def numpy_flags(reference, segments):
    """Optimized broad phase and vectorized narrow phase; bounded one segment at a time.

    Deliberately retains near-boundary/parallel pairs for the original reference.
    No new physical acceptance rule is introduced.
    """
    result = np.zeros((len(segments), len(reference.triangles)), np.uint8)
    for si, (a, b) in enumerate(segments):
        indices = reference.candidates(a, b)
        if not len(indices):
            continue
        tr = reference.triangles[indices]
        e1, e2, d = tr[:, 1] - tr[:, 0], tr[:, 2] - tr[:, 0], b - a
        n = np.linalg.norm(np.cross(e1, e2), axis=1)
        h = np.cross(d, e2)
        det = np.einsum("ij,ij->i", e1, h)
        ambiguous = (n < 1e-11) | (abs(det) < 1e-10 * n * max(np.linalg.norm(d), 1))
        q = a - tr[:, 0]
        c = np.cross(q, e1)
        with np.errstate(divide="ignore", invalid="ignore"):
            u = np.einsum("ij,ij->i", q, h) / det
            v = (c @ d) / det
            t = np.einsum("ij,ij->i", e2, c) / det
        hit = (u >= -1e-8) & (v >= -1e-8) & (u + v <= 1 + 1e-8) & (t >= -1e-8) & (t <= 1 + 1e-8)
        result[si, indices] = np.where(ambiguous, 2, hit.astype(np.uint8))
    return result


def resolve(reference, reconstruction, flags):
    """Canonical first obstruction and endpoint exceptions, scalar CPU oracle.

    Reapply the exact original broad phase to conservative GPU positives. Never
    suppress a whole surface: only its intended endpoint intersection is ignored.
    """
    calls = 0
    surface = reconstruction.surface
    for segment, (a, b) in enumerate(
        zip(reconstruction.vertices[:-1], reconstruction.vertices[1:], strict=True)
    ):
        length = np.linalg.norm(np.asarray(b) - a)
        candidates = reference.candidates(a, b)
        for i in candidates[flags[segment, candidates] != 0]:
            calls += 1
            kind, t, _ = triangle_hit(a, b, reference.triangles[i])
            if kind is None:
                continue
            intended = (
                surface is not None
                and reference.objects[i] == surface.object_id
                and reference.primitives[i] in surface.primitives
            )
            endpoint = (
                segment == 0 and t is not None and abs(t - 1) * length <= ENDPOINT_TOL_M
            ) or (segment == 1 and t is not None and abs(t) * length <= ENDPOINT_TOL_M)
            if intended and endpoint and kind == "hit":
                continue
            reconstruction.status = "uncertain" if kind in ("coplanar", "uncertain") else "invalid"
            reconstruction.reason = (
                "coplanar_visibility_uncertain"
                if kind == "coplanar"
                else "segment_obstructed_by_rf_geometry"
            )
            reconstruction.blocker_object_id = reference.objects[i]
            return reconstruction, calls
    reconstruction.reason = "finite_geometry_and_all_segments_visible"
    return reconstruction, calls


class BatchedVisibility(Visibility):
    def __init__(self, meshes, backend):
        super().__init__(meshes)
        self.backend = backend
        self.device = backend.upload(self.triangles) if backend.cuda is not None else None

    def validate(self, reconstruction, *, brute_force=False):
        if reconstruction.status != "valid":
            return reconstruction
        if brute_force:
            return super().validate(reconstruction, brute_force=True)
        segments = np.asarray(
            list(zip(reconstruction.vertices[:-1], reconstruction.vertices[1:], strict=True)),
            dtype=np.float64,
        ).reshape(-1, 2, 3)
        if not np.isfinite(segments).all():
            reconstruction.status, reconstruction.reason = "uncertain", "nonfinite_visibility_input"
            return reconstruction
        began = time.perf_counter()
        flags = self.backend.flags(self, segments)
        started = time.perf_counter()
        result, count = resolve(self, reconstruction, flags)
        self.backend.add_time("cpu_resolution", time.perf_counter() - started)
        self.backend.counts["reference_resolutions"] += count
        self.backend.add_time("visibility_total", time.perf_counter() - began)
        return result


class CombinedVisibility(Visibility):
    """REFIT retains segment-first/static-then-dynamic original ordering.

    Device geometry is still split persistently; no static re-upload per frame.
    DISCOVER retains its historically different whole-static-then-dynamic order.
    """

    def __init__(self, meshes, backend, static, dynamic):
        super().__init__(meshes)
        self.backend, self.static, self.dynamic = backend, static, dynamic

    def validate(self, candidate, *, brute_force=False):
        if candidate.status != "valid":
            return candidate
        if brute_force:
            return super().validate(candidate, brute_force=True)
        segments = np.asarray(
            list(zip(candidate.vertices[:-1], candidate.vertices[1:], strict=True)), dtype=float
        ).reshape(-1, 2, 3)
        if not np.isfinite(segments).all():
            candidate.status, candidate.reason = "uncertain", "nonfinite_visibility_input"
            return candidate
        began = time.perf_counter()
        flags = np.concatenate(
            [self.backend.flags(self.static, segments), self.backend.flags(self.dynamic, segments)],
            axis=1,
        )
        started = time.perf_counter()
        result, count = resolve(self, candidate, flags)
        self.backend.add_time("cpu_resolution", time.perf_counter() - started)
        self.backend.counts["reference_resolutions"] += count
        self.backend.add_time("visibility_total", time.perf_counter() - began)
        return result
