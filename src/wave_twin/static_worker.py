"""Process boundary for the static GPU reference solver. Owns lease for full GPU lifetime."""

import argparse
import json
import os
import sys
import traceback
from datetime import UTC, datetime
from pathlib import Path

from wave_twin.lease import GpuLease
from wave_twin.paths import RUNTIME_ROOT
from wave_twin.storage import atomic_json
from wave_twin.urban_contracts import StaticConfig


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scene", default="bengaluru-indiranagar-300")
    parser.add_argument("--config", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--run-id", default="static-cli")
    parser.add_argument("--progress", type=Path)
    parser.add_argument("--validate", action="store_true")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Refusing to overwrite existing scientific evidence")
    os.environ["CUPY_CACHE_DIR"] = str(RUNTIME_ROOT / "cupy-cache")
    os.environ["CUDA_VISIBLE_DEVICES"] = "0"

    def progress(stage):
        message = {"stage": stage, "at": datetime.now(UTC).isoformat()}
        print(json.dumps(message), flush=True)
        if args.progress:
            atomic_json(args.progress, message)

    try:
        with GpuLease():
            from wave_twin.compatibility import cleanup_gpu

            try:
                if args.validate:
                    from wave_twin.static_validation import run_validation

                    result = run_validation(progress)
                else:
                    from wave_twin.scene_import import load_scene, validate_placement
                    from wave_twin.static_engine import solve

                    scene = load_scene(args.scene)
                    config = (
                        StaticConfig.model_validate_json(args.config.read_text("utf-8"))
                        if args.config
                        else scene.defaults
                    )
                    validate_placement(scene, config)
                    result = solve(scene.scene, config, args.run_id, progress=progress).model_dump(
                        mode="json"
                    )
                # Cleanup must succeed before a completed result is committed.
            finally:
                cleanup_gpu()
            atomic_json(args.output, result)
            progress("Completed")
        return 0
    except Exception as exc:
        progress("Failed: " + str(exc))
        traceback.print_exc(file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
