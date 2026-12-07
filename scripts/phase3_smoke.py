"""Small genuine FULL/REFIT worker gate before broader evaluation or UI integration."""

import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

from wave_twin.dynamic_scenes import demos
from wave_twin.research_contracts import MethodConfig, ResearchRequest
from wave_twin.research_storage import create_run, read_frame, read_run

ROOT = Path(__file__).resolve().parents[1]


def main():
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    out = ROOT / "docs/phase3" / ("engine-smoke-" + stamp)
    out.mkdir(parents=True)
    report = {"purpose": "genuine CUDA/CPU engine gate, no fabricated channels", "runs": []}
    for identity in ["free-space-motion", "controlled-reflection", "urban-moving-receiver"]:
        scenario = next(s for s in demos() if s.id == identity).model_copy(deep=True)
        scenario.id = "phase3-" + scenario.id
        scenario.solver.max_depth = min(1, scenario.solver.max_depth)
        for method in ["FULL", "REFIT", "DISTANCE"]:
            request = ResearchRequest(
                scenario=scenario, method=MethodConfig(id=method, refresh_interval=8)
            )
            run_id = f"p3-smoke-{identity}-{method.lower()}-{stamp}"
            run = create_run(run_id, request)
            command = [
                sys.executable,
                "-m",
                "wave_twin.research_worker",
                "--root",
                str(ROOT / "data/research-runs"),
                "--run-id",
                run.id,
            ]
            child = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=240)
            (out / (run_id + ".log")).write_text(child.stdout + child.stderr, encoding="utf-8")
            run = read_run(run_id)
            assert child.returncode == 0 and run.state == "completed", run.error
            frames = [read_frame(run_id, i) for i in range(run.expected_frames)]
            row = {
                "id": run_id,
                "scenario": scenario.id,
                "method": method,
                "exit_code": child.returncode,
                "frames": len(frames),
                "full_calls": sum(f.accounting.full_solver_calls for f in frames),
                "reused_paths": sum(f.accounting.validated_reused_paths for f in frames),
                "refresh_reasons": [f.accounting.refresh_reasons for f in frames],
            }
            report["runs"].append(row)
            (out / "smoke.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
            print(row, flush=True)
    report["status"] = "passed"
    (out / "smoke.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
