"""Deterministic supported-model discovery. No recording or FULL reference reader."""

import time
from collections import Counter
from dataclasses import dataclass, replace
from types import SimpleNamespace

import numpy as np

from wave_twin.electromagnetics import PhysicsUnsupported, itu_slab, path_coefficient
from wave_twin.research_contracts import DiscoveryStats, SearchDiagnostic
from wave_twin.topology import ENDPOINT_TOL_M, SurfaceIndex, extract_topology, reconstruct


class SplitVisibility:
    """Reuse immutable static arrays; update only moving-object geometry."""

    def __init__(self, static, dynamic):
        self.static, self.dynamic = static, dynamic

    def validate(self, candidate, *, brute_force=False):
        candidate = self.static.validate(candidate, brute_force=brute_force)
        return self.dynamic.validate(candidate, brute_force=brute_force)


@dataclass
class AcceptedCandidate:
    topology: object
    geometry: object
    coefficient: complex
    length_m: float
    rank: int | None


class SurfaceCatalogue:
    def __init__(self, index: SurfaceIndex, materials, frequency):
        started = time.perf_counter()
        self.index, self.materials, self.frequency = index, materials, frequency
        self.surfaces = sorted(
            (s for s in index.surfaces.values() if not s.moving), key=lambda s: s.id
        )
        self.origins = np.array([s.origin for s in self.surfaces]).reshape(-1, 3)
        self.normals = np.array([s.normal for s in self.surfaces]).reshape(-1, 3)
        self.lower = np.array([s.triangles.min(axis=(0, 1)) for s in self.surfaces]).reshape(-1, 3)
        self.upper = np.array([s.triangles.max(axis=(0, 1)) for s in self.surfaces]).reshape(-1, 3)
        self.build_s = time.perf_counter() - started

    def topology(self, tx, rx, surface, run_id, frame):
        path = SimpleNamespace(
            id="independent-candidate",
            transmitter_id=tx.id,
            receiver_id=rx.id,
            interaction_object_ids=[] if surface is None else [surface.object_id],
        )
        detail = SimpleNamespace(
            primitive_indices=[] if surface is None else [surface.primitives[0]]
        )
        return extract_topology(path, detail, self.index, run_id, frame)

    def filtered(self, tx, rx):
        """Safe rejection: opposite sides or image-plane point outside expanded AABB.

        Keep every ill-conditioned/near-plane case for the canonical validator.
        The AABB margin is conservative relative to the declared face/plane tolerances.
        This changes enumeration work only, never the accepted geometry equations.
        """
        a, b = np.asarray(tx.position_m), np.asarray(rx.position_m)
        da = np.einsum("ij,ij->i", a - self.origins, self.normals)
        db = np.einsum("ij,ij->i", b - self.origins, self.normals)
        stable = (
            (np.abs(da) > ENDPOINT_TOL_M) & (np.abs(db) > ENDPOINT_TOL_M) & (np.abs(da + db) > 1e-8)
        )
        same = da * db >= 0
        images = a - 2 * da[:, None] * self.normals
        with np.errstate(divide="ignore", invalid="ignore"):
            t = da / (da + db)
            points = images + t[:, None] * (b - images)
        # 1e-5 absolute margin plus rounding-scaled coordinates. Filter must keep
        # every point that finite triangle membership could accept numerically.
        margin = 1e-5 + 128 * np.finfo(float).eps * np.maximum(
            1, np.max(np.abs(self.origins), axis=1)
        )
        inside = np.all(
            (points >= self.lower - margin[:, None]) & (points <= self.upper + margin[:, None]),
            axis=1,
        )
        keep = (~stable) | (same & inside)
        return np.flatnonzero(keep).tolist()

    def search(self, entities, visibility, config, solver, run_id, frame, active_ids=(),
               reflection_selection=None):
        stats = DiscoveryStats(
            mode=config.search_mode,
            candidate_budget=config.candidate_budget,
            catalogue_surfaces=len(self.surfaces),
            search_performed=True,
        )
        timings = {
            k: 0.0
            for k in [
                "candidate_enumeration",
                "candidate_filtering",
                "candidate_ranking",
                "candidate_reconstruction_and_finite_face",
                "candidate_visibility",
                "candidate_coefficients",
                "candidate_deduplication",
            ]
        }
        started = time.perf_counter()
        pairs = [
            (t, r)
            for t in entities
            if t.kind == "transmitter"
            for r in entities
            if r.kind == "receiver"
        ]
        jobs = []
        duplicates = set(active_ids)
        accepted = []
        reasons = []
        counts = Counter()
        for tx, rx in pairs:
            if solver.los:
                jobs.append((tx, rx, None, None))
        reflection_jobs = []
        if reflection_selection is not None:
            reflection_jobs = list(reflection_selection)
        elif solver.specular_reflection and solver.max_depth >= 1:
            for tx, rx in pairs:
                stats.surfaces_considered += len(self.surfaces)
                began = time.perf_counter()
                selected = (
                    list(range(len(self.surfaces)))
                    if config.search_mode == "exhaustive"
                    else self.filtered(tx, rx)
                )
                timings["candidate_filtering"] += time.perf_counter() - began
                stats.safely_filtered += len(self.surfaces) - len(selected)
                reflection_jobs.extend((tx, rx, self.surfaces[i]) for i in selected)
        timings["candidate_enumeration"] = (
            time.perf_counter() - started - timings["candidate_filtering"]
        )
        began = time.perf_counter()
        # Ranking is a lower-bound path-length heuristic, not electromagnetic power.
        # Bounded mode caps reflection reconstruction attempts globally per frame;
        # direct LOS is always evaluated and consumes no reflection budget.
        if reflection_selection is not None:
            pass  # Already ordered by a bounded scheduling policy; geometry is still current.
        elif config.search_mode == "bounded":
            reflection_jobs.sort(
                key=lambda j: (
                    float(
                        np.linalg.norm(
                            np.asarray(j[1].position_m)
                            - (
                                np.asarray(j[0].position_m)
                                - 2
                                * np.dot(np.asarray(j[0].position_m) - j[2].origin, j[2].normal)
                                * j[2].normal
                            )
                        )
                    ),
                    j[0].id,
                    j[1].id,
                    j[2].id,
                )
            )
        else:
            reflection_jobs.sort(key=lambda j: (j[0].id, j[1].id, j[2].id))
        if config.search_mode == "bounded" and len(reflection_jobs) > config.candidate_budget:
            stats.budget_truncated = True
            stats.truncated_candidates = len(reflection_jobs) - config.candidate_budget
            reflection_jobs = reflection_jobs[: config.candidate_budget]
        jobs.extend(
            (tx, rx, surface, rank + 1) for rank, (tx, rx, surface) in enumerate(reflection_jobs)
        )
        timings["candidate_ranking"] = time.perf_counter() - began
        for tx, rx, surface, rank in jobs:
            topology = self.topology(tx, rx, surface, run_id, frame)
            if surface is None:
                stats.los_attempts += 1
            else:
                stats.reconstruction_attempts += 1
            began = time.perf_counter()
            candidate = reconstruct(topology, entities, self.index)
            timings["candidate_reconstruction_and_finite_face"] += time.perf_counter() - began
            # A failed grazing support guard never yields an active path. A clearly
            # blocked analytic candidate can be ruled out before requesting FULL.
            if (
                candidate.status == "valid"
                or candidate.reason == "near_grazing_outside_verified_reuse_domain"
            ):
                began = time.perf_counter()
                stats.visibility_checks += 1
                checked = visibility.validate(replace(candidate, status="valid", surface=surface))
                timings["candidate_visibility"] += time.perf_counter() - began
                if checked.status != "valid":
                    candidate = checked
            coefficient = None
            length = 0.0
            if candidate.status == "valid":
                began = time.perf_counter()
                stats.coefficient_evaluations += 1
                try:
                    coefficient, _, length, _ = path_coefficient(
                        candidate.vertices,
                        self.frequency,
                        surface.normal if surface else None,
                        itu_slab(self.materials.get(surface.material_id), self.frequency)
                        if surface
                        else None,
                    )
                except PhysicsUnsupported as exc:
                    candidate.status, candidate.reason = "unsupported", str(exc)
                timings["candidate_coefficients"] += time.perf_counter() - began
            began = time.perf_counter()
            if candidate.status == "valid":
                if topology.id in duplicates:
                    stats.duplicate_candidates += 1
                    outcome = "duplicate"
                    reason = "continuing_topology_already_validated"
                else:
                    duplicates.add(topology.id)
                    accepted.append(
                        AcceptedCandidate(topology, candidate, coefficient, length, rank)
                    )
                    stats.accepted_candidates += 1
                    outcome = "accepted"
                    reason = "independent_geometry_visibility_and_physics_validated"
            else:
                outcome, reason = candidate.status, candidate.reason
                counts[reason] += 1
                stats.rejected_candidates += 1
                if outcome == "unsupported":
                    stats.unsupported_candidates += 1
                    reasons.append(reason)
                elif outcome in ("uncertain", "ambiguous"):
                    stats.uncertain_candidates += 1
                    reasons.append(reason)
            timings["candidate_deduplication"] += time.perf_counter() - began
            if len(stats.diagnostics) < 64:
                stats.diagnostics.append(
                    SearchDiagnostic(
                        topology_id=topology.id,
                        receiver_id=rx.id,
                        surface_id=surface.id if surface else None,
                        rank=rank,
                        outcome=outcome,
                        reason=reason,
                        vertices_m=candidate.vertices,
                        blocker_object_id=candidate.blocker_object_id,
                    )
                )
            else:
                stats.diagnostics_omitted += 1
        stats.rejection_reasons = dict(counts)
        return accepted, stats, timings, list(dict.fromkeys(reasons))
