"""Post-recording evaluation and descriptive timing statistics. No GPU use."""

import argparse
import cProfile
import io
import json
import pstats
from collections import defaultdict
from pathlib import Path

import numpy as np

from wave_twin.discovery import SurfaceCatalogue
from wave_twin.discovery_metrics import recording_events
from wave_twin.dynamic_scenes import dynamic_scene
from wave_twin.motion import state_at
from wave_twin.research_contracts import DiscoverConfig
from wave_twin.research_storage import read_frame, read_run
from wave_twin.topology import SurfaceIndex, Visibility


def distribution(values):
    return (
        {
            "n": len(values),
            "median": float(np.median(values)),
            "p95": float(np.percentile(values, 95)),
            "iqr": float(np.percentile(values, 75) - np.percentile(values, 25)),
            "min": float(min(values)),
            "max": float(max(values)),
        }
        if values
        else None
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    out = parser.parse_args().directory
    report = json.loads((out / "validation.json").read_text())
    assert report["status"] == "passed"
    result = {
        "source": str(out / "validation.json"),
        "scope": "Descriptive pilot, 17 frames/run; first frame excluded from steady samples; repeats alternate method order. Not independent publication-scale samples.",
        "comparisons": [],
        "timing_groups": [],
    }
    for comparison in report["comparisons"]:
        ref, run = read_run(comparison["reference_run"]), read_run(comparison["method_run"])
        fs = [read_frame(run.id, i) for i in range(len(run.frames))]
        events = recording_events(
            [read_frame(ref.id, i) for i in range(len(ref.frames))], fs, ref, run
        )
        (out / (run.id + "-events.json")).write_text(json.dumps(events, indent=2) + "\n")
        row = {k: v for k, v in comparison.items() if k != "search_accounting"}
        row["events"] = {k: v for k, v in events.items() if k != "frames"}
        counters = [
            "surfaces_considered",
            "safely_filtered",
            "reconstruction_attempts",
            "visibility_checks",
            "coefficient_evaluations",
            "duplicate_candidates",
            "rejected_candidates",
            "accepted_candidates",
            "unsupported_candidates",
            "uncertain_candidates",
        ]
        row["candidate_totals"] = {
            key: sum(getattr(f.discovery, key, 0) for f in fs if f.discovery) for key in counters
        }
        row["rejection_reasons"] = {}
        for f in fs:
            if f.discovery:
                for reason, n in f.discovery.rejection_reasons.items():
                    row["rejection_reasons"][reason] = row["rejection_reasons"].get(reason, 0) + n
        row["unmatched_discovered"] = [
            {
                "frame": i,
                "path": p.model_dump(mode="json"),
                "audit": next(
                    a.model_dump(mode="json") for a in f.path_audits if a.path_id == p.id
                ),
            }
            for i, f in enumerate(fs)
            for p in f.frame.paths
            if p.state == "discovered" and p.id in events["frames"][i]["additional_method_path_ids"]
        ]
        result["comparisons"].append(row)
    groups = defaultdict(list)
    for record in report["runs"]:
        groups[(record["scenario"], record["label"])].append(record)
    for (scenario, label), records in groups.items():
        runs = [read_run(r["id"]) for r in records]
        keys = sorted({k for r in runs for f in r.frames[1:] for k in f.timings_s})
        result["timing_groups"].append(
            {
                "scenario": scenario,
                "label": label,
                "runs": [r.id for r in runs],
                "run_timings_s": [r.timings_s for r in runs],
                "first_frame_ms": distribution(
                    [r.frames[0].timings_s["frame_end_to_end"] * 1000 for r in runs]
                ),
                "steady_ms": {
                    k: distribution(
                        [f.timings_s.get(k, 0) * 1000 for r in runs for f in r.frames[1:]]
                    )
                    for k in keys
                },
                "per_run_steady_median_ms": [
                    float(np.median([f.timings_s["frame_end_to_end"] * 1000 for f in r.frames[1:]]))
                    for r in runs
                ],
            }
        )
    (out / "analysis.json").write_text(json.dumps(result, indent=2) + "\n")
    # Isolated CPU profile, outside timed matrix. Actual fixed development geometry.
    run = read_run(
        next(
            r["id"]
            for r in report["runs"]
            if r["scenario"] == "p4-urban-near-reflections" and r["label"] == "discover-filtered"
        )
    )
    scene = dynamic_scene(run.scenario.scene_id)
    cat = SurfaceCatalogue(
        SurfaceIndex(scene.scene.meshes, scene.scene_sha256),
        {m.id: m.radio_model for m in scene.scene.materials},
        run.scenario.solver.frequency_hz,
    )
    visibility = Visibility(scene.scene.meshes)
    profiler = cProfile.Profile()
    profiler.enable()
    for _ in range(3):
        for i in range(1, 17):
            entities, _ = state_at(run.scenario, i)
            cat.search(
                entities,
                visibility,
                DiscoverConfig(refresh_interval=None),
                run.scenario.solver,
                "profile-only",
                i,
            )
    profiler.disable()
    profiler.dump_stats(str(out / "candidate-profile.pstats"))
    stream = io.StringIO()
    pstats.Stats(profiler, stream=stream).strip_dirs().sort_stats("cumtime").print_stats(45)
    (out / "candidate-profile.txt").write_text(stream.getvalue())
    print(
        json.dumps(
            {
                "status": "passed",
                "runs": len(report["runs"]),
                "frames": sum(r["frames"] for r in report["runs"]),
                "comparisons": len(result["comparisons"]),
            }
        )
    )


if __name__ == "__main__":
    main()
