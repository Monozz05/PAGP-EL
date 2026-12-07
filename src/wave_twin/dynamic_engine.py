"""Persistent FULL reference session. Imported GPU libraries only inside leased worker."""

import hashlib
import os
import time

import numpy as np

from wave_twin.contracts import Material
from wave_twin.dynamic_contracts import DynamicFrame, FrameIndex, pose_hash
from wave_twin.dynamic_storage import MAX_FRAME_BYTES, control, now, save_run
from wave_twin.environment import package_versions
from wave_twin.motion import state_at, vehicle_mesh
from wave_twin.path_tracking import correspond
from wave_twin.paths import RUNTIME_ROOT
from wave_twin.static_engine import adapt_scene, extract, gpu_snapshot
from wave_twin.storage import atomic_json


class FullSession:
    def __init__(self, scene, scenario):
        self.base = scene.scene
        self.scenario = scenario
        self.manifest = self.base.model_copy(
            update={
                "materials": [
                    *self.base.materials,
                    Material(
                        id="vehicle-metal",
                        name="Homogeneous vehicle · ITU metal",
                        radio_model="metal",
                        color="#5f93a3",
                    ),
                ],
                "meshes": [*self.base.meshes, *[vehicle_mesh(v) for v in scenario.vehicles]],
            }
        )
        self.scene, self.identity, self.error = adapt_scene(
            self.manifest, scenario.solver, RUNTIME_ROOT / "dynamic-meshes" / scenario.scene_sha256
        )
        import sionna.rt as rt

        self.solver = rt.PathSolver(deterministic=True)
        c = scenario.solver
        self.settings = dict(
            max_depth=c.max_depth,
            samples_per_src=c.samples_per_src,
            max_num_paths_per_src=c.max_num_paths_per_src,
            synthetic_array=True,
            los=c.los,
            specular_reflection=c.specular_reflection,
            diffuse_reflection=False,
            refraction=False,
            diffraction=False,
            edge_diffraction=False,
            seed=c.seed,
        )

    def compute(self, run_id, index, previous):
        import drjit as dr
        import mitsuba as mi

        started = time.perf_counter()
        entities, poses = state_at(self.scenario, index)
        config = self.scenario.solver.model_copy(update={"entities": entities})
        for e in entities:
            self.scene.get(e.id).position = list(e.position_m)
        meshes = list(self.base.meshes)
        error = self.error
        for v, pose in zip(self.scenario.vehicles, poses, strict=True):
            obj = self.scene.get(v.id)
            obj.orientation = list(pose.orientation_rad)
            obj.position = [
                pose.position_m[0],
                pose.position_m[1],
                pose.position_m[2] + v.dimensions_m[2] / 2,
            ]
            expected = vehicle_mesh(v, pose)
            params = mi.traverse(obj.mi_mesh)
            actual = np.asarray(params["vertex_positions"]).reshape(-1, 3)
            residual = float(np.max(np.abs(actual - expected.vertices_m)))
            if residual > 0.001 or not np.array_equal(
                np.asarray(params["faces"]).reshape(-1, 3), expected.triangles
            ):
                raise ValueError(f"Moving solver mesh mismatch: {v.id}, {residual}m")
            error = max(error, residual)
            self.identity[int(obj.object_id)] = expected
            meshes.append(expected)
        dr.sync_thread()
        updated = time.perf_counter()
        paths = self.solver(self.scene, **self.settings)
        dr.eval(paths.a, paths.tau)
        dr.sync_thread()
        traced = time.perf_counter()
        posed_manifest = self.manifest.model_copy(update={"meshes": meshes})
        frame, details, links = extract(paths, self.identity, posed_manifest, config, run_id)
        # Static scene identity is fixed; state hash binds moving poses separately.
        frame = frame.model_copy(
            update={
                "frame_index": index,
                "simulation_time_s": index * self.scenario.clock.step_s,
                "scene_sha256": self.scenario.scene_sha256,
            }
        )
        events = correspond(previous, frame, details)
        extracted = time.perf_counter()
        from wave_twin.storage import content_hash

        return DynamicFrame(
            scenario_sha256=content_hash(self.scenario),
            state_sha256=pose_hash(entities, poses),
            frame=frame,
            vehicle_poses=poses,
            path_details=details,
            links=links,
            events=events,
            timings_s={
                "geometry_update": updated - started,
                "full_trace_including_lazy_acceleration_update": traced - updated,
                "extraction_validation_tracking": extracted - traced,
            },
            geometry_maximum_error_m=error,
            recorded_at=now(),
        )


def execute(run, scene, root):
    directory = root / run.id
    began = time.perf_counter()
    run.state, run.stage, run.worker_pid = (
        "initializing",
        "Importing CUDA and constructing persistent scene",
        os.getpid(),
    )
    save_run(run, root)
    import drjit as dr
    import mitsuba as mi

    mi.set_variant("cuda_ad_mono_polarized")
    import sionna.rt  # noqa: F401

    imported = time.perf_counter()
    session = FullSession(scene, run.scenario)
    built = time.perf_counter()
    run.timings_s.update(worker_gpu_imports=imported - began, scene_initialization=built - imported)
    run.packages, run.adapter = package_versions(), mi.variant()
    previous = None
    for index in range(run.expected_frames):
        while True:
            request = control(directory)
            if request.get("cancel"):
                run.state, run.stage = (
                    "cancelled",
                    "Cancelled at frame boundary; committed frames preserved",
                )
                run.timings_s["worker_wall_total"] = time.perf_counter() - began
                save_run(run, root)
                return
            if not request.get("pause"):
                break
            if run.state != "paused":
                run.state, run.stage = (
                    "paused",
                    "Paused at frame boundary; native call is not paused",
                )
                save_run(run, root)
            time.sleep(0.1)
        run.state, run.stage = (
            "running",
            f"Full recomputation {index + 1}/{run.expected_frames}"
            + (" · first trace/JIT" if index == 0 else ""),
        )
        save_run(run, root)
        frame_start = time.perf_counter()
        frame = session.compute(run.id, index, previous)
        serialized_start = time.perf_counter()
        raw = (frame.model_dump_json() + "\n").encode("utf-8")
        if len(raw) > MAX_FRAME_BYTES:
            raise ValueError(
                "Frame exceeds 4 MiB storage/transport budget; reduce scenario workload"
            )
        path = directory / "frames" / f"{index:05d}.json"
        path.parent.mkdir(exist_ok=True)
        # Temp + atomic rename, committed manifest is written only afterwards.
        temporary = path.with_suffix(".tmp")
        if path.exists():
            raise FileExistsError("Frame evidence is immutable")
        temporary.write_bytes(raw)
        os.replace(temporary, path)
        written = time.perf_counter()
        timings = {
            **frame.timings_s,
            "serialization_and_atomic_frame_write": written - serialized_start,
            "frame_compute_and_write": written - frame_start,
        }
        entry = FrameIndex(
            index=index,
            simulation_time_s=frame.frame.simulation_time_s,
            sha256=hashlib.sha256(raw).hexdigest(),
            bytes=len(raw),
            timings_s=timings,
            path_count=len(frame.frame.paths),
            los_count=sum(p.kind == "los" for p in frame.frame.paths),
        )
        run.frames.append(entry)
        run.timings_s["worker_wall_total"] = time.perf_counter() - began
        save_run(run, root)
        previous = frame
    run.gpu_memory = gpu_snapshot()
    dr.sync_thread()
    run.state, run.stage = "completed", "Every requested frame computed and committed"
    run.timings_s["worker_wall_total"] = time.perf_counter() - began
    save_run(run, root)
    atomic_json(
        directory / "summary.json",
        {
            "run_id": run.id,
            "frames": len(run.frames),
            "initial_frame_s": run.frames[0].timings_s,
            "steady_frames_exclude_first": [f.timings_s for f in run.frames[1:]],
            "scope": (
                "Full recomputation at every timestamp; no reuse, no Doppler or "
                "field-validation claim"
            ),
        },
    )
