"""Fresh dedicated process; no external reference-run input exists on this boundary."""

import argparse
import os
import time
import traceback
from pathlib import Path

from wave_twin.dynamic_scenes import dynamic_scene
from wave_twin.dynamic_storage import control
from wave_twin.environment import package_versions
from wave_twin.lease import GpuLease
from wave_twin.motion import validate_scenario
from wave_twin.research_storage import commit_frame, read_run, save_run


def execute(run, scene, root, lease=None):
    began = time.perf_counter()
    run.state, run.stage, run.worker_pid = (
        "initializing",
        "Importing CUDA and constructing owned FULL session",
        os.getpid(),
    )
    save_run(run, root)
    import mitsuba as mi

    mi.set_variant("cuda_ad_mono_polarized")
    import drjit as dr
    import sionna.rt  # noqa: F401

    from wave_twin.dynamic_engine import FullSession
    from wave_twin.incremental import RefitEngine
    from wave_twin.static_engine import gpu_snapshot

    imported = time.perf_counter()
    session = FullSession(scene, run.scenario)
    built = time.perf_counter()
    from wave_twin.gpu.backend import Backend

    backend = Backend(run.execution, lease) if run.execution is not None else None
    engine = RefitEngine(
        scene,
        run.scenario,
        run.method,
        run.id,
        lambda i: session.compute(run.id, i, None),
        visibility_factory=backend.visibility if backend is not None else None,
    )
    if backend is not None:
        run.timings_s.update({"custom_" + k: v for k, v in backend.initialization.items()})
        run.timings_s.update({"custom_initial_" + k: v for k, v in backend.timings.items()})
        run.update_mechanism = (
            "Selectable visibility backend; unchanged CPU method/physics; Sionna FULL"
        )
    if engine.catalogue is not None:
        run.timings_s["catalogue_construction"] = engine.catalogue.build_s
        run.timings_s["static_visibility_index_construction"] = engine.static_visibility_build_s
    indexed = time.perf_counter()
    run.timings_s.update(
        worker_gpu_imports=imported - began,
        scene_initialization=built - imported,
        cpu_surface_index_initialization=indexed - built,
    )
    run.packages, run.adapter = package_versions(), mi.variant()
    for index in range(run.expected_frames):
        while True:
            request = control(root / run.id)
            if request.get("cancel"):
                run.state, run.stage = (
                    "cancelled",
                    "Cancelled at frame boundary; committed research frames preserved",
                )
                run.timings_s["worker_wall_total"] = time.perf_counter() - began
                if backend is not None:
                    backend.close()
                save_run(run, root)
                return
            if not request.get("pause"):
                break
            if run.state != "paused":
                run.state, run.stage = (
                    "paused",
                    "Paused between frames; no native-call interruption",
                )
                save_run(run, root)
            time.sleep(0.1)
        run.state, run.stage = "running", f"{run.method.id} frame {index + 1}/{run.expected_frames}"
        save_run(run, root)
        frame_started = time.perf_counter()
        if backend is not None:
            backend.begin_frame()
        frame = engine.compute(index)
        if backend is not None:
            frame.execution = backend.diagnostics(bool(frame.accounting.full_solver_calls))
        commit_frame(run, frame, frame_started, root)
        run.timings_s["worker_wall_total"] = time.perf_counter() - began
    dr.sync_thread()
    if backend is not None:
        backend.close()
    run.gpu_memory = gpu_snapshot()
    run.state, run.stage = "completed", "Every requested authoritative state committed"
    run.timings_s["worker_wall_total"] = time.perf_counter() - began
    save_run(run, root)


def main():
    started = time.perf_counter()
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    run = read_run(args.run_id, args.root)
    if run.state != "pending" or run.frames:
        raise ValueError("A fresh pending recording is required")
    try:
        from wave_twin.research_isolation import install_recording_guard

        install_recording_guard(args.root, run.id)
        run.reference_recording_guard_active = True
        scene = dynamic_scene(run.scenario.scene_id)
        validate_scenario(scene, run.scenario)
        run.timings_s["worker_preflight_before_gpu_imports"] = time.perf_counter() - started
        with GpuLease() as lease:
            execute(run, scene, args.root, lease)
        return 0
    except Exception as exc:
        traceback.print_exc()
        run = read_run(args.run_id, args.root)
        run.state, run.stage, run.error = (
            "failed",
            "Research worker failed",
            f"{type(exc).__name__}: {exc}",
        )
        save_run(run, args.root)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
