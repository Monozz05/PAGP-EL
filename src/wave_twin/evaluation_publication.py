"""Focused figures from recorded run-level metrics; no invented samples or timing."""

import argparse
import json
import textwrap
from collections import defaultdict
from pathlib import Path

import numpy as np

from wave_twin.evaluation import digest
from wave_twin.evaluation_statistics import pareto
from wave_twin.storage import atomic_json


def figures(source: Path, output: Path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    report = json.loads(source.read_text())
    output.mkdir(parents=True, exist_ok=False)
    provenance = dict(
        source_sha256=digest(source),
        source=str(source.resolve()),
        generator_sha256=digest(Path(__file__)),
        complete=report["complete"],
    )
    rows = report["trials"]
    index = []
    plt.rcParams.update({"font.size": 9, "svg.fonttype": "none", "pdf.fonttype": 42})

    def save(name, fig, data, note):
        fig.text(
            0.01,
            0.01,
            note + (" INTERIM: incomplete matrix." if not report["complete"] else ""),
            fontsize=7,
            wrap=True,
        )
        fig.tight_layout(rect=(0, 0.07, 1, 1))
        for extension in ["svg", "pdf", "png"]:
            fig.savefig(output / f"{name}.{extension}", dpi=300)
        plt.close(fig)
        atomic_json(output / f"{name}-data.json", {**provenance, "data": data, "note": note})
        index.append(
            dict(
                name=name,
                data_sha256=digest(output / f"{name}-data.json"),
                files={ext: digest(output / f"{name}.{ext}") for ext in ["svg", "pdf", "png"]},
            )
        )

    def grouped(name, selected, metric, ylabel, title):
        groups = defaultdict(list)
        excluded = []
        for row in selected:
            raw = row.get(metric)
            value = raw.get("value") if isinstance(raw, dict) else raw
            if value is None:
                excluded.append(row["trial_id"])
            else:
                groups[f"{row['variant']} / {row['backend']}"].append(
                    dict(trial=row["trial_id"], value=value)
                )
        if not groups:
            return
        fig, ax = plt.subplots(figsize=(max(7, len(groups) * 0.9), 4.8))
        for i, samples in enumerate(groups.values()):
            values = [s["value"] for s in samples]
            mean = float(np.mean(values))
            ax.errorbar(
                i,
                mean,
                yerr=[[mean - min(values)], [max(values) - mean]],
                fmt="o",
                capsize=3,
                color="#166c83",
            )
            ax.annotate(
                f"{mean:.3g}", (i, mean), xytext=(4, 7), textcoords="offset points", fontsize=7
            )
        ax.set_xticks(
            range(len(groups)),
            [f"{k}\nn={len(v)}" for k, v in groups.items()],
            rotation=45,
            ha="right",
        )
        # Long axis labels wrap instead of being clipped by the figure edge.
        ax.set_ylabel(textwrap.fill(ylabel, 34))
        ax.set_title(title, pad=10)
        # Headroom keeps value annotations below the title and inside the frame.
        top = max(max(s["value"] for s in v) for v in groups.values())
        ax.set_ylim(0, top * 1.15 if top > 0 else 1)
        # Margins keep numeric annotations of the last group inside the frame.
        ax.set_xlim(-0.6, len(groups) - 0.2)
        ax.grid(axis="y", alpha=0.2)
        save(
            name,
            fig,
            dict(groups=dict(groups), excluded_trials=excluded),
            "Run means and observed min-max; not confidence intervals. "
            "Undefined observations excluded explicitly.",
        )

    physics = [r for r in rows if r["realization"].startswith("p9-physics-planar-")]
    urban = [r for r in rows if r["realization"].startswith("p9-scheduling-1-")]
    for name, metric, label in [
        (
            "03-reflection-geometry",
            "maximum_reflection_point_error_m",
            "Run maximum reflection-point error (m)",
        ),
        (
            "04-distance-refit-coefficients",
            "matched_coefficient_nmse",
            "Matched-coefficient NMSE (linear)",
        ),
    ]:
        grouped(
            name, physics, metric, label, "Controlled planar motion: frozen physical realizations"
        )
    for name, metric, label in [
        ("07-path-recall", "path_recall", "Reference path recall"),
        ("08-all-path-channel", "channel_nmse", "All-path channel NMSE (linear)"),
        (
            "09-power-error",
            "maximum_absolute_incoherent_power_error_db",
            "Run maximum absolute incoherent-power error (dB)",
        ),
        ("12-candidate-search", "candidate_search_s", "Total candidate-search time per run (s)"),
        (
            "13-service-fairness",
            "maximum_service_gap",
            "Maximum observed receiver service gap (frames)",
        ),
        ("14-full-calls", "full_calls", "FULL calls per run, including initial solve"),
        ("24-ablations", "channel_nmse", "All-path channel NMSE (linear)"),
    ]:
        selected = urban
        if name.startswith("24"):
            selected = [
                r
                for r in urban
                if r["variant"] in {"ADAPT-b6", "ADAPT-no-age-b6", "ADAPT-no-quality-b6", "RR-b6"}
                and r["backend"] == "CPU"
            ]
        grouped(
            name,
            selected,
            metric,
            label,
            "Urban multi-receiver motion: same geography and paired realizations",
        )

    for name, realization in [
        ("05-los-obstruction-timeline", "p9-obstruction-0-0"),
        ("06-reflection-birth-timeline", "p9-discovery-0-0"),
    ]:
        selected = [r for r in rows if r["realization"] == realization]
        if not selected:
            continue
        fig, ax = plt.subplots(figsize=(7, 4))
        data = []
        for row in selected:
            path = source.parent / "comparisons" / (row["trial_id"] + ".json")
            if not path.exists():
                continue
            comparisons = json.loads(path.read_text())["frames"]
            points = dict(
                trial=row["trial_id"],
                source_sha256=digest(path),
                time_s=[f["simulation_time_s"] for f in comparisons],
                matched_paths=[len(f["matched_paths"]) for f in comparisons],
            )
            data.append(points)
            # Distinct styles keep coincident series (e.g. FULL and DISCOVER) visible.
            # Earlier series are drawn wider underneath later, thinner ones.
            order = len(data) - 1
            ax.step(points["time_s"], points["matched_paths"], where="post", label=row["variant"],
                    linestyle=["-", "--", ":", "-."][order % 4],
                    linewidth=max(0.8, 3.2 - 0.7 * order))
        ax.set(
            xlabel="Recorded simulation time (s)", ylabel="Paths matched to FULL", title=realization
        )
        ax.legend()
        ax.grid(alpha=0.2)
        save(
            name,
            fig,
            data,
            "One declared realization; apparent events relative to finite-budget FULL, "
            "not field truth.",
        )

    selected = [
        r
        for r in rows
        if r["realization"] == "p9-scheduling-1-0"
        and r.get("channel_nmse", {}).get("value") is not None
    ]
    if selected:
        points = [(r["process_wall_s"], r["channel_nmse"]["value"]) for r in selected]
        frontier = pareto(points)
        fig, ax = plt.subplots(figsize=(10, 5.5))
        for i, (x, y) in enumerate(points):
            ax.scatter(
                x,
                y,
                marker="D" if i in frontier else "o",
                color=plt.get_cmap("tab20")(i % 20),
                clip_on=False,
                label=selected[i]["variant"] + "/" + selected[i]["backend"],
            )
        ax.legend(
            loc="upper left",
            bbox_to_anchor=(1.02, 1),
            fontsize=7,
            frameon=False,
            title="Custom backend labels\nFULL uses native CUDA",
            title_fontsize=7,
        )
        ax.set(
            xlabel="Complete process wall time (s)",
            ylabel="All-path channel NMSE (linear)",
            title="Observed accuracy-cost trade-off: one exact physical realization",
            ylim=(0, None),
        )
        ax.grid(alpha=0.2)
        save(
            "10-observed-pareto",
            fig,
            dict(
                points=[
                    dict(trial=r["trial_id"], cost=x, error=y)
                    for r, (x, y) in zip(selected, points, strict=True)
                ],
                nondominated=[selected[i]["trial_id"] for i in frontier],
            ),
            "Diamonds: observed nondominated points. "
            "No uncertainty dominance or universal optimality claim.",
        )

    for k in range(4):
        selected = [r for r in rows if r["realization"].startswith(f"p9-heldout-{k}-")]
        grouped(
            f"25-heldout-family-{k}",
            selected,
            "channel_nmse",
            "All-path channel NMSE (linear)",
            "Held-out movement on existing geography; not held-out-city evaluation",
        )
    atomic_json(
        output / "figure-index.json",
        {
            **provenance,
            "figures": index,
            "pending_categories": (
                "Geometry/workflow, budget curves, backend/scalability, frame distributions, "
                "decomposition, memory, native coverage and kernel figures require "
                "separate exports/review"
            ),
        },
    )
    return len(index)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(figures(args.source, args.output))
