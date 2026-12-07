"""Derive review tables from recorded measurements; never generate solver evidence."""
import hashlib
import json
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/phase2"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def main():
    validation_path = OUT / "validation-20261206T140205Z/validation.json"
    validation = read(validation_path)
    assert validation["status"] == "passed"
    rows = []
    for result in validation["runs"]:
        run = read(ROOT / "data/dynamic-runs" / result["id"] / "run.json")
        frames = result["frame_timings"]
        steady = frames[1:]
        row = {
            "scenario": result["scenario_id"], "run_id": run["id"],
            "frames": len(frames), "vehicles": len(run["scenario"]["vehicles"]),
            "receivers": len(run["scenario"]["receivers"]),
            "clock": run["scenario"]["clock"],
            "solver": {k: v for k, v in run["scenario"]["solver"].items() if k != "entities"},
            "checks": result["checks"], "worker_timings_s": result["timings_s"],
            "first_frame_s": frames[0],
            "steady_median_s": {key: median(f[key] for f in steady) for key in steady[0]},
            "steady_total_frame_min_s": min(f["frame_compute_and_write"] for f in steady),
            "steady_total_frame_max_s": max(f["frame_compute_and_write"] for f in steady),
            "frame_bytes": result["bytes"], "gpu_memory": result["gpu_memory"],
        }
        rows.append(row)
    performance_path = max(OUT.glob("performance-*.json"), key=lambda p: p.stat().st_mtime_ns)
    performance = read(performance_path)
    write("measurements.json", {
        "derived_from": [str(validation_path.relative_to(ROOT)), str(performance_path.relative_to(ROOT))],
        "scope": "Descriptive short-run measurements; no speedup, field-validation or path-completeness claim",
        "scenarios": rows,
        "rendering": {key: {k: v for k, v in performance[key].items() if k != "frameTimesMs"}
                      for key in ["before", "during", "pausedNavigation", "playback", "after"]},
        "lifecycle": {"cancelled_run_id": performance["cancelled_run"]["id"],
                      "preserved_frames": len(performance["cancelled_run"]["frames"]),
                      "recovery_run_id": performance["recovery_run"],
                      "worker_timings_s": performance["cancelled_run"]["timings_s"]},
        "resources": {key: performance[key] for key in ["idle_frames_1500ms", "resources_before", "resources_after", "cache"]},
    })
    baseline_path = ROOT / "backups/before-phase2-20261206T135342Z/inventory.json"
    baseline = {f["path"]: f for f in read(baseline_path)}
    candidates = set(baseline)
    for directory in ["src", "tests", "scripts", "contracts", "frontend/src", "frontend/e2e"]:
        for path in (ROOT / directory).rglob("*"):
            if path.is_file() and path.suffix in {".py", ".ts", ".tsx", ".css", ".json", ".mjs"}:
                candidates.add(path.relative_to(ROOT).as_posix())
    for directory in [ROOT, ROOT / "frontend", ROOT / "docs", OUT]:
        for path in directory.iterdir():
            if path.is_file() and path.suffix in {".md", ".toml", ".json", ".ts", ".mjs"}:
                if directory != OUT or path.suffix == ".md":
                    candidates.add(path.relative_to(ROOT).as_posix())
    changes = []
    for name in sorted(candidates):
        path = ROOT / name
        old = baseline.get(name)
        current = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
        if old and current == old["sha256"]:
            continue
        changes.append({"path": name, "status": "removed" if current is None else "changed" if old else "added",
                        "before_sha256": old["sha256"] if old else None, "after_sha256": current})
    write("source-changes.json", {"baseline": str(baseline_path.relative_to(ROOT)),
                                  "scope": "Source, contracts and documentation; excludes datasets, dependencies, runtime and evidence payloads",
                                  "counts": {status: sum(c["status"] == status for c in changes) for status in ["added", "changed", "removed"]},
                                  "files": changes})
    print(json.dumps({"frames": sum(r["frames"] for r in rows), "performance": performance_path.name,
                      "source_changes": len(changes)}))


if __name__ == "__main__":
    main()
