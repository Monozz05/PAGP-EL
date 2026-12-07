"""Short-lived, leased GPU worker. Entry points never import GPU libraries at top level."""

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

from wave_twin.contracts import Check, CompatibilityReport
from wave_twin.environment import package_versions
from wave_twin.lease import GpuBusyError, GpuLease
from wave_twin.paths import COMPATIBILITY_REPORT, RUNTIME_ROOT
from wave_twin.storage import atomic_json


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    RUNTIME_ROOT.mkdir(parents=True, exist_ok=True)
    # Keep compiler cache in this project, never the previous project's environment.
    os.environ["CUPY_CACHE_DIR"] = str(RUNTIME_ROOT / "cupy-cache")
    checks = []
    scene = frame = None
    try:
        with GpuLease():
            from wave_twin.compatibility import check_cuda, check_sionna, cleanup_gpu

            try:
                for name, function in (
                    ("cuda_numpy_agreement", check_cuda),
                    ("sionna_free_space", check_sionna),
                ):
                    try:
                        output = function()
                        if name == "sionna_free_space":
                            measurements, scene, frame = output
                        else:
                            measurements = output
                        checks.append(
                            Check(
                                name=name,
                                status="passed",
                                detail="Executed numerical compatibility assertions",
                                measurements=measurements,
                            )
                        )
                    except (ImportError, ModuleNotFoundError) as exc:
                        checks.append(Check(name=name, status="blocked", detail=str(exc)))
                    except Exception as exc:
                        checks.append(
                            Check(name=name, status="failed", detail=f"{type(exc).__name__}: {exc}")
                        )
            finally:
                try:
                    cleanup_gpu()
                except Exception as exc:
                    checks.append(Check(name="gpu_cleanup", status="failed", detail=str(exc)))
            status = (
                "failed"
                if any(c.status == "failed" for c in checks)
                else "blocked"
                if any(c.status == "blocked" for c in checks)
                else "passed"
            )
            report = CompatibilityReport(
                captured_at=datetime.now(UTC).isoformat(),
                worker_pid=os.getpid(),
                status=status,
                packages=package_versions(),
                checks=checks,
                scene=scene,
                frame=frame,
            )
            data = report.model_dump(mode="json")
            atomic_json(args.output.resolve(), data)
            if args.output.resolve() != COMPATIBILITY_REPORT:
                atomic_json(COMPATIBILITY_REPORT, data)
            print(json.dumps(data, indent=2, allow_nan=False))
        return 0 if status == "passed" else 1
    except GpuBusyError as exc:
        print(json.dumps({"status": "busy", "reason": str(exc)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
