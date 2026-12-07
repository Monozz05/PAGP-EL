"""Separate frozen native coverage capability study, queued after HOLD-4."""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

from filelock import FileLock

from wave_twin import coverage_storage as store
from wave_twin.coverage_contracts import CoverageConfig, CoverageTx
from wave_twin.evaluation import digest, fingerprint
from wave_twin.paths import PROJECT_ROOT
from wave_twin.scene_import import load_scene
from wave_twin.storage import atomic_json, read_atomic_text

ROOT = PROJECT_ROOT / "data/experiments/p9-coverage-v1"


def sources():
    paths = [Path(__file__), *sorted((PROJECT_ROOT / "src/wave_twin").glob("coverage*.py"))]
    return {p.relative_to(PROJECT_ROOT).as_posix(): digest(p) for p in paths}


def prepare():
    entries = []
    for label, scene, size in [("b1", "bengaluru-indiranagar-300", 200),
                               ("b2", "bengaluru-indiranagar-1200", 1000)]:
        base = CoverageConfig(scene_id=scene, size_m=(size, size), cell_size_m=5)
        for seed in [12001, 12002, 12003]:
            for samples in [100000, 500000, 1000000]:
                entries.append((f"{label}-samples-{samples}-seed-{seed}",
                                base.model_copy(update={"seed": seed, "samples_per_tx": samples})))
        entries.append((label + "-height-5", base.model_copy(update={"height_m": 5})))
        urban = load_scene(scene)
        transmitters = [CoverageTx(id="west", position_m=urban.defaults.entities[0].position_m,
                                  power_dbm=30),
                        CoverageTx(id="north", position_m=(*urban.defaults.entities[1].position_m[:2], 8),
                                   power_dbm=23)]
        entries.append((label + "-multi", base.model_copy(update={"transmitters": transmitters})))
        if label == "b2":
            for cell in [2, 10]:
                entries.append((label + f"-cell-{cell}", base.model_copy(update={"cell_size_m": cell})))
    # Explicitly reuse preserved Phase 8 physical snapshots; these are not new held-out motion.
    source = sorted((PROJECT_ROOT / "data/research-runs").glob("p8-b2-r16-v8-full-cpu-0-*/run.json"))[-1]
    source_data = json.loads(source.read_text())
    assert source_data["state"] == "completed"
    for index in [0, 2, 4]:
        entries.append((f"b2-snapshot-{index}", CoverageConfig(
            scene_id="bengaluru-indiranagar-1200", size_m=(1000, 1000),
            source_kind="research", source_run=source.parent.name, source_frame=index)))
    plan = dict(id=ROOT.name, implementation=fingerprint(), sources=sources(),
                snapshot_source_sha256=digest(source), snapshot_source=str(source),
                interpretation="Native matched-receiver noncoherent cell averages; independent of incremental links",
                entries=[dict(id=name, config=CoverageConfig.model_validate(config.model_dump()).model_dump(mode="json"))
                         for name, config in entries])
    ROOT.mkdir(exist_ok=False)
    atomic_json(ROOT / "coverage-plan.json", plan)
    (ROOT / "coverage-plan.sha256").write_text(digest(ROOT / "coverage-plan.json"))
    print(json.dumps(dict(prepared=len(entries))))


def checked_plan():
    assert digest(ROOT / "coverage-plan.json") == (ROOT / "coverage-plan.sha256").read_text()
    plan = json.loads((ROOT / "coverage-plan.json").read_text())
    assert plan["implementation"] == fingerprint() and plan["sources"] == sources()
    assert digest(Path(plan["snapshot_source"])) == plan["snapshot_source_sha256"]
    return plan


def execute(wait):
    plan = checked_plan()
    if wait:
        previous = PROJECT_ROOT / "data/experiments/p9-hold-v1/progress.json"
        main = PROJECT_ROOT / "data/experiments/p9-final-v2/progress.json"
        while True:
            status = json.loads(read_atomic_text(main))["state"]
            if status not in {"running", "completed"}:
                raise RuntimeError("Main evaluation stopped; coverage not started")
            if previous.exists():
                state = json.loads(read_atomic_text(previous))["state"]
                if state == "completed":
                    break
                if state != "running":
                    raise RuntimeError("HOLD study failed; coverage not started")
            time.sleep(5)
    progress = ROOT / "progress.json"
    if progress.exists():
        raise FileExistsError("Preserve previous attempts; inspect before retry")
    runs = ROOT / "runs"
    runs.mkdir(exist_ok=False)
    report = dict(state="running", runs=[])
    atomic_json(progress, report)
    with FileLock(str(runs) + ".supervisor.lock", timeout=0):
        for entry in plan["entries"]:
            checked_plan()
            config = CoverageConfig.model_validate(entry["config"])
            run = store.create_run(entry["id"], config, runs)
            command = [sys.executable, "-m", "wave_twin.coverage_worker", "--root", str(runs),
                       "--run-id", run.id]
            start = time.perf_counter()
            with (runs / run.id / "worker.log").open("w", encoding="utf-8") as log:
                child = subprocess.run(command, cwd=PROJECT_ROOT, stdout=log, stderr=log,
                                       timeout=900, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            row = dict(id=run.id, command=command, exit_code=child.returncode,
                       process_wall_s=time.perf_counter()-start,
                       state=store.read_run(run.id, runs).state,
                       preparation_time_s=run.preparation_time_s)
            report["runs"].append(row)
            if row["state"] != "completed" or child.returncode:
                report["state"] = "failed"
                atomic_json(progress, report)
                raise RuntimeError("Native coverage worker failed; evidence preserved")
            result = store.result(run.id, runs)
            row.update(shape=result["shape"], timings_s=result["timings_s"],
                       result_sha256=digest(runs / run.id / "result.json"))
            atomic_json(progress, report)
            print(f"Native coverage {run.id} completed", flush=True)
    report["state"] = "completed"
    atomic_json(progress, report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--wait-for-hold", action="store_true")
    args = parser.parse_args()
    if args.prepare:
        prepare()
    else:
        execute(args.wait_for_hold)
