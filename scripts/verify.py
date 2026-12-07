"""Run software checks into a fresh evidence directory. GPU/browser probes remain explicit."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    evidence = ROOT / "docs" / "phase9" / ("verification-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    logs = evidence / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    # Fresh per-run temp root: a leftover pytest-of-<user> directory created under another
    # process identity can be unreadable and must not be deleted or re-permissioned here.
    scratch = ROOT / ".runtime" / "pytest" / evidence.name
    scratch.mkdir(parents=True, exist_ok=True)
    environment = os.environ.copy()
    environment["PYTEST_DEBUG_TEMPROOT"] = str(scratch)
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if npm is None:
        raise SystemExit("npm is not available on PATH")
    jobs = [
        ("python-lint", [sys.executable, "-m", "ruff", "check", "src", "tests"]),
        ("python-tests", [sys.executable, "-m", "pytest", "-q",
                          "--junitxml=" + str(evidence / "python-tests.xml")]),
        ("pip-check", [sys.executable, "-m", "pip", "check"]),
        ("frontend-types", [npm, "run", "typecheck"]),
        ("frontend-lint", [npm, "run", "lint"]),
        ("frontend-tests", [npm, "test"]),
        ("production-build", [npm, "run", "build"]),
    ]
    results = []
    for name, command in jobs:
        start = time.perf_counter()
        completed = subprocess.run(command, cwd=ROOT, env=environment,
                                   capture_output=True, text=True, encoding="utf-8",
                                   errors="replace", timeout=180)
        output = completed.stdout + completed.stderr
        (logs / f"{name}.txt").write_text(output, encoding="utf-8")
        results.append({"name": name, "command": command, "exit_code": completed.returncode,
                        "wall_seconds": time.perf_counter() - start,
                        "log": f"logs/{name}.txt"})
        print(f"{name}: exit {completed.returncode}", flush=True)
        if completed.returncode:
            print(output, flush=True)
    (evidence / "verification.json").write_text(json.dumps({
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "scope": "Phase 0 through Phase 9 software checks; GPU and browser probes are separate evidence",
        "checks": results,
    }, indent=2) + "\n", encoding="utf-8")
    doctor = subprocess.check_output([sys.executable, "-m", "wave_twin", "doctor"], cwd=ROOT)
    (evidence / "environment-final.json").write_bytes(doctor)
    return int(any(result["exit_code"] for result in results))


if __name__ == "__main__":
    raise SystemExit(main())

