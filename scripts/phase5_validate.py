"""Frozen, leased, independent Phase 5 pilot. No reference input reaches a worker."""

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from wave_twin.adaptive_scenarios import presets, split
from wave_twin.adaptive_contracts import RiskPolicy
from wave_twin.research_contracts import (
    SchedulerConfig,
    DiscoverConfig,
    MethodConfig,
    ResearchRequest,
)
from wave_twin.research_storage import RUNS, create_run, read_run, read_frame
from wave_twin.storage import content_hash

ROOT = Path(__file__).resolve().parents[1]


def methods():
    p = RiskPolicy()
    result = {
        "full": MethodConfig(id="FULL", refresh_interval=None),
        "refit-k4": MethodConfig(refresh_interval=4),
        "distance-k4": MethodConfig(id="DISTANCE", refresh_interval=4),
        "discover-filtered": DiscoverConfig(refresh_interval=None),
        "discover-exhaustive": DiscoverConfig(refresh_interval=None, search_mode="exhaustive"),
        "discover-b6": DiscoverConfig(
            refresh_interval=None, search_mode="bounded", candidate_budget=6
        ),
    }
    for budget in (0, 1, 6, 24):
        for mode, label in [("ADAPT", "adapt"), ("ROUND_ROBIN", "round")]:
            result[f"{label}-b{budget}"] = SchedulerConfig(
                id=mode, candidate_budget=budget, policy=p
            )
    result["adapt-uniform"] = SchedulerConfig(
        candidate_budget=6, policy=p.model_copy(update={"uniform_risk": True})
    )
    result["adapt-no-age"] = SchedulerConfig(
        candidate_budget=6,
        policy=p.model_copy(
            update={"weights": p.weights.model_copy(update={"age": 0, "refresh_age": 0})}
        ),
    )
    result["adapt-no-quality"] = SchedulerConfig(
        candidate_budget=6, policy=p.model_copy(update={"discretionary_refresh": False})
    )
    result["adapt-identity"] = SchedulerConfig(
        candidate_budget=6, policy=p.model_copy(update={"candidate_order": "identity"})
    )
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--stamp")
    args = parser.parse_args()
    stamp = args.stamp or datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    out = ROOT / "docs/phase5" / (("smoke-" if args.smoke else "validation-") + stamp)
    out.mkdir(parents=True, exist_ok=True)
    configs = methods()
    scenarios = presets()
    plan = []
    for scenario in scenarios:
        labels = ["full", "refit-k4", "discover-b6", "round-b6", "adapt-b6"]
        if scenario.id in ("p5-controlled-multi", "p5-urban-multi"):
            labels += [
                "round-b1",
                "adapt-b1",
                "round-b24",
                "adapt-b24",
                "adapt-uniform",
                "adapt-no-age",
                "adapt-no-quality",
                "adapt-identity",
                "discover-filtered",
                "discover-exhaustive",
                "distance-k4",
            ]
        if scenario.id == "p5-controlled-stable":
            labels += ["adapt-b0", "round-b0"]
        if args.smoke:
            if scenario.id not in ("p5-controlled-multi", "p5-urban-multi"):
                continue
            labels = ["adapt-b6"]
        repeats = (
            2 if not args.smoke and scenario.id in ("p5-controlled-multi", "p5-urban-multi") else 1
        )
        for repeat in range(repeats):
            selected = (
                labels
                if not repeat
                else ["full", "refit-k4", "discover-b6", "round-b6", "adapt-b6"]
            )
            if (len(plan) + repeat) % 2:
                selected = list(reversed(selected))
            for label in selected:
                plan.append(
                    {
                        "scenario": scenario.model_dump(mode="json"),
                        "split": split(scenario.id),
                        "label": label,
                        "repeat": repeat,
                        "method": configs[label].model_dump(mode="json"),
                    }
                )
    freeze = {
        "frozen_at": datetime.now(UTC).isoformat(),
        "policy": RiskPolicy().model_dump(mode="json"),
        "policy_sha256": content_hash(RiskPolicy()),
        "plan": plan,
        "selection": "Physically scaled defaults; no optimization on held-out errors. Phase 4 scenarios are development evidence.",
        "source_sha256": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (ROOT / "src/wave_twin").glob("*.py")
        },
    }
    frozen = out / "frozen-plan.json"
    if frozen.exists():
        prior = json.loads(frozen.read_text(encoding="utf-8"))
        assert prior["plan"] == plan and prior["source_sha256"] == freeze["source_sha256"], (
            "Frozen source/plan changed; use a fresh run"
        )
    else:
        frozen.write_text(json.dumps(freeze, indent=2) + "\n", encoding="utf-8")
    report = {
        "status": "running",
        "frozen_plan_sha256": hashlib.sha256(frozen.read_bytes()).hexdigest(),
        "runs": [],
    }

    def save():
        (out / "validation.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    try:
        for entry in plan:
            request = ResearchRequest.model_validate(
                {"scenario": entry["scenario"], "method": entry["method"]}
            )
            identity = f"p5-{request.scenario.id}-{entry['label']}-r{entry['repeat']}-{stamp}"
            command = [
                sys.executable,
                "-m",
                "wave_twin.research_worker",
                "--root",
                str(RUNS),
                "--run-id",
                identity,
            ]
            if not (RUNS / identity / "run.json").exists():
                create_run(identity, request)
                child = subprocess.run(
                    command,
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=360,
                )
                (out / (identity + ".log")).write_text(
                    child.stdout + child.stderr, encoding="utf-8"
                )
                exit_code = child.returncode
            else:
                exit_code = None
            run = read_run(identity)
            report["runs"].append(
                {
                    "id": identity,
                    "scenario": run.scenario.id,
                    "label": entry["label"],
                    "repeat": entry["repeat"],
                    "split": entry["split"],
                    "state": run.state,
                    "frames": len(run.frames),
                    "exit_code": exit_code,
                    "command": command,
                    "guard": run.reference_recording_guard_active,
                }
            )
            save()
            assert run.state == "completed", run.error
            assert run.reference_recording_guard_active
            for i in range(run.expected_frames):
                frame = read_frame(identity, i)
                if frame.scheduler:
                    assert frame.scheduler.used_budget == frame.discovery.reconstruction_attempts
                    assert all(
                        r.executed <= run.method.policy.maximum_allocation
                        for r in frame.scheduler.receivers
                    )
            print(run.scenario.id, entry["label"], entry["repeat"], "passed", flush=True)
        report["status"] = "passed"
    except Exception as exc:
        report["status"] = "failed"
        report["error"] = repr(exc)
        raise
    finally:
        save()
        print(out, flush=True)


if __name__ == "__main__":
    main()
