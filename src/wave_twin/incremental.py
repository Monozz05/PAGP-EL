"""Conservative CPU REFIT/DISTANCE and independent static-path DISCOVER.

This module has no recording reader, comparison metrics, reference-frame input or
GPU dependency. A fresh owned FULL solve seeds every new recording/cache.
"""

import time
from collections import Counter
from dataclasses import dataclass, replace

import numpy as np

from wave_twin.contracts import PropagationPath, SimulationFrame
from wave_twin.dynamic_contracts import pose_hash
from wave_twin.dynamic_storage import now
from wave_twin.electromagnetics import (
    C,
    PhysicsUnsupported,
    distance_update,
    itu_slab,
    path_coefficient,
)
from wave_twin.motion import state_at, vehicle_mesh
from wave_twin.research_contracts import (
    CandidateDiagnostic,
    DiscoveryProvenance,
    DiscoveryStats,
    MethodAccounting,
    PathAudit,
    ResearchFrame,
)
from wave_twin.static_engine import geometric_details
from wave_twin.storage import content_hash
from wave_twin.topology import SurfaceIndex, Topology, Visibility, extract_topology, reconstruct
from wave_twin.urban_contracts import LinkSummary


@dataclass
class CacheEntry:
    topology: Topology
    source_coefficient: complex
    source_length_m: float
    current_vertices: list
    last_validated_frame: int | None = None


def link_summaries(paths, entities, transmit_power_dbm):
    links = []
    for receiver in (e for e in entities if e.kind == "receiver"):
        current = [p for p in paths if p.receiver_id == receiver.id]
        a = np.array([complex(p.coefficient_real, p.coefficient_imag) for p in current])
        tau = np.array([p.delay_s for p in current])
        weights = abs(a) ** 2
        total = float(weights.sum())
        coherent = float(abs(a.sum()) ** 2)
        mean = float(np.dot(weights, tau) / total) if total else None
        links.append(
            LinkSummary(
                receiver_id=receiver.id,
                path_count=len(current),
                los_count=sum(p.kind == "los" for p in current),
                reflected_count=sum(p.kind == "specular" for p in current),
                coherent_power_dbm=transmit_power_dbm + 10 * np.log10(coherent)
                if coherent > 0
                else None,
                incoherent_power_dbm=transmit_power_dbm + 10 * np.log10(total)
                if total > 0
                else None,
                rms_delay_spread_s=float(np.sqrt(np.dot(weights, (tau - mean) ** 2) / total))
                if total > 0
                else None,
                unavailable_reason=None
                if total > 0
                else "No nonzero output paths; cached-only frames may miss newly available paths",
            )
        )
    return links


class RefitEngine:
    def __init__(self, scene, scenario, method, run_id, full_solve, visibility_factory=None):
        self.scene, self.scenario, self.method, self.run_id = scene, scenario, method, run_id
        self.scenario_hash = content_hash(scenario)
        self.method_hash = content_hash(method)
        self.full_solve = full_solve
        self.visibility_factory = visibility_factory or (
            lambda meshes, **kwargs: Visibility(meshes)
        )
        self.custom_visibility = visibility_factory is not None
        if self.custom_visibility:
            self.static_visibility = self.visibility_factory(scene.scene.meshes)
        self.canonical_meshes = [*scene.scene.meshes, *[vehicle_mesh(v) for v in scenario.vehicles]]
        self.surfaces = SurfaceIndex(
            self.canonical_meshes, scenario.scene_sha256, [v.id for v in scenario.vehicles]
        )
        self.materials = {m.id: m.radio_model for m in scene.scene.materials}
        self.materials["vehicle-metal"] = "metal"
        self.cache = {}
        self.cache_warnings = []
        self.last_full = -1
        self.last_index = -1
        self.full_calls = 0
        self.history = {}
        self.catalogue = None
        self.scheduled = method.id in ("ADAPT", "ROUND_ROBIN")
        if method.id == "DISCOVER" or self.scheduled:
            from wave_twin.discovery import SurfaceCatalogue

            started_visibility = time.perf_counter()
            self.static_visibility = self.visibility_factory(scene.scene.meshes)
            self.static_visibility_build_s = time.perf_counter() - started_visibility

            if self.scheduled:
                from wave_twin.scheduling import ScheduledCatalogue

                self.catalogue = ScheduledCatalogue(
                    self.surfaces, self.materials, scenario.solver.frequency_hz, method
                )
            else:
                self.catalogue = SurfaceCatalogue(
                    self.surfaces, self.materials, scenario.solver.frequency_hz
                )

    def audit(self, path, topology, index, source, validated=False):
        return PathAudit(
            path_id=path.id,
            topology_id=topology.id,
            transmitter_id=topology.transmitter_id,
            receiver_id=topology.receiver_id,
            interaction_types=["specular"] * len(topology.object_ids),
            object_ids=list(topology.object_ids),
            surface_ids=list(topology.surface_ids),
            material_ids=list(topology.material_ids),
            geometry_versions=list(topology.geometry_versions),
            face_primitives=[
                list(self.surfaces.surfaces[s].primitives) for s in topology.surface_ids
            ],
            topology_support=topology.status,
            coefficient_source=source,
            validation_status="validated" if validated else "solver_only",
            validation_reason="finite_geometry_and_all_segments_visible"
            if validated
            else topology.reason,
            source_run_id=topology.source_run_id,
            source_frame=topology.source_frame,
            source_path_id=topology.source_path_id,
            last_full_refresh_frame=self.last_full,
            last_validated_frame=index if validated else None,
            age_frames=index - self.last_full,
        )

    def build_cache(self, fresh, index):
        details = {d.path_id: d for d in fresh.path_details}
        mapped = []
        for path in fresh.frame.paths:
            topology = extract_topology(path, details[path.id], self.surfaces, self.run_id, index)
            if topology.status == "supported":
                try:
                    for material in topology.material_ids:
                        itu_slab(self.materials.get(material), self.scenario.solver.frequency_hz)
                except PhysicsUnsupported:
                    topology = replace(
                        topology, status="unsupported", reason="unverified_material_model"
                    )
            mapped.append((path, topology))
        counts = Counter(t.id for _, t in mapped)
        self.cache = {}
        self.cache_warnings = []
        audits = []
        for path, topology in mapped:
            if counts[topology.id] > 1:
                topology = replace(
                    topology, status="ambiguous", reason="duplicate_physical_face_topology"
                )
            if topology.status != "supported":
                self.cache_warnings.append(topology.reason)
            elif len(self.cache) < self.method.max_cache_entries:
                self.cache[topology.id] = CacheEntry(
                    topology,
                    complex(path.coefficient_real, path.coefficient_imag),
                    details[path.id].length_m,
                    list(path.vertices_m),
                )
            else:
                self.cache_warnings.append("cache_capacity_exceeded_requires_full")
            audits.append(self.audit(path, topology, index, "sionna_fresh"))
        return audits

    def compute(self, index):
        started = time.perf_counter()
        if index != self.last_index + 1:
            raise ValueError(
                "Incremental computation requires contiguous timestamps; replay reads recordings"
            )
        if (
            content_hash(self.scenario) != self.scenario_hash
            or content_hash(self.method) != self.method_hash
            or content_hash(self.scene.scene) != self.scenario.scene_sha256
        ):
            self.cache.clear()
            self.history.clear()
            if self.scheduled:
                self.catalogue.pending.clear()
                self.catalogue.cycle_start.clear()
            raise ValueError(
                "Physical/method configuration changed; initialize a new recording/session"
            )
        timings = {
            key: 0.0
            for key in [
                "authoritative_state",
                "visibility_scene_update",
                "geometry_reconstruction",
                "visibility_validation",
                "coefficient_calculation",
                "cache_maintenance",
                "full_geometry_update",
                "full_trace_including_lazy_acceleration_update",
                "full_result_extraction",
                "cache_construction",
            ]
        }
        entities, poses = state_at(self.scenario, index)
        timings["authoritative_state"] = time.perf_counter() - started
        before = len(self.cache)
        reasons = []
        if index == 0:
            reasons.append("initial_full_solve")
        if self.method.id == "FULL":
            reasons.append("full_reference_every_frame")
        if index in self.method.explicit_refresh_frames:
            reasons.append("explicit_frame_request")
        if (
            self.method.refresh_interval
            and self.last_full >= 0
            and index - self.last_full >= self.method.refresh_interval
        ):
            reasons.append("periodic_refresh_interval")
        if self.method.id != "FULL" and self.scenario.solver.max_depth > 1:
            reasons.append("configured_reflection_order_outside_verified_model")
        reasons.extend(self.cache_warnings)
        if self.scheduled:
            reasons.extend(self.catalogue.precheck(index, self.last_full))
        paths, details, audits, diagnostics = [], [], [], []
        reconstructed = invalidated = unsupported = uncertain = 0
        if not reasons:
            began = time.perf_counter()
            meshes = [
                *self.scene.scene.meshes,
                *[vehicle_mesh(v, p) for v, p in zip(self.scenario.vehicles, poses, strict=True)],
            ]
            if self.catalogue is not None:
                from wave_twin.discovery import SplitVisibility

                visibility = SplitVisibility(
                    self.static_visibility,
                    self.visibility_factory(meshes[len(self.scene.scene.meshes) :], dynamic=True),
                )
            else:
                visibility = self.visibility_factory(meshes, combined=True)
            mesh_map = {m.id: m for m in meshes}
            timings["visibility_scene_update"] = time.perf_counter() - began
            for identity, entry in list(self.cache.items()):
                t = time.perf_counter()
                candidate = reconstruct(entry.topology, entities, self.surfaces)
                timings["geometry_reconstruction"] += time.perf_counter() - t
                if candidate.status == "valid":
                    reconstructed += 1
                    t = time.perf_counter()
                    candidate = visibility.validate(candidate)
                    timings["visibility_validation"] += time.perf_counter() - t
                coefficient = None
                if candidate.status == "valid":
                    t = time.perf_counter()
                    try:
                        length = float(
                            np.linalg.norm(
                                np.diff(np.asarray(candidate.vertices), axis=0), axis=1
                            ).sum()
                        )
                        if self.method.id == "DISTANCE":
                            coefficient = distance_update(
                                entry.source_coefficient,
                                entry.source_length_m,
                                length,
                                self.scenario.solver.frequency_hz,
                            )
                        else:
                            surface = candidate.surface
                            coefficient, _, length, _ = path_coefficient(
                                candidate.vertices,
                                self.scenario.solver.frequency_hz,
                                surface.normal if surface else None,
                                itu_slab(
                                    self.materials[surface.material_id],
                                    self.scenario.solver.frequency_hz,
                                )
                                if surface
                                else None,
                            )
                    except PhysicsUnsupported as exc:
                        candidate.status, candidate.reason = "unsupported", str(exc)
                    timings["coefficient_calculation"] += time.perf_counter() - t
                t = time.perf_counter()
                if candidate.status != "valid":
                    if candidate.status == "invalid":
                        invalidated += 1
                        del self.cache[identity]
                        if self.method.refresh_on_invalidation:
                            reasons.append("configured_invalidation_safeguard")
                    elif candidate.status == "unsupported":
                        unsupported += 1
                        reasons.append(candidate.reason)
                    else:
                        uncertain += 1
                        reasons.append(candidate.reason)
                    diagnostics.append(
                        CandidateDiagnostic(
                            topology_id=identity,
                            source_path_id=entry.topology.source_path_id,
                            status=candidate.status,
                            reason=candidate.reason,
                            vertices_m=candidate.vertices,
                            surface_ids=list(entry.topology.surface_ids),
                            blocker_object_id=candidate.blocker_object_id,
                        )
                    )
                else:
                    topology = entry.topology
                    path = PropagationPath(
                        id=identity,
                        transmitter_id=topology.transmitter_id,
                        receiver_id=topology.receiver_id,
                        vertices_m=candidate.vertices,
                        interaction_object_ids=list(topology.object_ids),
                        kind="specular" if topology.surface_ids else "los",
                        state="reused",
                        delay_s=length / C,
                        coefficient_real=coefficient.real,
                        coefficient_imag=coefficient.imag,
                    )
                    paths.append(path)
                    details.append(geometric_details(path, candidate.primitive_indices, mesh_map))
                    audits.append(
                        self.audit(
                            path,
                            topology,
                            index,
                            "numpy_physics"
                            if self.method.id in ("REFIT", "DISCOVER", "ADAPT", "ROUND_ROBIN")
                            else "distance_approximation",
                            True,
                        )
                    )
                    entry.current_vertices, entry.last_validated_frame = candidate.vertices, index
                timings["cache_maintenance"] += time.perf_counter() - t
        discovery = None
        discovery_started = time.perf_counter()
        if self.scheduled:
            self.catalogue.path_surfaces = {
                key: self.surfaces.surfaces[entry.topology.surface_ids[0]]
                for key, entry in self.cache.items()
                if entry.topology.surface_ids
            }
            self.catalogue.observe(index, entities, poses, paths, diagnostics, self.last_full)
        if self.catalogue is not None:
            discovery = DiscoveryStats(
                mode=self.method.search_mode,
                candidate_budget=self.method.candidate_budget,
                catalogue_surfaces=len(self.catalogue.surfaces),
            )
            # The existing cache-validation decision is authoritative. Searching
            # cannot overturn a mandatory FULL; skip it and retain actual work costs.
            if reasons:
                discovery.search_skipped_reason = "mandatory_full:" + reasons[0]
            else:
                accepted, discovery, search_times, failures = self.catalogue.search(
                    entities,
                    visibility,
                    self.method,
                    self.scenario.solver,
                    self.run_id,
                    index,
                    [a.topology_id for a in audits],
                )
                timings.update(search_times)
                reasons.extend(failures)
                if len(paths) + len(accepted) > self.method.max_cache_entries:
                    reasons.append("cache_capacity_exceeded_requires_full")
                if not reasons:
                    for found in accepted:
                        topology = replace(found.topology, source_path_id=found.topology.id)
                        path = PropagationPath(
                            id=topology.id,
                            transmitter_id=topology.transmitter_id,
                            receiver_id=topology.receiver_id,
                            vertices_m=found.geometry.vertices,
                            interaction_object_ids=list(topology.object_ids),
                            kind="specular" if topology.surface_ids else "los",
                            state="discovered",
                            delay_s=found.length_m / C,
                            coefficient_real=found.coefficient.real,
                            coefficient_imag=found.coefficient.imag,
                        )
                        prior = self.history.get(topology.id)
                        restored = prior is not None and prior["last"] < index - 1
                        kind = (
                            "restored"
                            if restored
                            else "new_reflection"
                            if topology.surface_ids
                            else "new_los"
                        )
                        if restored:
                            discovery.restored_paths += 1
                        elif topology.surface_ids:
                            discovery.newly_discovered_reflections += 1
                        else:
                            discovery.newly_discovered_los += 1
                        audit = self.audit(path, topology, index, "numpy_physics", True)
                        audit.discovery = DiscoveryProvenance(
                            discovery_frame=index,
                            discovery_type=kind,
                            first_observed_frame=prior["first"] if prior else index,
                            last_active_frame=index,
                            previous_active_frame=prior["last"] if prior else None,
                            candidate_rank=found.rank,
                        )
                        paths.append(path)
                        details.append(
                            geometric_details(path, found.geometry.primitive_indices, mesh_map)
                        )
                        audits.append(audit)
                        self.cache[topology.id] = CacheEntry(
                            topology,
                            found.coefficient,
                            found.length_m,
                            found.geometry.vertices,
                            index,
                        )
                else:
                    discovery.output_discarded_for_full = True
        timings["discovery_total_including_cache_insertion"] = (
            time.perf_counter() - discovery_started
        )
        reasons = list(dict.fromkeys(reasons))
        timings["discarded_incremental_work_before_full"] = (
            (time.perf_counter() - started - timings["authoritative_state"])
            if reasons and index > 0 and self.method.id != "FULL"
            else 0.0
        )
        if reasons:
            fresh = self.full_solve(index)
            if (
                fresh.frame.run_id != self.run_id
                or fresh.frame.frame_index != index
                or fresh.scenario_sha256 != self.scenario_hash
                or fresh.state_sha256 != pose_hash(entities, poses)
            ):
                raise ValueError(
                    "FULL callback must produce the owned run's current physical state"
                )
            self.full_calls += 1
            self.last_full = index
            timings["full_geometry_update"] = fresh.timings_s["geometry_update"]
            timings["full_trace_including_lazy_acceleration_update"] = fresh.timings_s[
                "full_trace_including_lazy_acceleration_update"
            ]
            timings["full_result_extraction"] = fresh.timings_s["extraction_validation_tracking"]
            t = time.perf_counter()
            audits = self.build_cache(fresh, index)
            timings["cache_construction"] = time.perf_counter() - t
            frame, details, links = fresh.frame, fresh.path_details, fresh.links
            geometry_error = fresh.geometry_maximum_error_m
        else:
            frame = SimulationFrame(
                run_id=self.run_id,
                scene_id=self.scenario.scene_id,
                scene_sha256=self.scenario.scene_sha256,
                frame_index=index,
                simulation_time_s=index * self.scenario.clock.step_s,
                frequency_hz=self.scenario.solver.frequency_hz,
                provenance="validated_incremental",
                purpose=self.scenario.purpose,
                entities=entities,
                paths=paths,
            )
            links = link_summaries(paths, entities, self.scenario.solver.transmit_power_dbm)
            geometry_error = None  # No GPU vertex update/check occurred on a CPU-only frame.
        history_started = time.perf_counter()
        if discovery is not None:
            # Bounded recent history distinguishes restoration from first observed
            # discovery without retaining an unbounded set of inactive topologies.
            current_ids = {a.topology_id for a in audits}
            for identity in list(self.history):
                if (
                    identity not in current_ids
                    and index - self.history[identity]["last"] > self.method.inactive_history_frames
                ):
                    del self.history[identity]
                    discovery.history_evictions += 1
            for audit in audits:
                prior = self.history.get(audit.topology_id)
                if audit.discovery is None:
                    audit.discovery = DiscoveryProvenance(
                        discovery_frame=prior["discovery"] if prior else index,
                        discovery_type="full" if reasons else "continuing",
                        first_observed_frame=prior["first"] if prior else index,
                        last_active_frame=index,
                        previous_active_frame=prior["last"] if prior else None,
                        candidate_rank=None,
                    )
                self.history[audit.topology_id] = {
                    "first": audit.discovery.first_observed_frame,
                    "last": index,
                    "discovery": audit.discovery.discovery_frame,
                }
            while len(self.history) > self.method.max_cache_entries:
                inactive = sorted(
                    (v["last"], key) for key, v in self.history.items() if key not in current_ids
                )
                if not inactive:
                    inactive = sorted((v["last"], key) for key, v in self.history.items())
                del self.history[inactive[0][1]]
                discovery.history_evictions += 1
            discovery.inactive_history_size = sum(k not in current_ids for k in self.history)
            if reasons:
                discovery.newly_discovered_los = discovery.newly_discovered_reflections = (
                    discovery.restored_paths
                ) = 0
        timings["discovery_history_maintenance"] = time.perf_counter() - history_started
        scheduler = None
        if self.scheduled:
            t = time.perf_counter()
            scheduler = self.catalogue.finish(index, frame.paths, reasons, entities, poses)
            timings["scheduler_history_update"] = time.perf_counter() - t
        self.last_index = index
        unsupported = len(
            {d.topology_id for d in diagnostics if d.status == "unsupported"}
            | {a.topology_id for a in audits if a.topology_support == "unsupported"}
        )
        uncertain = len(
            {d.topology_id for d in diagnostics if d.status in ("uncertain", "ambiguous")}
            | {a.topology_id for a in audits if a.topology_support == "ambiguous"}
        )
        timings["engine_frame_total"] = time.perf_counter() - started
        return ResearchFrame(
            schema_version="5.0" if self.scheduled else "4.0" if discovery is not None else "3.0",
            scheduler=scheduler,
            discovery=discovery,
            method=self.method.id,
            method_sha256=self.method_hash,
            scenario_sha256=self.scenario_hash,
            state_sha256=pose_hash(entities, poses),
            frame=frame,
            vehicle_poses=poses,
            path_details=details,
            links=links,
            path_audits=audits,
            diagnostics=diagnostics,
            timings_s=timings,
            geometry_maximum_error_m=geometry_error,
            recorded_at=now(),
            accounting=MethodAccounting(
                cache_before=before,
                cache_after=len(self.cache),
                eligible_cached_paths=before,
                reconstructed_paths=reconstructed,
                validated_reused_paths=0 if reasons else sum(p.state == "reused" for p in paths),
                independently_discovered_paths=0
                if reasons
                else sum(p.state == "discovered" for p in paths),
                invalidated_paths=invalidated,
                unsupported_paths=unsupported,
                uncertain_paths=uncertain,
                freshly_solved_paths=len(frame.paths) if reasons else 0,
                full_solver_calls=int(bool(reasons)),
                refresh_requested=bool(reasons),
                refresh_performed=bool(reasons),
                refresh_reasons=reasons,
                completeness="finite_budget_full_solve"
                if reasons
                else (
                    "budget_limited_candidate_search"
                    if discovery.budget_truncated
                    else "supported_candidate_search"
                )
                if discovery is not None
                else "cached_topologies_only_births_may_be_missing",
            ),
        )
