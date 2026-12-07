"""Read-only environment probe; no solver imports, CUDA context, installs, or Git.

Run: python scripts/diagnostics/phase0_probe.py
An optional --output writes a new JSON file, refusing to overwrite evidence.
Command timings are probe wall times, never application performance results.
"""

import argparse
import importlib.metadata
import json
import platform
from pathlib import Path
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone


def command(argv):
    executable = shutil.which(argv[0])
    if not executable:
        return {"command": argv, "status": "not_found", "exit_code": None}
    started = time.perf_counter()
    try:
        result = subprocess.run(
            [executable, *argv[1:]], capture_output=True, text=True,
            errors="replace", timeout=20, check=False,
        )
        return {
            "command": argv, "executable": executable,
            "status": "executed", "exit_code": result.returncode,
            "stdout": result.stdout.strip(), "stderr": result.stderr.strip(),
            "probe_wall_seconds": round(time.perf_counter() - started, 4),
        }
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"command": argv, "status": "blocked", "error": str(exc), "exit_code": None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    names = (
        "sionna", "sionna-rt", "mitsuba", "drjit", "cupy", "cupy-cuda11x",
        "cupy-cuda12x", "cupy-cuda13x", "numpy", "fastapi", "uvicorn",
        "pytest", "playwright",
    )
    packages = {}
    for name in names:
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    probes = [
        ["node", "--version"], ["npm.cmd", "--version"],
        ["nvidia-smi", "--query-gpu=name,memory.total,driver_version,utilization.gpu,memory.used", "--format=csv,noheader"],
        ["nvidia-smi", "--version"], ["nvcc", "--version"],
    ]
    result = {
        "captured_at_ist": datetime.now(timezone(timedelta(hours=5, minutes=30))).isoformat(),
        "workspace": str(root),
        "workspace_top_level_at_probe": sorted(p.name for p in root.iterdir()),
        "scope": "Host metadata only; not solver correctness or application performance",
        "system": platform.platform(),
        "python": {"executable": sys.executable, "version": sys.version,
                   "prefix": sys.prefix, "base_prefix": sys.base_prefix},
        "package_metadata": packages,
        "commands": [command(argv) for argv in probes],
        "cuda_initialized_by_probe": False,
    }
    text = json.dumps(result, indent=2)
    if args.output:
        output = args.output.resolve()
        if not output.is_relative_to(root):
            parser.error("--output must be inside the project folder")
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8") as stream:
            stream.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
