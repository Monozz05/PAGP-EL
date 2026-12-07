"""Offline sealed-run evaluation. Never imported by scientific workers."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from wave_twin.comparison import compare_frames, ratio
from wave_twin.discovery_metrics import recording_events
from wave_twin.evaluation import digest, load_plan, verify_seal
from wave_twin.evaluation_statistics import energy_ratio
from wave_twin.paths import PROJECT_ROOT
from wave_twin.research_storage import read_frame, read_run
from wave_twin.storage import atomic_json, content_hash, read_atomic_text


def paired_reference(trial, trials):
    """Match the exact physical realization and repeat; never borrow another seed."""
    key = content_hash(trial.request.scenario)
    candidates = [
        t
        for t in trials
        if t.request.method.id == "FULL"
        and content_hash(t.request.scenario) == key
        and t.repeat == trial.repeat
    ]
    if len(candidates) != 1:
        raise ValueError(f"Expected one exact FULL reference for {trial.id}; got {len(candidates)}")
    return candidates[0]


def canonical(value):
    """Ignore only execution timestamps and owned-run provenance in backend equality."""
    if isinstance(value, dict):
        return {
            k: canonical(v)
            for k, v in value.items()
            if k not in {"source_run_id", "recorded_at", "timings_s"}
        }
    if isinstance(value, list):
        return [canonical(v) for v in value]
    return value


def backend_differences(cpu, cuda):
    differences = []
    for field in [
        "path_details",
        "links",
        "path_audits",
        "diagnostics",
        "accounting",
        "discovery",
        "scheduler",
    ]:
        if canonical(cpu.model_dump(mode="json")[field]) != canonical(
            cuda.model_dump(mode="json")[field]
        ):
            differences.append(field)
    if cpu.frame.paths != cuda.frame.paths:
        differences.append("paths")
    for field in ["scenario_sha256", "method_sha256", "state_sha256"]:
        if getattr(cpu, field) != getattr(cuda, field):
            differences.append(field)
    return differences


def summarize_comparisons(comparisons):
    """Pool physical energies within a run; do not average per-frame NMSE ratios."""
    links = [link for c in comparisons for link in c.links]
    matched = [path for c in comparisons for path in c.matched_paths]
    nref = sum(c.reference_paths for c in comparisons)
    nmethod = sum(c.method_paths for c in comparisons)
    return dict(
        channel_nmse=energy_ratio(
            sum(x.channel_error_energy for x in links),
            sum(x.reference_channel_energy for x in links),
        ),
        matched_coefficient_nmse=energy_ratio(
            sum(c.matched_complex_error_energy for c in comparisons),
            sum(c.matched_reference_energy for c in comparisons),
        ),
        matched_amplitude_nmse=energy_ratio(
            sum(p.amplitude_absolute_error**2 for p in matched),
            sum(c.matched_reference_energy for c in comparisons),
        ),
        unmatched_reference_energy_ratio=energy_ratio(
            sum(
                (c.unmatched_reference_energy_ratio.value or 0)
                * sum(x.reference_incoherent_power_w for x in c.links)
                for c in comparisons
            ),
            sum(x.reference_incoherent_power_w for x in links),
        ),
        path_recall=ratio(len(matched), nref, "No reference paths").model_dump(),
        path_precision=ratio(len(matched), nmethod, "No method paths").model_dump(),
        path_f1=ratio(
            2 * len(matched), nref + nmethod, "No reference or method paths"
        ).model_dump(),
        reference_path_frames=nref,
        method_path_frames=nmethod,
        matched_path_frames=len(matched),
        missing_path_frames=sum(len(c.missing_reference_path_ids) for c in comparisons),
        additional_path_frames=sum(len(c.additional_method_path_ids) for c in comparisons),
        ambiguous_reference_path_frames=sum(
            len(c.ambiguous_reference_path_ids) for c in comparisons
        ),
        ambiguous_method_path_frames=sum(len(c.ambiguous_method_path_ids) for c in comparisons),
        geometric_mismatch_frames=sum(bool(c.geometric_mismatch_topologies) for c in comparisons),
        maximum_length_error_m=max((p.length_error_m for p in matched), default=None),
        maximum_reflection_point_error_m=max(
            (p.reflection_point_error_m for p in matched), default=None
        ),
        maximum_absolute_delay_error_s=max((abs(p.delay_error_s) for p in matched), default=None),
        maximum_absolute_phase_error_rad=max(
            (abs(p.phase_error_rad.value) for p in matched if p.phase_error_rad.value is not None),
            default=None,
        ),
        maximum_absolute_incoherent_power_error_db=max(
            (
                abs(x.incoherent_power_error_db.value)
                for x in links
                if x.incoherent_power_error_db.value is not None
            ),
            default=None,
        ),
        undefined_power_comparisons=sum(x.incoherent_power_error_db.value is None for x in links),
    )


def analyze(directory: Path, output: Path):
    plan = load_plan(directory)
    progress = json.loads(read_atomic_text(directory / "progress.json"))
    plan_hash = digest(directory / "plan.json")
    if progress["plan_sha256"] != plan_hash:
        raise ValueError("Progress belongs to another plan")
    output.mkdir(parents=True, exist_ok=False)
    root = directory / "runs"
    rows, unavailable = [], []
    for trial in plan.trials:
        state = progress["trials"].get(trial.id, {})
        if state.get("state") != "completed":
            unavailable.append(dict(trial_id=trial.id, reason=state.get("state", "not_started")))
            continue
        seal = verify_seal(trial, root / state["run_id"], root, plan_hash)
        run = read_run(state["run_id"], root)
        frames = [read_frame(run.id, i, root) for i in range(run.expected_frames)]
        times = [f.timings_s.get("frame_end_to_end") for f in run.frames]
        if any(x is None for x in times):
            raise ValueError("Completed recording lacks complete-frame timings")
        row = dict(
            trial_id=trial.id,
            run_id=run.id,
            groups=trial.groups,
            split=trial.split,
            realization=trial.realization,
            repeat=trial.repeat,
            variant=trial.variant,
            backend=trial.request.execution.backend if trial.request.execution else "REFERENCE",
            scene_id=run.scenario.scene_id,
            scenario_sha256=run.scenario_sha256,
            receiver_count=len(run.scenario.receivers),
            vehicle_count=len(run.scenario.vehicles),
            frames=len(frames),
            process_wall_s=state["process_wall_s"],
            frame_total_s=sum(times),
            first_frame_s=times[0],
            subsequent_frame_total_s=sum(times[1:]),
            process_outside_frame_s=state["process_wall_s"] - sum(times),
            stage_times_s=run.timings_s,
            frame_costs_s=[
                dict(index=f.index, full_calls=f.full_solver_calls, timings_s=f.timings_s)
                for f in run.frames
            ],
            custom_backend_costs_s=[f.execution.timings_s if f.execution else None for f in frames],
            maximum_custom_buffer_bytes=max(
                (f.execution.device_buffer_bytes for f in frames if f.execution), default=None
            ),
            maximum_custom_pool_bytes=max(
                (f.execution.pool_reserved_bytes for f in frames if f.execution), default=None
            ),
            maximum_sampled_worker_rss_bytes=max(
                (s["rss_bytes"] for s in state["samples"]), default=None
            ),
            device_samples=state["device_samples"],
            device_sampling_scope="Sampled device-wide telemetry, not worker-isolated peaks",
            stage_scope="Stages may nest; do not add them to complete-frame or process totals",
            full_calls=sum(f.accounting.full_solver_calls for f in frames),
            reused_paths=sum(f.accounting.validated_reused_paths for f in frames),
            discovered_paths=sum(f.accounting.independently_discovered_paths for f in frames),
            refresh_reasons=dict(Counter(r for f in frames for r in f.accounting.refresh_reasons)),
            maximum_service_gap=max(
                (f.scheduler.maximum_observed_service_gap for f in frames if f.scheduler),
                default=None,
            ),
            scheduler_frames=[
                f.scheduler.model_dump(mode="json") if f.scheduler else None for f in frames
            ],
            candidate_attempts=sum(
                f.discovery.reconstruction_attempts for f in frames if f.discovery
            ),
            candidate_search_s=sum(
                f.timings_s.get("discovery_total_including_cache_insertion", 0) for f in frames
            ),
            visibility_s=sum(
                f.timings_s.get("visibility_validation", 0)
                + f.timings_s.get("candidate_visibility", 0)
                for f in frames
            ),
            risk_and_allocation_s=sum(
                sum(
                    f.timings_s.get(name, 0)
                    for name in [
                        "risk_feature_extraction",
                        "risk_score_computation",
                        "receiver_prioritization_and_allocation",
                    ]
                )
                for f in frames
            ),
            source_seal_sha256=digest(root / run.id / "seal.json"),
            source_file_count=len(seal["files"]),
        )
        fraction = row["visibility_s"] / row["process_wall_s"]
        row["visibility_elimination_bound"] = dict(
            measured_fraction=fraction,
            idealized_speedup=1 / (1 - fraction) if 0 <= fraction < 1 else None,
            interpretation=(
                "Amdahl upper bound if all recorded visibility work vanished; "
                "not a measured CUDA speedup and excludes initialization savings"
            ),
        )
        reference = paired_reference(trial, plan.trials)
        ref_state = progress["trials"].get(reference.id, {})
        if ref_state.get("state") == "completed":
            verify_seal(reference, root / ref_state["run_id"], root, plan_hash)
            ref_run = read_run(ref_state["run_id"], root)
            ref_frames = [read_frame(ref_run.id, i, root) for i in range(ref_run.expected_frames)]
            comparisons = [
                compare_frames(r, m, ref_run, run, plan.frequency_offsets_hz)
                for r, m in zip(ref_frames, frames, strict=True)
            ]
            events = recording_events(ref_frames, frames, ref_run, run)
            events.pop("frames")  # Event matching uses the same topology/geometry gate.
            row.update(summarize_comparisons(comparisons))
            row.update(
                reference_trial_id=reference.id,
                reference_run_id=ref_run.id,
                reference_process_wall_s=ref_state["process_wall_s"],
                reference_seal_sha256=digest(root / ref_run.id / "seal.json"),
                events=events,
            )
            atomic_json(
                output / "comparisons" / (trial.id + ".json"),
                dict(
                    plan_sha256=plan_hash,
                    frequency_offsets_hz=plan.frequency_offsets_hz,
                    frames=[c.model_dump(mode="json") for c in comparisons],
                    events=events,
                ),
            )
        else:
            row["comparison_unavailable_reason"] = "Exact paired FULL trial not yet completed"
        rows.append(row)
        if trial.request.execution and trial.request.execution.backend == "CUDA":
            cpu_trials = [
                t
                for t in plan.trials
                if t.request.execution
                and t.request.execution.backend == "CPU"
                and t.repeat == trial.repeat
                and t.request.scenario == trial.request.scenario
                and t.request.method == trial.request.method
            ]
            if len(cpu_trials) != 1:
                raise ValueError("CUDA trial requires one exact CPU comparison")
            cpu_state = progress["trials"].get(cpu_trials[0].id, {})
            if cpu_state.get("state") == "completed":
                verify_seal(cpu_trials[0], root / cpu_state["run_id"], root, plan_hash)
                differences = [
                    dict(
                        frame=i,
                        fields=backend_differences(read_frame(cpu_state["run_id"], i, root), f),
                    )
                    for i, f in enumerate(frames)
                ]
                row["backend_equivalence"] = dict(
                    cpu_trial_id=cpu_trials[0].id,
                    frames=len(frames),
                    mismatches=[d for d in differences if d["fields"]],
                    custom_kernel_frames=sum(
                        bool(f.execution.kernels) for f in frames if f.execution
                    ),
                    cpu_process_wall_s=cpu_state["process_wall_s"],
                    scope=(
                        "Paths, coefficients, links, audits, accounting, discovery, "
                        "scheduler and state hashes"
                    ),
                )
            else:
                row["backend_equivalence_unavailable_reason"] = "Exact CPU pair not yet completed"
    report = dict(
        plan_id=plan.id,
        plan_sha256=plan_hash,
        progress_snapshot=progress["updated_at"],
        complete=len(rows) == len(plan.trials),
        completed_trials=len(rows),
        planned_trials=len(plan.trials),
        frames=sum(r["frames"] for r in rows),
        statistical_unit="One declared realization or timing repetition; frames are correlated",
        interpretation="Finite-budget numerical reference, not field validation",
        analysis_source_sha256=digest(Path(__file__)),
        analysis_sources={
            name: digest(Path(__file__).with_name(name + ".py"))
            for name in [
                "evaluation_analysis",
                "comparison",
                "discovery_metrics",
                "evaluation_statistics",
            ]
        },
        trials=rows,
        unavailable=unavailable,
    )
    atomic_json(output / "results.json", report)
    columns = [
        "trial_id",
        "variant",
        "backend",
        "scene_id",
        "split",
        "realization",
        "repeat",
        "receiver_count",
        "frames",
        "process_wall_s",
        "frame_total_s",
        "full_calls",
        "missing_path_frames",
        "channel_nmse",
        "matched_coefficient_nmse",
        "path_recall",
        "path_precision",
    ]
    with (output / "trials.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    k: row[k]["value"] if isinstance(row.get(k), dict) else row.get(k)
                    for k in columns
                }
            )
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    result = analyze(args.directory, args.output)
    if args.publish:
        publish(args.directory, args.output / "results.json")
    print(json.dumps({k: result[k] for k in ["complete", "completed_trials", "frames"]}))


def publish(directory, source):
    source = source.resolve()
    if not source.is_relative_to((PROJECT_ROOT / "docs/phase9/processed").resolve()):
        raise ValueError("Published analysis must be inside Phase 9 processed evidence")
    report = json.loads(source.read_text())
    plan = load_plan(directory)
    if report["plan_id"] != plan.id or report["plan_sha256"] != digest(directory / "plan.json"):
        raise ValueError("Published analysis belongs to another plan")
    atomic_json(
        directory / "analysis-pointer.json",
        dict(path=source.relative_to(PROJECT_ROOT).as_posix(), sha256=digest(source)),
    )


if __name__ == "__main__":
    main()
