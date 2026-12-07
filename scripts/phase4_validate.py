"""Manageable Phase 4 pilot; owned leased workers, then isolated comparisons."""

import json, subprocess, sys, hashlib
from datetime import UTC, datetime
from pathlib import Path
from phase3_validate import summarize as original_summary
from copy import deepcopy


def summarize(reference, method, rows):
    # Zero only for a known candidate stage not executed on FULL/early-fallback frames.
    method = deepcopy(method)
    keys = {key for f in method.frames for key in f.timings_s if key.startswith("candidate_")}
    for f in method.frames:
        for key in keys:
            f.timings_s.setdefault(key, 0.0)
    return original_summary(reference, method, rows)


from wave_twin.comparison import compare_frames
from wave_twin.discovery_scenarios import presets
from wave_twin.research_contracts import DiscoverConfig, MethodConfig, ResearchRequest
from wave_twin.research_storage import RUNS, create_run, read_run, read_frame

ROOT = Path(__file__).resolve().parents[1]


def main():
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    out = ROOT / "docs/phase4" / ("validation-" + stamp)
    out.mkdir(parents=True)
    report = {
        "status": "running",
        "purpose": "Fixed short supported-model pilots; not complete physical paths or general speedup",
        "runs": [],
        "comparisons": [],
        "source_sha256": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (ROOT / "src/wave_twin").glob("*.py")
        },
    }

    def save():
        (out / "validation.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    methods = {
        "full": MethodConfig(id="FULL", refresh_interval=None),
        "refit-off": MethodConfig(refresh_interval=None),
        "refit-k4": MethodConfig(refresh_interval=4),
        "discover-exhaustive": DiscoverConfig(refresh_interval=None, search_mode="exhaustive"),
        "discover-filtered": DiscoverConfig(refresh_interval=None),
        "discover-k4": DiscoverConfig(refresh_interval=4),
        **{
            f"discover-budget-{b}": DiscoverConfig(
                refresh_interval=None, search_mode="bounded", candidate_budget=b
            )
            for b in (0, 1, 8)
        },
    }
    for number, scenario in enumerate(presets()):
        labels = ["full", "refit-off", "discover-filtered"]
        if scenario.id in ("p4-reflection-entry", "p4-urban-near-reflections"):
            labels = list(methods)
        elif scenario.id in ("p3-los-obstruction", "p4-reflection-restoration", "p3-los-birth"):
            labels += ["refit-k4", "discover-k4"]
        repeats = 3 if scenario.id in ("p4-reflection-entry", "p4-urban-near-reflections") else 1
        for repeat in range(repeats):
            selected = (
                labels
                if repeat == 0
                else ["full", "refit-off", "discover-exhaustive", "discover-filtered"]
            )
            if (number + repeat) % 2:
                selected = list(reversed(selected))
            made = {}
            for label in selected:
                method = methods[label]
                identity = f"p4-{scenario.id}-{label}-r{repeat}-{stamp}"
                request = ResearchRequest(scenario=scenario, method=method)
                create_run(identity, request)
                (out / (identity + "-request.json")).write_text(
                    request.model_dump_json(indent=2), encoding="utf-8"
                )
                command = [
                    sys.executable,
                    "-m",
                    "wave_twin.research_worker",
                    "--root",
                    str(RUNS),
                    "--run-id",
                    identity,
                ]
                child = subprocess.run(
                    command,
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=300,
                )
                (out / (identity + ".log")).write_text(
                    child.stdout + child.stderr, encoding="utf-8"
                )
                run = read_run(identity)
                report["runs"].append(
                    {
                        "id": identity,
                        "scenario": scenario.id,
                        "label": label,
                        "repeat": repeat,
                        "command": command,
                        "exit_code": child.returncode,
                        "state": run.state,
                        "frames": len(run.frames),
                        "guard": run.reference_recording_guard_active,
                    }
                )
                save()
                assert child.returncode == 0 and run.state == "completed", run.error
                for i in range(run.expected_frames):
                    read_frame(identity, i)
                made[label] = run
                print(scenario.id, label, repeat, "passed", flush=True)
            reference = made["full"]
            for label, run in made.items():
                if label == "full":
                    continue
                rows = [
                    compare_frames(
                        read_frame(reference.id, i), read_frame(run.id, i), reference, run
                    )
                    for i in range(run.expected_frames)
                ]
                summary = summarize(reference, run, rows)
                summary["label"] = label
                summary["repeat"] = repeat
                summary["scenario"] = scenario.id
                frames = [read_frame(run.id, i) for i in range(run.expected_frames)]
                summary["independently_discovered_paths"] = sum(
                    f.accounting.independently_discovered_paths for f in frames
                )
                summary["restored_paths"] = sum(
                    f.discovery.restored_paths for f in frames if f.discovery
                )
                summary["search_truncated_frames"] = sum(
                    bool(f.discovery and f.discovery.budget_truncated) for f in frames
                )
                summary["search_accounting"] = [
                    f.discovery.model_dump(mode="json") if f.discovery else None for f in frames
                ]
                report["comparisons"].append(summary)
                (out / (run.id + "-comparison.json")).write_text(
                    json.dumps([r.model_dump(mode="json") for r in rows], indent=2),
                    encoding="utf-8",
                )
                save()
    # Gates distinguish genuinely recovered births from a FULL refresh.
    for scenario in (
        "p3-los-birth",
        "p3-los-obstruction",
        "p4-receiver-los-birth",
        "p4-reflection-entry",
        "p4-reflection-restoration",
    ):
        row = next(
            c
            for c in report["comparisons"]
            if c["scenario"] == scenario and c["label"] == "discover-filtered"
        )
        assert row["full_solver_calls"] == 1, (scenario, row["full_solver_calls"])
        assert row["independently_discovered_paths"] > 0, scenario
        assert row["missing_paths"] == 0, (scenario, row["missing_paths"])
    for scenario in ("p4-reflection-entry", "p4-urban-near-reflections"):
        for repeat in range(3):
            exhaustive = next(
                c
                for c in report["comparisons"]
                if c["scenario"] == scenario
                and c["label"] == "discover-exhaustive"
                and c["repeat"] == repeat
            )
            filtered = next(
                c
                for c in report["comparisons"]
                if c["scenario"] == scenario
                and c["label"] == "discover-filtered"
                and c["repeat"] == repeat
            )
            for i in range(17):
                a, b = (
                    read_frame(exhaustive["method_run"], i),
                    read_frame(filtered["method_run"], i),
                )
                assert {x.topology_id for x in a.path_audits} == {
                    x.topology_id for x in b.path_audits
                }
    report["status"] = "passed"
    save()
    print(out, flush=True)


if __name__ == "__main__":
    main()
