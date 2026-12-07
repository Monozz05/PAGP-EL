"""Traceable run-unit summaries and figures from sealed Phase 9 analysis only."""

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

from wave_twin.evaluation import digest
from wave_twin.evaluation_statistics import describe, paired_ratios, pareto
from wave_twin.storage import atomic_json


def family(row):
    # The last numeric component identifies a predeclared physical realization.
    # Population labels r1/r4/... and historical reproduction labels remain distinct.
    return re.sub(r"-\d+$", "", row["realization"])


def summarize(report):
    populations = defaultdict(list)
    for row in report["trials"]:
        populations[
            (
                family(row),
                row["scene_id"],
                row["split"],
                row["variant"],
                row["backend"],
                row["receiver_count"],
            )
        ].append(row)
    groups = []
    for key, rows in populations.items():
        keys = [(r["scenario_sha256"], r["repeat"]) for r in rows]
        if len(keys) != len(set(keys)):
            raise ValueError("Duplicate statistical units in a summary group")
        metrics = {
            name: describe([r.get(name) for r in rows])
            for name in [
                "process_wall_s",
                "frame_total_s",
                "missing_path_frames",
                "full_calls",
                "candidate_attempts",
                "candidate_search_s",
                "visibility_s",
                "risk_and_allocation_s",
                "maximum_service_gap",
                "maximum_absolute_delay_error_s",
                "maximum_absolute_phase_error_rad",
                "maximum_reflection_point_error_m",
                "maximum_sampled_worker_rss_bytes",
                "maximum_custom_buffer_bytes",
                "maximum_custom_pool_bytes",
                "maximum_absolute_incoherent_power_error_db",
            ]
        }
        metrics.update(
            {
                name: describe([r.get(name, {}).get("value") for r in rows])
                for name in [
                    "channel_nmse",
                    "matched_coefficient_nmse",
                    "matched_amplitude_nmse",
                    "unmatched_reference_energy_ratio",
                    "path_recall",
                    "path_precision",
                    "path_f1",
                ]
            }
        )
        groups.append(
            dict(
                family=key[0],
                scene=key[1],
                split=key[2],
                variant=key[3],
                backend=key[4],
                receivers=key[5],
                trials=[r["trial_id"] for r in rows],
                metrics=metrics,
                full_process_ratio=paired_ratios(
                    [r.get("reference_process_wall_s") for r in rows],
                    [r["process_wall_s"] for r in rows],
                ),
                sampling_caution=(
                    "Same physical scenario repeated; timing repeatability only"
                    if key[2] == "timing_repeat"
                    else "Small declared realization set; frames are not replicates"
                ),
            )
        )
    frontiers = []
    scenarios = defaultdict(list)
    for row in report["trials"]:
        scenarios[(row["scenario_sha256"], row["repeat"])].append(row)
    for (scenario, repeat), rows in scenarios.items():
        points = [(r["process_wall_s"], r.get("channel_nmse", {}).get("value")) for r in rows]
        frontiers.append(
            dict(
                scenario_sha256=scenario,
                repeat=repeat,
                trial_ids=[r["trial_id"] for r in rows],
                nondominated=[rows[i]["trial_id"] for i in pareto(points)],
                interpretation=(
                    "Observed single-realization frontier, no uncertainty dominance claim"
                ),
            )
        )
    return dict(groups=groups, pareto=frontiers, input_complete=report["complete"])


def export(source: Path, output: Path):
    report = json.loads(source.read_text())
    summary = summarize(report)
    output.mkdir(parents=True, exist_ok=False)
    provenance = dict(
        source_path=str(source.resolve()),
        source_sha256=digest(source),
        plan_sha256=report["plan_sha256"],
        exporter_sha256=digest(Path(__file__)),
    )
    atomic_json(output / "statistics.json", {**provenance, **summary})
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 9, "svg.fonttype": "none", "pdf.fonttype": 42})
    figures = []
    for index, ((fam, scene, split), rows) in enumerate_grouped(summary["groups"]):
        for metric, label in [
            ("channel_nmse", "All-path channel NMSE (linear)"),
            ("process_wall_s", "Complete process wall time (s)"),
            ("missing_path_frames", "Missing reference path-frames"),
            ("full_calls", "FULL calls per run"),
        ]:
            defined = [r for r in rows if r["metrics"][metric]["n"]]
            if not defined:
                continue
            name = f"{index:03d}-{fam}-{metric}"
            fig, ax = plt.subplots(figsize=(max(6, len(defined) * 0.65), 4.8))
            for i, row in enumerate(defined):
                stat = row["metrics"][metric]
                # Descriptive range, explicitly not confidence limits.
                ax.errorbar(
                    i,
                    stat["mean"],
                    yerr=[[stat["mean"] - stat["min"]], [stat["max"] - stat["mean"]]],
                    fmt="o",
                    capsize=3,
                    color="#166c83",
                )
                ax.annotate(
                    f"{stat['mean']:.3g}",
                    (i, stat["mean"]),
                    xytext=(5, 8),
                    textcoords="offset points",
                    fontsize=7,
                )
            ax.set_xticks(
                range(len(defined)),
                [
                    f"{r['variant']}\n{r['backend']} (n={r['metrics'][metric]['n']})"
                    for r in defined
                ],
                rotation=45,
                ha="right",
            )
            ax.set_ylabel(label)
            ax.set_title(f"{fam} · {split}\n{scene}")
            ax.set_ylim(bottom=0)
            ax.grid(axis="y", alpha=0.2)
            fig.text(
                0.01,
                0.01,
                "Mean and observed min–max across declared runs; not confidence intervals."
                + (" INTERIM — incomplete matrix." if not report["complete"] else ""),
                fontsize=7,
            )
            fig.tight_layout(rect=(0, 0.06, 1, 1))
            for extension in ["svg", "pdf", "png"]:
                fig.savefig(output / (name + "." + extension), dpi=300)
            plt.close(fig)
            atomic_json(
                output / (name + "-data.json"), {**provenance, "metric": metric, "groups": defined}
            )
            figures.append(
                dict(
                    name=name,
                    metric=metric,
                    files={
                        ext: digest(output / (name + "." + ext)) for ext in ["svg", "pdf", "png"]
                    },
                    data_sha256=digest(output / (name + "-data.json")),
                )
            )
    atomic_json(output / "figure-index.json", {**provenance, "figures": figures})
    table = [
        "| Family | Method | Backend | n | Mean process s | Mean channel NMSE |",
        "|---|---|---|---:|---:|---:|",
    ]
    for row in summary["groups"]:
        time = row["metrics"]["process_wall_s"]
        error = row["metrics"]["channel_nmse"]
        table.append(
            f"| {row['family']} | {row['variant']} | {row['backend']} | "
            f"{time['n']} | {time.get('mean')} | {error.get('mean', 'undefined')} |"
        )
    (output / "summary.md").write_text("\n".join(table) + "\n", encoding="utf-8")
    return len(figures)


def enumerate_grouped(groups):
    result = defaultdict(list)
    for row in groups:
        result[(row["family"], row["scene"], row["split"])].append(row)
    return enumerate(sorted(result.items()))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(dict(figures=export(args.source, args.output))))


if __name__ == "__main__":
    main()
