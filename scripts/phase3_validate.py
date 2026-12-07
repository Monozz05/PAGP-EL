"""Small paired validation pilots. Algorithms execute before offline comparison.

The worker receives only its own configuration/record ID, never a reference ID.
Every raw recording and failed attempt is retained. No large-scale research claim.
"""

import argparse
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from statistics import median

from wave_twin.comparison import compare_frames
from wave_twin.dynamic_storage import save_scenario
from wave_twin.electromagnetics import path_coefficient
from wave_twin.research_contracts import MethodConfig, ResearchRequest
from wave_twin.research_scenarios import presets
from wave_twin.research_storage import RUNS, create_run, read_frame, read_run

ROOT = Path(__file__).resolve().parents[1]


def summarize(reference, method, rows):
    ref = sum(r.matched_reference_energy for r in rows)
    error = sum(r.matched_complex_error_energy for r in rows)
    channel_ref = sum(link.reference_channel_energy for r in rows for link in r.links)
    channel_err = sum(link.channel_error_energy for r in rows for link in r.links)
    ref_times = [f.timings_s["frame_end_to_end"] for f in reference.frames]
    met_times = [f.timings_s["frame_end_to_end"] for f in method.frames]
    return {
        "reference_run": reference.id,
        "method_run": method.id,
        "method": method.method.model_dump(mode="json"),
        "matched_paths": sum(len(r.matched_paths) for r in rows),
        "missing_paths": sum(len(r.missing_reference_path_ids) for r in rows),
        "additional_paths": sum(len(r.additional_method_path_ids) for r in rows),
        "ambiguous_reference_paths": sum(len(r.ambiguous_reference_path_ids) for r in rows),
        "reference_paths": sum(r.reference_paths for r in rows),
        "method_paths": sum(r.method_paths for r in rows),
        "matched_coefficient_nmse": error / ref if ref else None,
        "aggregate_channel_nmse": channel_err / channel_ref if channel_ref else None,
        "maximum_matched_reflection_point_error_m": max(
            (p.reflection_point_error_m for r in rows for p in r.matched_paths), default=None
        ),
        "maximum_matched_delay_error_s": max(
            (p.delay_error_s for r in rows for p in r.matched_paths), default=None
        ),
        "full_solver_calls": sum(f.full_solver_calls for f in method.frames),
        "reused_paths": sum(f.reused_paths for f in method.frames),
        "reference_first_frame_s": ref_times[0],
        "method_first_frame_s": met_times[0],
        "reference_steady_median_s": median(ref_times[1:]),
        "method_steady_median_s": median(met_times[1:]),
        "reference_all_frame_sum_s": sum(ref_times),
        "method_all_frame_sum_s": sum(met_times),
        "reference_worker_timings_s": reference.timings_s,
        "method_worker_timings_s": method.timings_s,
        "reference_steady_component_medians_s": {
            key: median(f.timings_s[key] for f in reference.frames[1:])
            for key in reference.frames[1].timings_s
        },
        "method_steady_component_medians_s": {
            key: median(f.timings_s[key] for f in method.frames[1:])
            for key in method.frames[1].timings_s
        },
        "scope": "Short paired pilot; descriptive timings include refresh/validation overhead. No general speedup or field-accuracy claim.",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--stamp", help="Resume analysis/remaining fresh runs for an existing evidence directory"
    )
    args = parser.parse_args()
    stamp = args.stamp or datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    out = ROOT / "docs/phase3" / ("validation-" + stamp)
    out.mkdir(parents=True, exist_ok=True)
    report_path = out / "validation.json"
    report = (
        json.loads(report_path.read_text())
        if report_path.exists()
        else {
            "purpose": "Controlled numerical validation and short paired urban pilots; not field calibration or final research",
            "captured_at": datetime.now(UTC).isoformat(),
            "runs": [],
            "comparisons": [],
            "checks": {},
            "status": "running",
        }
    )

    def save():
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    def execute(scenario, method, suffix):
        identity = f"{scenario.id}-{suffix}-{stamp}"
        if (RUNS / identity / "run.json").exists():
            run = read_run(identity)
            assert run.state == "completed", (
                "Existing incomplete/failed evidence is immutable; use a fresh validation timestamp"
            )
            return run
        request = ResearchRequest(scenario=scenario, method=method)
        (out / (identity + "-request.json")).write_text(
            request.model_dump_json(indent=2), encoding="utf-8"
        )
        create_run(identity, request)
        command = [
            sys.executable,
            "-m",
            "wave_twin.research_worker",
            "--root",
            str(RUNS),
            "--run-id",
            identity,
        ]
        child = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=240)
        (out / (identity + ".log")).write_text(child.stdout + child.stderr, encoding="utf-8")
        run = read_run(identity)
        report["runs"].append(
            {
                "id": identity,
                "scenario": scenario.id,
                "method": method.model_dump(mode="json"),
                "command": command,
                "exit_code": child.returncode,
                "state": run.state,
                "frames": len(run.frames),
                "reference_recording_guard_active": run.reference_recording_guard_active,
            }
        )
        save()
        assert child.returncode == 0 and run.state == "completed", run.error
        for i in range(run.expected_frames):
            read_frame(identity, i)
        print(scenario.id, suffix, "completed", len(run.frames), flush=True)
        return run

    def compare(reference, method):
        rows = [
            compare_frames(read_frame(reference.id, i), read_frame(method.id, i), reference, method)
            for i in range(reference.expected_frames)
        ]
        filename = method.id + "-comparison.json"
        (out / filename).write_text(
            json.dumps([r.model_dump(mode="json") for r in rows], indent=2) + "\n", encoding="utf-8"
        )
        summary = summarize(reference, method, rows)
        summary["comparison_file"] = filename
        report["comparisons"] = [
            p for p in report["comparisons"] if p["method_run"] != method.id
        ] + [summary]
        save()
        return rows

    try:
        for scenario in presets():
            save_scenario(scenario, ROOT / "data/research-scenarios")
            reference = execute(scenario, MethodConfig(id="FULL", refresh_interval=None), "full")
            full_frames = [read_frame(reference.id, i) for i in range(17)]
            refit = execute(scenario, MethodConfig(id="REFIT", refresh_interval=4), "refit-k4")
            distance = execute(
                scenario, MethodConfig(id="DISTANCE", refresh_interval=4), "distance-k4"
            )
            refit_rows = compare(reference, refit)
            compare(reference, distance)
            # Explicitly controlled correctness gates; urban path counts are observations.
            if scenario.id in ["p3-stationary-free", "p3-moving-free"]:
                errors = []
                for i in range(17):
                    for p in read_frame(refit.id, i).frame.paths:
                        expected = path_coefficient(p.vertices_m, scenario.solver.frequency_hz)[0]
                        errors.append(
                            abs(complex(p.coefficient_real, p.coefficient_imag) - expected)
                            / abs(expected)
                        )
                assert max(errors) < 0.001
                report["checks"][scenario.id] = {
                    "maximum_analytic_coefficient_relative_error": max(errors),
                    "status": "passed",
                }
            if scenario.id == "p3-finite-exit":
                rejected = [
                    i
                    for i in range(17)
                    if any(
                        d.reason == "reflection_outside_finite_surface"
                        for d in read_frame(refit.id, i).diagnostics
                    )
                ]
                assert rejected
                report["checks"][scenario.id] = {
                    "finite_face_invalidations_at": rejected,
                    "status": "passed",
                }
            if scenario.id in ["p3-los-obstruction", "p3-los-birth", "p3-reflection-blocker"]:
                no_refresh = execute(
                    scenario, MethodConfig(id="REFIT", refresh_interval=None), "refit-no-refresh"
                )
                no_rows = compare(reference, no_refresh)
                ref_counts = [len(f.frame.paths) for f in full_frames]
                rejected = [
                    i
                    for i in range(17)
                    if any(
                        d.reason == "segment_obstructed_by_rf_geometry"
                        for d in read_frame(no_refresh.id, i).diagnostics
                    )
                ]
                if scenario.id != "p3-los-birth":
                    assert rejected
                if scenario.id in ["p3-los-birth", "p3-los-obstruction"]:
                    assert sum(len(r.missing_reference_path_ids) for r in no_rows) > 0
                    assert sum(len(r.missing_reference_path_ids) for r in refit_rows) < sum(
                        len(r.missing_reference_path_ids) for r in no_rows
                    )
                report["checks"][scenario.id] = {
                    "full_path_counts": ref_counts,
                    "visibility_invalidations_at": rejected,
                    "no_refresh_missing_paths": sum(
                        len(r.missing_reference_path_ids) for r in no_rows
                    ),
                    "periodic_missing_paths": sum(
                        len(r.missing_reference_path_ids) for r in refit_rows
                    ),
                    "status": "passed",
                }
            if scenario.id == "p3-urban-reflections":
                repeat = execute(
                    scenario, MethodConfig(id="FULL", refresh_interval=None), "full-repeat"
                )
                compare(reference, repeat)
                for seed in [37, 173]:
                    varied = scenario.model_copy(deep=True)
                    varied.id = f"p3-urban-seed-{seed}"
                    varied.solver.seed = seed
                    seeded = execute(varied, MethodConfig(id="FULL", refresh_interval=None), "full")
                    # Different seeds are intentionally NOT paired by the strict comparator.
                    report["checks"][varied.id] = {
                        "path_counts": [f.path_count for f in seeded.frames],
                        "seed": seed,
                        "interpretation": "sampling-sensitivity observation; incompatible with strict paired seed-91 comparison",
                    }
            save()
        # Physics-aware and distance-only results are measured, not forced to match.
        planar = [p for p in report["comparisons"] if "p3-planar-motion-" in p["method_run"]]
        report["checks"]["planar_coefficient_comparison"] = {
            p["method"]["id"]: p["matched_coefficient_nmse"] for p in planar
        }
        assert (
            next(p for p in planar if p["method"]["id"] == "REFIT")["matched_coefficient_nmse"]
            < 1e-4
        )
        report["status"] = "passed"
    except Exception as exc:
        report["status"] = "failed"
        report["error"] = repr(exc)
        raise
    finally:
        save()
        print(out, report["status"], flush=True)


if __name__ == "__main__":
    main()
