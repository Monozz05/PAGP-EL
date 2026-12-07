"""Phase 4 baseline reproduction before production discovery changes."""

import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from phase3_validate import summarize
from wave_twin.comparison import compare_frames
from wave_twin.research_contracts import MethodConfig, ResearchRequest
from wave_twin.research_scenarios import presets
from wave_twin.research_storage import RUNS, create_run, read_frame, read_run

ROOT = Path(__file__).resolve().parents[1]


def main():
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    out = ROOT / "docs/phase4" / ("baseline-" + stamp)
    out.mkdir(parents=True)
    report = {
        "status": "running",
        "runs": [],
        "comparisons": [],
        "purpose": "Fresh reproduction of accepted Phase 3 before DISCOVER implementation",
    }

    def save():
        (out / "baseline.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    for s in presets():
        if s.id not in (
            "p3-los-birth",
            "p3-reflection-blocker",
            "p3-urban-reflections",
            "p3-planar-motion",
        ):
            continue
        reference = None
        for method, label in [
            (MethodConfig(id="FULL", refresh_interval=None), "full"),
            (MethodConfig(id="REFIT", refresh_interval=None), "refit-off"),
            (MethodConfig(id="REFIT", refresh_interval=4), "refit-k4"),
        ]:
            identity = f"p4-baseline-{s.id[3:]}-{label}-{stamp}"
            create_run(identity, ResearchRequest(scenario=s, method=method))
            command = [
                sys.executable,
                "-m",
                "wave_twin.research_worker",
                "--root",
                str(RUNS),
                "--run-id",
                identity,
            ]
            result = subprocess.run(
                command,
                cwd=ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=240,
            )
            (out / (identity + ".log")).write_text(result.stdout + result.stderr, encoding="utf-8")
            run = read_run(identity)
            report["runs"].append(
                {
                    "id": identity,
                    "scenario": s.id,
                    "method": method.model_dump(),
                    "command": command,
                    "exit_code": result.returncode,
                    "state": run.state,
                    "frames": len(run.frames),
                }
            )
            save()
            assert result.returncode == 0 and run.state == "completed", run.error
            if reference is None:
                reference = run
            else:
                rows = [
                    compare_frames(
                        read_frame(reference.id, i), read_frame(run.id, i), reference, run
                    )
                    for i in range(run.expected_frames)
                ]
                report["comparisons"].append(summarize(reference, run, rows))
                (out / (identity + "-comparison.json")).write_text(
                    json.dumps([r.model_dump(mode="json") for r in rows], indent=2),
                    encoding="utf-8",
                )
            save()
            print(identity, "passed", flush=True)
    off = {
        r["method_run"].split("-refit-")[0]: r
        for r in report["comparisons"]
        if r["method"]["refresh_interval"] is None
    }
    assert next(v for k, v in off.items() if "los-birth" in k)["missing_paths"] == 13
    assert next(v for k, v in off.items() if "reflection-blocker" in k)["missing_paths"] == 6
    urban = next(v for k, v in off.items() if "urban-reflections" in k)
    assert urban["full_solver_calls"] == 17 and urban["reused_paths"] == 0
    report["status"] = "passed"
    save()
    print(out, flush=True)


if __name__ == "__main__":
    main()
