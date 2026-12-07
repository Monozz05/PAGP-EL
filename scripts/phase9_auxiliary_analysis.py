"""Offline HOLD-4 channel and native-coverage comparisons; no new GPU work."""

import argparse
import json
import time
from datetime import UTC, datetime
from types import SimpleNamespace

import numpy as np

from wave_twin import coverage_storage
from wave_twin.comparison import channel
from wave_twin.evaluation import digest, load_plan, verify_seal
from wave_twin.evaluation_statistics import energy_ratio
from wave_twin.paths import PROJECT_ROOT
from wave_twin.research_storage import read_frame, read_run
from wave_twin.storage import atomic_json, read_atomic_text


def hold_analysis():
    from phase9_hold import ROOT, checked_plan
    plan = checked_plan()
    progress = json.loads(read_atomic_text(ROOT / "progress.json"))
    if progress["state"] != "completed":
        raise ValueError("HOLD study is incomplete")
    main = PROJECT_ROOT / "data/experiments/p9-final-v2"
    reference_plan = load_plan(main)
    main_progress = json.loads(read_atomic_text(main / "progress.json"))
    trials = {t.id: t for t in reference_plan.trials}
    rows = []
    for entry in plan["entries"]:
        directory = ROOT / entry["id"]
        seal = json.loads((directory / "seal.json").read_text())
        assert seal["plan_sha256"] == digest(ROOT / "hold-plan.json")
        assert all(digest(directory / name) == checksum for name, checksum in seal["files"].items())
        artifact = json.loads((directory / "results.json").read_text())
        state = main_progress["trials"][entry["reference_trial_id"]]
        trial = trials[entry["reference_trial_id"]]
        root = main / "runs"
        verify_seal(trial, root / state["run_id"], root, digest(main / "plan.json"))
        reference = read_run(state["run_id"], root)
        assert reference.scenario_sha256 == entry["scenario_sha256"]
        error = energy = 0.0
        frame_metrics = []
        for i, held in enumerate(artifact["rows"]):
            current = read_frame(reference.id, i, root)
            assert held["active_geometry"] is None
            assert held["simulation_time_s"] == current.frame.simulation_time_s
            numerator = denominator = 0.0
            for receiver in reference.scenario.receivers:
                full_paths = [p for p in current.frame.paths if p.receiver_id == receiver.id]
                held_paths = [SimpleNamespace(**p) for p in held["held_channel_components"]
                              if p["receiver_id"] == receiver.id]
                hf = channel(full_paths, reference_plan.frequency_offsets_hz)
                hm = channel(held_paths, reference_plan.frequency_offsets_hz)
                numerator += float(np.sum(np.abs(hm - hf)**2))
                denominator += float(np.sum(np.abs(hf)**2))
            error += numerator
            energy += denominator
            frame_metrics.append(dict(index=i, source_frame=held["source_frame"],
                                       channel_nmse=energy_ratio(numerator, denominator),
                                       full_calls=held["full_calls"]))
        execution = next(r for r in progress["runs"] if r["id"] == entry["id"])
        rows.append(dict(id=entry["id"], reference_trial_id=trial.id, frames=len(frame_metrics),
                         K=4, channel_nmse=energy_ratio(error, energy),
                         full_calls=artifact["full_calls"], process_wall_s=execution["process_wall_s"],
                         initialization_s=artifact["initialization_s"],
                         active_geometry=None, frame_metrics=frame_metrics,
                         source_seal_sha256=digest(directory / "seal.json")))
    return dict(rows=rows, frequency_offsets_hz=reference_plan.frequency_offsets_hz,
                interpretation="Independent HOLD-4 channel-only runs; no path matching or geometry accuracy claim")


def coverage_analysis():
    from phase9_coverage import ROOT, checked_plan
    plan = checked_plan()
    progress = json.loads(read_atomic_text(ROOT / "progress.json"))
    if progress["state"] != "completed":
        raise ValueError("Coverage study incomplete")
    rows, convergence = [], []
    root = ROOT / "runs"
    for entry in plan["entries"]:
        identity = entry["id"]
        result = coverage_storage.result(identity, root)
        arrays = coverage_storage.arrays(identity, root)
        mask = arrays["inside"] & arrays["outdoor"]
        gains = arrays["gain"][:, mask].astype(np.float64)
        execution = next(r for r in progress["runs"] if r["id"] == identity)
        rows.append(dict(id=identity, config=result["config"], shape=result["shape"],
                         process_wall_s=execution["process_wall_s"],
                         preparation_time_s=execution["preparation_time_s"],
                         timings_s=result["timings_s"], gpu_before=result["gpu_before"],
                         gpu_after=result["gpu_after"], eligible_outdoor_cells=int(mask.sum()),
                         positive_estimates=int((gains > 0).sum()),
                         zero_estimates=int((gains == 0).sum()),
                         mean_linear_gain=float(gains.mean()) if gains.size else None,
                         result_sha256=digest(root / identity / "result.json")))
        if "-samples-" not in identity or "-samples-1000000-" in identity:
            continue
        scene = identity.split("-")[0]
        seed = entry["config"]["seed"]
        reference_id = f"{scene}-samples-1000000-seed-{seed}"
        reference = coverage_storage.arrays(reference_id, root)
        if not np.array_equal(reference["centers"], arrays["centers"]):
            raise ValueError("Coverage comparison grids differ")
        common = mask & reference["inside"] & reference["outdoor"]
        a = arrays["gain"][:, common].astype(np.float64)
        b = reference["gain"][:, common].astype(np.float64)
        convergence.append(dict(id=identity, reference_id=reference_id,
                                cells=int(common.sum()),
                                relative_squared_gain_difference=energy_ratio(
                                    float(np.sum((a-b)**2)), float(np.sum(b**2))),
                                interpretation="Difference from higher-sample numerical estimate, not physical error"))
    return dict(rows=rows, convergence=convergence,
                interpretation="Native noncoherent matched-receiver cell averages, not incremental point channels; zero estimates do not prove absence")


def main(wait):
    if wait:
        progress = PROJECT_ROOT / "data/experiments/p9-coverage-v1/progress.json"
        while True:
            if progress.exists():
                state = json.loads(read_atomic_text(progress))["state"]
                if state == "completed":
                    break
                if state != "running":
                    raise RuntimeError("Coverage failed; no complete auxiliary analysis")
            main_state = json.loads(read_atomic_text(PROJECT_ROOT / "data/experiments/p9-final-v2/progress.json"))["state"]
            if main_state not in {"running", "completed"}:
                raise RuntimeError("Main matrix stopped")
            time.sleep(5)
    out = PROJECT_ROOT / "docs/phase9/processed" / ("auxiliary-" + datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ"))
    out.mkdir(exist_ok=False)
    atomic_json(out / "hold.json", hold_analysis())
    atomic_json(out / "coverage.json", coverage_analysis())
    atomic_json(PROJECT_ROOT / "docs/phase9/auxiliary-analysis-status.json", dict(state="completed", output=str(out)))
    print(out, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--wait", action="store_true")
    main(parser.parse_args().wait)
