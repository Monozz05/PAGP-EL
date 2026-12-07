"""One process and GPU lease for an entire dynamic recording."""

import argparse
import time
import traceback
from pathlib import Path

from wave_twin.dynamic_scenes import dynamic_scene
from wave_twin.dynamic_storage import read_run, save_run
from wave_twin.lease import GpuLease
from wave_twin.motion import validate_scenario


def main():
    worker_start = time.perf_counter()
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    run = read_run(args.run_id, args.root)
    if run.state != "pending" or run.frames:
        raise ValueError("Only a fresh queued run may start; no evidence overwrite")
    try:
        scene = dynamic_scene(run.scenario.scene_id)
        validate_scenario(scene, run.scenario)
        run.timings_s["worker_preflight_before_gpu_imports"] = time.perf_counter() - worker_start
        with GpuLease():
            from wave_twin.dynamic_engine import execute

            execute(run, scene, args.root)
        return 0
    except Exception as exc:
        traceback.print_exc()
        # Reload committed prefix so even failure during a later frame preserves it.
        run = read_run(args.run_id, args.root)
        run.state, run.stage, run.error = (
            "failed",
            "Dynamic worker failed",
            f"{type(exc).__name__}: {exc}",
        )
        save_run(run, args.root)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
