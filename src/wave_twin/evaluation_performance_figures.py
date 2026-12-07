"""Recorded performance figures with explicit scopes and no invented crossover."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from wave_twin.evaluation import digest
from wave_twin.evaluation_exports import family as realization_family
from wave_twin.evaluation_statistics import paired_ratios
from wave_twin.storage import atomic_json


def figures(source: Path, output: Path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    report = json.loads(source.read_text())
    rows = report["trials"]
    output.mkdir(parents=True, exist_ok=False)
    provenance = dict(
        source=str(source.resolve()),
        source_sha256=digest(source),
        generator_sha256=digest(Path(__file__)),
        complete=report["complete"],
    )
    index = []
    plt.rcParams.update({"font.size": 9, "svg.fonttype": "none", "pdf.fonttype": 42})

    def save(name, fig, data, note):
        fig.text(
            0.015, 0.015, note + (" INTERIM matrix." if not report["complete"] else ""), fontsize=7
        )
        fig.tight_layout(rect=(0, 0.065, 1, 1))
        for ext in ["svg", "pdf", "png"]:
            fig.savefig(output / f"{name}.{ext}", dpi=300)
        plt.close(fig)
        atomic_json(output / f"{name}-data.json", {**provenance, "data": data, "note": note})
        index.append(
            dict(
                name=name,
                data_sha256=digest(output / f"{name}-data.json"),
                files={ext: digest(output / f"{name}.{ext}") for ext in ["svg", "pdf", "png"]},
            )
        )

    def curves(name, groups, xlabel, ylabel, title, note, *, baseline=None, categories=None):
        if not groups:
            return
        fig, ax = plt.subplots(figsize=(8, 4.5))
        # Identical series would hide each other; offset them horizontally for display only
        # (the data file keeps the true x values) and say so in the note.
        xs = [x for populations in groups.values() for x in populations]
        span = (max(categories) - min(categories) + 1) if categories else (max(xs) - min(xs) or 1)
        dodge = 0.012 * span if len(groups) > 1 else 0.0
        if dodge:
            note += " Series offset horizontally for visibility only."
        for k, (label, populations) in enumerate(sorted(groups.items())):
            points = sorted(populations)
            shift = (k - (len(groups) - 1) / 2) * dodge
            means, lower, upper = [], [], []
            for x in points:
                values = [p["value"] for p in populations[x]]
                mean = float(np.mean(values))
                means.append(mean)
                lower.append(mean - min(values))
                upper.append(max(values) - mean)
            counts = ",".join(str(len(populations[x])) for x in points)
            ax.errorbar(
                [x + shift for x in points],
                means,
                yerr=[lower, upper],
                marker="o",
                capsize=3,
                # Categorical axes (e.g. B1/B2) are not interpolated between categories.
                linestyle="none" if categories else ["-", "--", ":", "-."][k % 4],
                label=label + " [n=" + counts + "]",
            )
        if categories:
            ax.set_xticks(list(categories), list(categories.values()))
            ax.set_xlim(min(categories) - 0.5, max(categories) + 0.5)
        if baseline is not None:
            ax.axhline(baseline, color="black", linestyle="--", linewidth=0.8)
        ax.set(xlabel=xlabel, ylabel=ylabel, title=title)
        ax.set_ylim(bottom=0)
        ax.legend(fontsize=8)
        ax.grid(alpha=0.2)
        save(name, fig, {label: dict(values) for label, values in groups.items()}, note)

    def collected():
        return defaultdict(lambda: defaultdict(list))

    for family in ["p9-scheduling-0-", "p9-scheduling-1-"]:
        groups = collected()
        for r in rows:
            if not r["realization"].startswith(family) or r["backend"] != "CPU":
                continue
            if r["variant"] not in {
                f"{method}-b{b}" for method in ["ADAPT", "RR"] for b in [1, 6, 24]
            }:
                continue
            value = r.get("channel_nmse", {}).get("value")
            if value is None:
                continue
            method, budget = r["variant"].split("-b")
            groups[method][int(budget)].append(dict(trial=r["trial_id"], value=value))
        curves(
            "11-budget-" + family.rstrip("-"),
            groups,
            "Fixed total reflection-attempt budget",
            "Mean run all-path channel NMSE (linear)",
            family.rstrip("-"),
            "Observed run min-max, not confidence intervals. "
            "Legend n follows increasing tested budget.",
        )

    groups = collected()
    for r in rows:
        if "E07" in r["groups"]:
            groups[r["variant"] + "/" + r["backend"]][r["receiver_count"]].append(
                dict(trial=r["trial_id"], value=r["process_wall_s"])
            )
    curves(
        "17-receiver-population",
        groups,
        "Receiver count (8 vehicles; B2)",
        "Complete process wall time (s)",
        "Fixed total B6; all initialization and FULL fallback included",
        "Observed min-max; legend n follows increasing receiver count. "
        "No hardware-capacity maximum claim.",
    )

    groups = collected()
    for r in rows:
        if "E08" in r["groups"]:
            x = 1 if r["scene_id"].endswith("-300") else 2
            groups[r["variant"] + "/" + r["backend"]][x].append(
                dict(trial=r["trial_id"], value=r["process_wall_s"])
            )
    curves(
        "18-b1-b2-scene-cost",
        groups,
        "Scene (categorical)",
        "Complete process wall time (s)",
        "Matched central physical trajectories; different complete geometry",
        "Observed min-max; legend n follows scene order. "
        "Geometry, candidates and initialization all differ.",
        categories={1: "B1 (bengaluru-indiranagar-300)", 2: "B2 (bengaluru-indiranagar-1200)"},
    )

    pairs = defaultdict(list)
    crossover = collected()
    zero_work = []
    incompatible = []
    for r in rows:
        pair = r.get("backend_equivalence")
        if not pair:
            continue
        if pair["mismatches"]:
            incompatible.append(r["trial_id"])
            continue  # No valid speed comparison when scientific decisions differ.
        if not pair["custom_kernel_frames"]:
            zero_work.append(r["trial_id"])
            continue
        family = realization_family(r)
        label = family + " " + r["variant"]
        pairs[label].append(
            dict(trial=r["trial_id"], cpu=pair["cpu_process_wall_s"], cuda=r["process_wall_s"])
        )
        if "E07" in r["groups"]:
            crossover[r["variant"]][r["receiver_count"]].append(
                dict(trial=r["trial_id"], value=pair["cpu_process_wall_s"] / r["process_wall_s"])
            )
    if pairs:
        fig, ax = plt.subplots(figsize=(max(8, len(pairs) * 0.45), 5))
        data = []
        for i, (label, pairs_for_group) in enumerate(sorted(pairs.items())):
            stat = paired_ratios(
                [p["cpu"] for p in pairs_for_group], [p["cuda"] for p in pairs_for_group]
            )
            center = stat["geometric_mean"]
            ax.scatter(i, center, color="#166c83")
            if stat["ci95"] is not None:
                ax.vlines(i, *stat["ci95"], color="#166c83")
            data.append(dict(label=label, pairs=pairs_for_group, statistics=stat))
        ax.set_xticks(
            range(len(data)),
            [d["label"] + f"\nn={len(d['pairs'])}" for d in data],
            rotation=70,
            ha="right",
            fontsize=7,
        )
        ax.axhline(1, color="black", linestyle="--", linewidth=0.8)
        ax.set_ylabel("Paired complete-process CPU/CUDA ratio")
        ax.set_title("Equivalent same-method pairs with observed custom CUDA work")
        save(
            "16-backend-complete-process",
            fig,
            dict(groups=data, excluded_zero_custom_work=zero_work),
            "Geometric means; exploratory paired-bootstrap 95% intervals only for n>=5. "
            "Activity not isolated.",
        )
    curves(
        "19-observed-crossover-points",
        crossover,
        "B2 receiver count",
        "Complete-process CPU/CUDA ratio",
        "Observed ratios at tested workloads; no automatic threshold inferred",
        "Observed run min-max; zero-custom-work configurations excluded from acceleration ratios.",
        baseline=1,
    )

    selected = [r for r in rows if r["realization"] == "p9-scale-r16"]
    frame_groups = defaultdict(list)
    for r in selected:
        for f in r.get("frame_costs_s", []):
            frame_groups[r["variant"] + "/" + r["backend"]].append(
                dict(
                    trial=r["trial_id"], frame=f["index"], value=f["timings_s"]["frame_end_to_end"]
                )
            )
    if frame_groups:
        fig, ax = plt.subplots(figsize=(7, 4))
        for label, samples in frame_groups.items():
            values = np.sort([s["value"] for s in samples])
            ax.step(values, np.arange(1, len(values) + 1) / len(values), where="post", label=label)
        ax.set(
            xlabel="Complete frame time (s)",
            ylabel="Empirical cumulative fraction",
            title="B2 / 16 receivers: every recorded frame",
        )
        ax.legend()
        ax.grid(alpha=0.2)
        save(
            "20-frame-time-distribution",
            fig,
            dict(frame_groups),
            "Includes first and fallback frames. Correlated frame observations; "
            "no independent-sample confidence claim.",
        )

    groups = defaultdict(list)
    for r in rows:
        if r["realization"].startswith("p9-geometry-b2-"):
            groups[r["variant"] + "/" + r["backend"]].append(r)
    if groups:
        fig, ax = plt.subplots(figsize=(7, 4))
        data, bottoms = [], np.zeros(len(groups))
        for key, label in [
            ("process_outside_frame_s", "Outside frame scopes: setup/startup/shutdown"),
            ("first_frame_s", "First frame"),
            ("subsequent_frame_total_s", "All subsequent frames"),
        ]:
            values = [float(np.mean([r[key] for r in runs])) for runs in groups.values()]
            if min(values) < 0:
                raise ValueError("Disjoint process decomposition produced a negative duration")
            ax.bar(range(len(groups)), values, bottom=bottoms, label=label)
            bottoms += values
            data.append(
                dict(
                    scope=key,
                    means=values,
                    trials=[[r["trial_id"] for r in runs] for runs in groups.values()],
                )
            )
        ax.set_xticks(range(len(groups)), list(groups))
        ax.set(
            ylabel="Mean complete process time (s)",
            title="B2: disjoint complete-process decomposition",
        )
        ax.set_ylim(0, max(bottoms) * 1.35)  # Headroom so the legend never covers a bar.
        ax.legend(fontsize=7, loc="upper center", ncols=3)
        save(
            "21-initialization-and-frames",
            fig,
            data,
            "Outside-frame time includes imports, initialization and shutdown; "
            "not pure scene construction.",
        )

    memory = collected()
    for r in rows:
        if "E07" not in r["groups"]:
            continue
        samples = [
            s["memory_used_mb"]
            for s in r.get("device_samples", [])
            if s.get("memory_used_mb") is not None
        ]
        if samples:
            memory[r["variant"] + "/" + r["backend"]][r["receiver_count"]].append(
                dict(trial=r["trial_id"], value=max(samples))
            )
    curves(
        "23-sampled-gpu-memory",
        memory,
        "B2 receiver count",
        "Maximum sampled device memory used (MB)",
        "Device-wide NVIDIA GPU samples at the recorded cadence",
        "Device-wide samples, not process allocations or exact peaks; "
        "includes other GPU users. Legend n follows receiver count.",
    )
    atomic_json(
        output / "figure-index.json",
        {
            **provenance,
            "figures": index,
            "excluded_zero_custom_work": zero_work,
            "excluded_inequivalent_trials": incompatible,
            "limitations": (
                "No universal crossover, independent-frame inference "
                "or isolated-hardware causal timing claim"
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
