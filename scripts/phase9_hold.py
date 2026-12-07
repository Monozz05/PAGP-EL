"""Independent HOLD-4 auxiliary runs; no active stale geometry or reference access."""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

from wave_twin.dynamic_contracts import Scenario
from wave_twin.evaluation import digest, fingerprint, load_plan
from wave_twin.paths import PROJECT_ROOT
from wave_twin.storage import atomic_json, content_hash, read_atomic_text

ROOT = PROJECT_ROOT / "data/experiments/p9-hold-v1"
MAIN = PROJECT_ROOT / "data/experiments/p9-final-v2"


def source_hashes():
    return {name: digest(PROJECT_ROOT / name) for name in
            ["scripts/phase9_hold.py", "scripts/phase5_auxiliary.py"]}


def prepare():
    plan = load_plan(MAIN)
    chosen = [t for t in plan.trials if t.variant == "FULL" and
              (t.realization.startswith("p9-physics-planar-") or
               t.realization.startswith("p9-scheduling-1-"))]
    assert len(chosen) == 10
    ROOT.mkdir(exist_ok=False)
    entries = []
    for trial in chosen:
        scenario = trial.request.scenario
        path = ROOT / (scenario.id + ".json")
        path.write_text(scenario.model_dump_json(indent=2), encoding="utf-8")
        entries.append(dict(id=scenario.id, scenario_sha256=content_hash(scenario),
                            file_sha256=digest(path), reference_trial_id=trial.id))
    manifest = dict(id=ROOT.name, K=4, entries=entries, sources=source_hashes(),
                    implementation=fingerprint(), main_plan_sha256=digest(MAIN / "plan.json"),
                    scientific_scope="Independent held channels only; no active geometry")
    atomic_json(ROOT / "hold-plan.json", manifest)
    (ROOT / "hold-plan.sha256").write_text(digest(ROOT / "hold-plan.json"))
    print(json.dumps(dict(prepared=len(entries))))


def checked_plan():
    assert digest(ROOT / "hold-plan.json") == (ROOT / "hold-plan.sha256").read_text()
    plan = json.loads((ROOT / "hold-plan.json").read_text())
    assert plan["sources"] == source_hashes()
    assert plan["implementation"] == fingerprint()
    assert plan["main_plan_sha256"] == digest(MAIN / "plan.json")
    return plan


def worker(identity):
    plan = checked_plan()
    entry = next(e for e in plan["entries"] if e["id"] == identity)
    scenario_path = ROOT / (identity + ".json")
    assert digest(scenario_path) == entry["file_sha256"]
    scenario = Scenario.model_validate_json(scenario_path.read_bytes())
    assert content_hash(scenario) == entry["scenario_sha256"]
    # The reused executable holds only its own fresh Sionna channel. The guards
    # also prohibit access to all final-matrix recordings, independent of IDs.
    from wave_twin.research_isolation import install_recording_guard
    install_recording_guard(MAIN / "runs", "p9-hold-no-reference-access")
    from phase5_auxiliary import worker as hold_worker
    hold_worker("hold", scenario, ROOT / identity)


def execute(wait):
    plan = checked_plan()
    if wait:
        while True:
            main = json.loads(read_atomic_text(MAIN / "progress.json"))
            if main["state"] == "completed":
                break
            if main["state"] != "running":
                raise RuntimeError("Main matrix stopped; auxiliary studies not started")
            time.sleep(5)
    progress = ROOT / "progress.json"
    if progress.exists():
        raise FileExistsError("Preserve auxiliary attempts; inspect before retrying")
    report = dict(state="running", runs=[])
    atomic_json(progress, report)
    for entry in plan["entries"]:
        checked_plan()
        out = ROOT / entry["id"]
        out.mkdir(exist_ok=False)
        command = [sys.executable, __file__, "--worker", entry["id"]]
        start = time.perf_counter()
        with (out / "worker.log").open("w", encoding="utf-8") as log:
            result = subprocess.run(command, cwd=PROJECT_ROOT, stdout=log, stderr=log,
                                    timeout=900, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        row = dict(id=entry["id"], exit_code=result.returncode,
                   process_wall_s=time.perf_counter() - start, command=command)
        report["runs"].append(row)
        if result.returncode:
            report["state"] = "failed"
            atomic_json(progress, report)
            raise RuntimeError("HOLD worker failed; logs and partial results preserved")
        artifact = json.loads((out / "results.json").read_text())
        assert artifact["K"] == 4 and artifact["scenario_sha256"] == entry["scenario_sha256"]
        scenario = Scenario.model_validate_json((ROOT / (entry["id"] + ".json")).read_bytes())
        assert len(artifact["rows"]) == scenario.clock.frame_count
        assert all(r["active_geometry"] is None and r["source_frame"] == (i // 4) * 4
                   and r["full_calls"] == int(i % 4 == 0)
                   for i, r in enumerate(artifact["rows"]))
        atomic_json(out / "seal.json", dict(
            plan_sha256=digest(ROOT / "hold-plan.json"),
            files={p.name: digest(p) for p in out.glob("*.json")},
        ))
        atomic_json(progress, report)
        print(f"HOLD-4 {entry['id']} completed", flush=True)
    report["state"] = "completed"
    atomic_json(progress, report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--wait-for-matrix", action="store_true")
    parser.add_argument("--worker")
    args = parser.parse_args()
    if args.prepare:
        prepare()
    elif args.worker:
        worker(args.worker)
    else:
        execute(args.wait_for_matrix)
