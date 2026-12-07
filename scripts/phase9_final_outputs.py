"""Final Phase 9 tables, group summaries and remaining figures from sealed evidence only.

Inputs (all must be complete; nothing is recomputed on the GPU):
- the published complete matrix analysis (docs/phase9/postprocess-status.json),
- the auxiliary HOLD-4/coverage analysis (docs/phase9/auxiliary-analysis-status.json),
- the unchanged kernel benchmark (docs/phase9/kernel-execution.json + kernels-*/results.json).
Outputs go to fresh directories; existing evidence is never rewritten.
"""

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from wave_twin.evaluation import digest
from wave_twin.evaluation_exports import family
from wave_twin.evaluation_statistics import describe, paired_ratios
from wave_twin.paths import PROJECT_ROOT
from wave_twin.storage import atomic_json, read_atomic_text

PHASE = PROJECT_ROOT / "docs/phase9"
EXPERIMENTS = PROJECT_ROOT / "data/experiments"
COLOR = "#166c83"
SECOND = "#c06a2b"
THIRD = "#5b5f97"

QUESTIONS = {
    "E01": "Static stability: does REFIT reproduce FULL on unchanged geometry?",
    "E02": "Moving-receiver EM accuracy: REFIT versus DISTANCE on identical supported paths",
    "E03": "Dynamic obstruction, invalidation and restoration",
    "E04": "Newly available reflected-path discovery (exhaustive versus bounded)",
    "E05": "Adaptive versus fixed-budget (round-robin) scheduling",
    "E06": "Custom CUDA visibility versus optimized CPU (identical methods)",
    "E07": "Receiver-population scalability (B2, 8 vehicles, fixed total B6)",
    "E08": "B1/B2 urban geometry scalability (matched central trajectories)",
    "E09": "Ablations (ADAPT features, discovery search modes, coefficient model)",
    "E10": "Held-out movement/configuration realizations on existing geography",
}


def value(row, key):
    x = row.get(key)
    return x.get("value") if isinstance(x, dict) else x


def fmt(x):
    if x is None:
        return "undefined"
    if isinstance(x, bool):
        return str(x)
    if isinstance(x, (int, np.integer)):
        return str(int(x))
    if isinstance(x, str):
        return x
    x = float(x)
    if not np.isfinite(x):
        return "undefined"
    if x == 0:
        return "0"
    if abs(x) < 1e-3 or abs(x) >= 1e5:
        return f"{x:.4e}"
    return f"{x:.4g}"


def latex_escape(text):
    return (str(text).replace("\\", "\\textbackslash{}").replace("_", "\\_").replace("%", "\\%")
            .replace("&", "\\&").replace("#", "\\#").replace("~", "\\~{}").replace("^", "\\^{}"))


class Tables:
    def __init__(self, output, provenance):
        self.output = output
        self.provenance = provenance
        self.index = []

    def write(self, name, title, header, rows, note):
        text_rows = [[fmt(c) for c in r] for r in rows]
        md = [f"# {title}", "", note, "", "| " + " | ".join(header) + " |",
              "|" + "---|" * len(header)]
        md += ["| " + " | ".join(c.replace("|", "/") for c in r) + " |" for r in text_rows]
        (self.output / f"{name}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
        with (self.output / f"{name}.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(header)
            writer.writerows(text_rows)
        tex = ["% " + note.replace("\n", " "), "\\begin{table}[t]", "\\centering\\scriptsize",
               f"\\caption{{{latex_escape(title)}}}", f"\\label{{tab:p9-{name}}}",
               "\\begin{tabular}{" + "l" * len(header) + "}", "\\hline",
               " & ".join(latex_escape(h) for h in header) + " \\\\", "\\hline"]
        tex += [" & ".join(latex_escape(c) for c in r) + " \\\\" for r in text_rows]
        tex += ["\\hline", "\\end{tabular}", "\\end{table}"]
        (self.output / f"{name}.tex").write_text("\n".join(tex) + "\n", encoding="utf-8")
        self.index.append(dict(name=name, title=title, rows=len(rows), note=note,
                               files={e: digest(self.output / f"{name}.{e}")
                                      for e in ["md", "csv", "tex"]}))


def locate_inputs():
    status = json.loads((PHASE / "postprocess-status.json").read_text())
    if status.get("state") != "matrix-analysis-completed":
        raise RuntimeError("Final matrix analysis is not complete")
    processed = Path(status["processed"])
    figures = Path(status["figures"])
    auxiliary = json.loads((PHASE / "auxiliary-analysis-status.json").read_text())
    if auxiliary.get("state") != "completed":
        raise RuntimeError("Auxiliary HOLD/coverage analysis incomplete")
    # a001 failed before measurement (mis-encoded BOM); use the latest successful attempt.
    attempts = [json.loads(p.read_text()) for p in sorted(PHASE.glob("kernel-execution*.json"))]
    if not any(a["exit_code"] == 0 for a in attempts):
        raise RuntimeError("No successful kernel benchmark attempt")
    kernel_dirs = sorted(PHASE.glob("kernels-*/results.json"))
    if not kernel_dirs:
        raise RuntimeError("Kernel benchmark results missing")
    kernel_results = kernel_dirs[-1]
    if json.loads(kernel_results.read_text())["status"] != "passed":
        raise RuntimeError("Kernel benchmark did not pass")
    return processed / "results.json", figures / "statistics.json", Path(auxiliary["output"]), kernel_results


def by_key(rows):
    return {(r["scenario_sha256"], r["repeat"]): r for r in rows}


def paired(rows, fam, a, b, metric, backend_a="CPU", backend_b="CPU"):
    """Paired run-level observations by exact scenario hash and repeat."""
    A = by_key([r for r in rows if family(r) == fam and r["variant"] == a and r["backend"] == backend_a])
    B = by_key([r for r in rows if family(r) == fam and r["variant"] == b and r["backend"] == backend_b])
    keys = sorted(set(A) & set(B))
    return keys, [value(A[k], metric) for k in keys], [value(B[k], metric) for k in keys]


def trial_accounting():
    result = {}
    for directory in sorted(EXPERIMENTS.glob("p9-*")):
        progress = directory / "progress.json"
        if not (directory / "plan.json").exists() or not progress.exists():
            continue
        data = json.loads(read_atomic_text(progress))
        states = Counter(t["state"] for t in data["trials"].values())
        attempts = [p.name for p in (directory / "runs").iterdir() if p.is_dir()] if (directory / "runs").exists() else []
        per_trial = Counter(re.sub(r"-a\d+$", "", a) for a in attempts)
        planned = len(json.loads((directory / "plan.json").read_text())["trials"])
        result[directory.name] = dict(
            planned=planned, state=data["state"], trial_states=dict(states),
            attempt_directories=len(attempts),
            retried_trials=sorted(t for t, n in per_trial.items() if n > 1),
            not_started=planned - len(data["trials"]))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stamp", default="final-" + datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ"))
    args = parser.parse_args()
    source, statistics_path, auxiliary, kernel_path = locate_inputs()
    report = json.loads(source.read_text())
    if not report["complete"] or report["completed_trials"] != report["planned_trials"]:
        raise RuntimeError("Matrix analysis is not complete")
    statistics = json.loads(statistics_path.read_text())
    if statistics["source_sha256"] != digest(source):
        raise RuntimeError("Statistics do not belong to the final analysis")
    hold = json.loads((auxiliary / "hold.json").read_text())
    coverage = json.loads((auxiliary / "coverage.json").read_text())
    kernels = json.loads(kernel_path.read_text())
    rows = report["trials"]
    tables_dir = PHASE / "tables" / args.stamp
    figures_dir = PHASE / "figures" / args.stamp
    summary_dir = PHASE / "processed" / args.stamp
    for d in (tables_dir, figures_dir, summary_dir):
        d.mkdir(parents=True, exist_ok=False)
    provenance = dict(
        matrix_results=str(source.relative_to(PROJECT_ROOT).as_posix()), matrix_results_sha256=digest(source),
        statistics=str(statistics_path.relative_to(PROJECT_ROOT).as_posix()), statistics_sha256=digest(statistics_path),
        hold=str((auxiliary / "hold.json").relative_to(PROJECT_ROOT).as_posix()), hold_sha256=digest(auxiliary / "hold.json"),
        coverage=str((auxiliary / "coverage.json").relative_to(PROJECT_ROOT).as_posix()), coverage_sha256=digest(auxiliary / "coverage.json"),
        kernels=str(kernel_path.relative_to(PROJECT_ROOT).as_posix()), kernels_sha256=digest(kernel_path),
        generator_sha256=digest(Path(__file__)), plan_sha256=report["plan_sha256"])
    T = Tables(tables_dir, provenance)
    summary = dict(provenance=provenance)

    # ---------------- Accounting and configuration ----------------
    accounting = trial_accounting()
    summary["accounting"] = accounting
    T.write("T00-trial-accounting", "Phase 9 trial accounting by experiment directory",
            ["Experiment", "Planned", "Runner state", "Trial states", "Attempt dirs", "Retried trials", "Not started", "Inference use"],
            [[k, v["planned"], v["state"], "; ".join(f"{s}={n}" for s, n in sorted(v["trial_states"].items())),
              v["attempt_directories"], ", ".join(v["retried_trials"]) or "none", v["not_started"],
              {"p9-final-v2": "final", "p9-final-v1": "excluded (timing instrumentation)",
               "p9-timing-pilot-v1": "planning only"}.get(k, "auxiliary")]
             for k, v in accounting.items()],
            "Counts come from progress.json and attempt directories; preserved attempts are never deleted.")

    groups = defaultdict(list)
    for r in rows:
        for g in r["groups"]:
            groups[g].append(r)
    group_rows = []
    for g in sorted(groups):
        rs = groups[g]
        group_rows.append([g, QUESTIONS[g], len(rs), sum(r["frames"] for r in rs),
                           ", ".join(sorted({family(r) for r in rs})),
                           ", ".join(sorted({r["variant"] + "/" + r["backend"] for r in rs}))])
    summary["groups"] = {g: dict(question=QUESTIONS[g], trials=len(rs), frames=sum(r["frames"] for r in rs))
                         for g, rs in groups.items()}
    T.write("T01-experiment-groups", "Frozen experiment groups (overlapping membership)",
            ["Group", "Research question", "Completed trials", "Frames", "Families", "Method/backend"],
            group_rows, "Groups overlap deliberately; do not sum trial counts across groups. All listed trials are sealed and verified.")

    environment = json.loads(sorted(PHASE.glob("verification-*/environment-final.json"))[-1].read_text())
    T.write("T02-environment", "Hardware and software environment",
            ["Item", "Value"],
            [["Platform", environment["platform"]], ["Python", environment["python"].split()[0]],
             ["GPU", kernels.get("device")], ["CUDA runtime", kernels.get("runtime")],
             ["CUDA driver API", kernels.get("driver")],
             *[[k, v] for k, v in environment["packages"].items()],
             ["Browser graphics", "AMD integrated (rendering only)"]],
            "Versions from the pinned project environment; GPU from the leased kernel benchmark.")

    context = PHASE / "figures/context-v1/01-b1-b2-geometry-data.json"
    scenes = json.loads(context.read_text())["data"]["scenes"]
    T.write("T03-scenes", "Scene characteristics (unchanged canonical scenes)",
            ["Scene", "Buildings", "Roads", "EM triangles", "Visual triangles", "Extent E x N x U (m)", "Height sources (tagged/levels/default)", "Scene SHA-256"],
            [[s["scene_id"], s["statistics"]["buildings"], s["statistics"]["roads"],
              s["statistics"]["electromagnetic_triangles"], s["statistics"]["visual_triangles"],
              " x ".join(f"{x:.1f}" for x in s["statistics"]["dimensions_m"]),
              f"{s['statistics']['tagged_heights']}/{s['statistics']['levels_heights']}/{s['statistics']['default_heights']}",
              s["scene_sha256"][:16]] for s in scenes],
            f"Source: {context.relative_to(PROJECT_ROOT).as_posix()}. Default heights are estimated, not measured.")

    T.write("T04-methods", "Frozen method definitions",
            ["Method", "Definition"],
            [["FULL", "Fresh finite-budget Sionna solve each frame (native CUDA); numerical reference, not field truth"],
             ["DISTANCE", "Distance-based coefficient approximation with existing validity/fallback rules"],
             ["REFIT", "Physics-aware supported LOS/single planar reflection reconstruction; no birth search"],
             ["DISCOVER-*", "REFIT plus exhaustive, filtered or bounded (b1/b6) supported candidate search"],
             ["RR-bB", "Round-robin allocation of fixed total reflection-attempt budget B"],
             ["ADAPT-bB", "Frozen Phase 5 observable-risk allocation of budget B (no retuning)"],
             ["ADAPT-no-age / no-quality", "Ablations: age weight zero / discretionary quality refresh disabled"],
             ["HOLD-4", "Auxiliary channel-only baseline: FULL every 4th frame, channel held; no active geometry"],
             ["CPU / CUDA", "Custom visibility backend only; FULL always Sionna CUDA; coefficients/scheduling on CPU"]],
            "Budgets count reflected reconstruction attempts, not time; LOS, validation and FULL are outside the budget.")

    # ---------------- Accuracy ----------------
    accuracy_rows = []
    accuracy_families = ["p9-static", "p9-physics-planar", "p9-physics-free", "p9-physics-urban",
                         "p9-heldout-0", "p9-heldout-1", "p9-heldout-2", "p9-heldout-3"]
    pop = defaultdict(list)
    for r in rows:
        if r["variant"] == "FULL" or r.get("channel_nmse") is None:
            continue
        pop[(family(r), r["scene_id"], r["variant"], r["backend"])].append(r)
    for (fam, scene, variant, backend), rs in sorted(pop.items()):
        if fam not in accuracy_families and not (fam.startswith("p9-scheduling") and variant.endswith("b6")):
            continue
        n = describe([value(r, "channel_nmse") for r in rs])
        accuracy_rows.append([fam, scene.replace("bengaluru-indiranagar-", "B-"), variant, backend, len(rs),
                              n.get("mean"), n.get("median"), n.get("max"),
                              describe([value(r, "matched_coefficient_nmse") for r in rs]).get("mean"),
                              describe([value(r, "path_recall") for r in rs]).get("mean"),
                              describe([value(r, "path_precision") for r in rs]).get("mean"),
                              sum(r.get("missing_path_frames") or 0 for r in rs),
                              sum(r.get("additional_path_frames") or 0 for r in rs),
                              sum(r.get("ambiguous_reference_path_frames") or 0 for r in rs),
                              max((r.get("maximum_reflection_point_error_m") for r in rs if r.get("maximum_reflection_point_error_m") is not None), default=None),
                              max((r.get("maximum_absolute_delay_error_s") for r in rs if r.get("maximum_absolute_delay_error_s") is not None), default=None),
                              max((r.get("maximum_absolute_incoherent_power_error_db") for r in rs if r.get("maximum_absolute_incoherent_power_error_db") is not None), default=None),
                              describe([value(r, "unmatched_reference_energy_ratio") for r in rs]).get("mean"),
                              sum(r.get("undefined_power_comparisons") or 0 for r in rs)])
    T.write("T05-accuracy", "Numerical agreement with paired FULL (run-level)",
            ["Family", "Scene", "Method", "Backend", "n runs", "Channel NMSE mean", "median", "max",
             "Matched coef. NMSE mean", "Recall mean", "Precision mean", "Missing path-frames", "Additional path-frames",
             "Ambiguous ref. path-frames", "Max refl.-point err (m)", "Max |delay err| (s)", "Max |power err| (dB)",
             "Unmatched ref. energy ratio mean", "Undefined power comparisons"],
            accuracy_rows,
            "Run NMSE pools channel energy over receivers, frames and 5 offsets; matched metrics use uniquely matched paths only. Precision/recall are relative to finite-budget FULL, not physical truth.")

    # Paired REFIT vs DISTANCE.
    paired_rows = []
    paired_summary = {}
    for fam in ["p9-physics-planar", "p9-physics-free", "p9-physics-urban", "p9-static"]:
        for metric in ["channel_nmse", "matched_coefficient_nmse"]:
            keys, a, b = paired(rows, fam, "DISTANCE", "REFIT", metric)
            if not keys:
                continue
            stat = paired_ratios(a, b)
            paired_summary[f"{fam}:{metric}:DISTANCE/REFIT"] = stat
            paired_rows.append([fam, metric, "DISTANCE / REFIT", len(keys), stat["n"], stat["excluded"],
                                stat.get("geometric_mean"), stat["ci95"][0] if stat["ci95"] else None,
                                stat["ci95"][1] if stat["ci95"] else None, stat["ci_reason"] or ""])
    # ADAPT vs RR at each budget.
    for fam in ["p9-scheduling-0", "p9-scheduling-1", "p9-heldout-0", "p9-heldout-1", "p9-heldout-2",
                "p5-urban-multi-historical-reproduction", "p5-heldout-urban-historical-reproduction"]:
        for b in [1, 6, 24]:
            for metric in ["channel_nmse", "process_wall_s"]:
                keys, a, c = paired(rows, fam, f"ADAPT-b{b}", f"RR-b{b}", metric)
                if not keys:
                    continue
                stat = paired_ratios(a, c)
                paired_summary[f"{fam}:{metric}:ADAPT-b{b}/RR-b{b}"] = stat
                paired_rows.append([fam, metric, f"ADAPT-b{b} / RR-b{b}", len(keys), stat["n"], stat["excluded"],
                                    stat.get("geometric_mean"), stat["ci95"][0] if stat["ci95"] else None,
                                    stat["ci95"][1] if stat["ci95"] else None, stat["ci_reason"] or ""])
    T.write("T06-paired-ratios", "Paired run-level ratios (exact scenario hash and repeat)",
            ["Family", "Metric", "Ratio", "Pairs", "Defined", "Excluded", "Geometric mean", "Boot. 2.5%", "Boot. 97.5%", "CI note"],
            paired_rows,
            "Ratio >1 means the first method has larger error/time. Exploratory paired percentile bootstrap (seed 901, 4,000 resamples) only for >=5 defined pairs; zero-valued errors make a ratio undefined and are excluded with count. Not significance tests.")
    summary["paired"] = paired_summary

    # Missing path-frame paired differences.
    diff_rows = []
    for fam in ["p9-scheduling-0", "p9-scheduling-1", "p9-heldout-0", "p9-heldout-1", "p9-heldout-2",
                "p5-urban-multi-historical-reproduction", "p5-heldout-urban-historical-reproduction"]:
        for b in [1, 6, 24]:
            keys, a, c = paired(rows, fam, f"ADAPT-b{b}", f"RR-b{b}", "missing_path_frames")
            if keys:
                d = describe([x - y for x, y in zip(a, c, strict=True)])
                diff_rows.append([fam, b, len(keys), sum(a), sum(c), d.get("mean"), d.get("min"), d.get("max"),
                                  sum(x > y for x, y in zip(a, c, strict=True)), sum(x < y for x, y in zip(a, c, strict=True)),
                                  sum(x == y for x, y in zip(a, c, strict=True))])
    T.write("T07-scheduling-missing-paths", "ADAPT versus round-robin: missing reference path-frames",
            ["Family", "Budget", "Pairs", "ADAPT total", "RR total", "Mean diff (A-RR)", "Min diff", "Max diff", "ADAPT worse", "ADAPT better", "Ties"],
            diff_rows, "Per exact realization; positive difference means ADAPT missed more reference path-frames. Historical reproduction families are development evidence.")
    summary["scheduling_missing"] = diff_rows

    sched_rows = []
    for fam in ["p9-scheduling-0", "p9-scheduling-1"]:
        for variant in ["RR-b1", "ADAPT-b1", "RR-b6", "ADAPT-b6", "ADAPT-no-age-b6", "ADAPT-no-quality-b6",
                        "RR-b24", "ADAPT-b24", "DISCOVER-b6", "REFIT"]:
            rs = [r for r in rows if family(r) == fam and r["variant"] == variant and r["backend"] == "CPU"]
            if not rs:
                continue
            reasons = Counter()
            for r in rs:
                reasons.update(r.get("refresh_reasons") or {})
            sched_rows.append([fam, variant, len(rs),
                               describe([value(r, "channel_nmse") for r in rs]).get("mean"),
                               sum(r["missing_path_frames"] for r in rs),
                               describe([r["candidate_attempts"] for r in rs]).get("mean"),
                               max((r["maximum_service_gap"] for r in rs if r["maximum_service_gap"] is not None), default=None),
                               describe([r["full_calls"] for r in rs]).get("mean"),
                               describe([r["process_wall_s"] for r in rs]).get("mean"),
                               describe([r["risk_and_allocation_s"] for r in rs]).get("mean"),
                               "; ".join(f"{k}={v}" for k, v in sorted(reasons.items())) or "none"])
    T.write("T08-scheduling", "Scheduling, budgets and ablations (CPU backend)",
            ["Family", "Method", "n", "Channel NMSE mean", "Missing path-frames total", "Attempts mean",
             "Max service gap (frames)", "FULL calls mean", "Process s mean", "Risk+allocation s mean", "FULL refresh reasons (all runs)"],
            sched_rows, "Fixed total budgets, not per-receiver budgets. Equal nominal budgets do not imply equal measured cost.")

    # ---------------- Discovery ----------------
    disc_rows = []
    disc_summary = {}
    for fam in ["p9-obstruction-0", "p9-obstruction-1", "p9-discovery-0", "p9-discovery-1", "p9-discovery-2",
                "p9-heldout-0", "p9-heldout-1", "p9-heldout-2"]:
        for variant in sorted({r["variant"] for r in rows if family(r) == fam and r["variant"] != "FULL"}):
            rs = [r for r in rows if family(r) == fam and r["variant"] == variant and r["backend"] == "CPU" and r.get("events")]
            if not rs:
                continue
            events = [e for r in rs for e in r["events"]["events"]]
            kinds = Counter(e["reference_event"] for e in events)
            delays = [e["delay_frames"] for e in events if e["delay_frames"] is not None]
            precision_num = sum((r["events"]["discovery_precision"]["numerator"] or 0) for r in rs) if "numerator" in rs[0]["events"]["discovery_precision"] else None
            disc_rows.append([fam, variant, len(rs), kinds.get("first_observed_birth", 0), kinds.get("restoration", 0),
                              sum(r["events"]["missed_at_birth"] for r in rs), sum(r["events"]["unrecovered_episodes"] for r in rs),
                              float(np.median(delays)) if delays else None, max(delays) if delays else None,
                              sum(r["discovered_paths"] for r in rs), sum(r["candidate_attempts"] for r in rs),
                              sum(r["missing_path_frames"] for r in rs), describe([value(r, "channel_nmse") for r in rs]).get("mean")])
            disc_summary[f"{fam}:{variant}"] = dict(events=len(events), kinds=dict(kinds), delays=delays,
                                                     precision_numerator=precision_num)
    T.write("T09-discovery", "Apparent path births/restorations relative to paired FULL",
            ["Family", "Method", "n runs", "First-observed births", "Restorations", "Missed at birth", "Unrecovered episodes",
             "Median recovery delay (frames)", "Max delay", "Committed discovered paths", "Reconstruction attempts", "Missing path-frames", "Channel NMSE mean"],
            disc_rows, "Events are relative to finite-budget FULL, not physical births. Unrecovered episodes have undefined delay (excluded from the median), never zero.")
    summary["discovery"] = disc_summary

    # ---------------- CPU/CUDA equivalence and end-to-end ----------------
    eq_rows, e2e = [], defaultdict(list)
    total_pairs = total_frames = mismatched = kernel_frames = zero_work = 0
    for r in rows:
        pair = r.get("backend_equivalence")
        if not pair:
            continue
        total_pairs += 1
        total_frames += pair["frames"]
        mismatched += bool(pair["mismatches"])
        kernel_frames += pair["custom_kernel_frames"]
        zero_work += pair["custom_kernel_frames"] == 0
        e2e[(family(r), r["variant"], r["receiver_count"])].append((pair["cpu_process_wall_s"], r["process_wall_s"], pair["custom_kernel_frames"], r["trial_id"]))
    unavailable_pairs = [r["trial_id"] for r in rows if r.get("backend_equivalence_unavailable_reason")]
    summary["equivalence"] = dict(pairs=total_pairs, frames=total_frames, pairs_with_mismatch=mismatched,
                                  custom_kernel_frames=kernel_frames, zero_custom_work_pairs=zero_work,
                                  unavailable=unavailable_pairs,
                                  scope="paths, path_details, links, audits, diagnostics, accounting, discovery, scheduler, scenario/method/state hashes")
    for (fam, variant, nrx), items in sorted(e2e.items()):
        with_work = [i for i in items if i[2] > 0]
        stat = paired_ratios([i[0] for i in with_work], [i[1] for i in with_work]) if with_work else None
        eq_rows.append([fam, variant, nrx, len(items), sum(i[2] for i in items), len(items) - len(with_work),
                        describe([i[0] for i in items]).get("mean"), describe([i[1] for i in items]).get("mean"),
                        stat.get("geometric_mean") if stat else None,
                        stat["ci95"][0] if stat and stat["ci95"] else None, stat["ci95"][1] if stat and stat["ci95"] else None])
    T.write("T10-cpu-cuda-end-to-end", "Same-method CPU/CUDA pairs: complete-process time",
            ["Family", "Method", "Receivers", "Pairs", "Custom-kernel frames", "Zero-work pairs", "CPU mean s", "CUDA mean s",
             "CPU/CUDA geo-mean (work pairs)", "Boot. 2.5%", "Boot. 97.5%"],
            eq_rows, f"All {total_pairs} pairs ({total_frames} frames) checked; pairs with any scientific-output mismatch: {mismatched}. Zero-custom-work pairs get no speedup ratio. Workstation not isolated.")

    # Speed relative to FULL.
    full_rows = []
    for g in statistics["groups"]:
        if g["variant"] == "FULL":
            continue
        s = g["full_process_ratio"]
        full_rows.append([g["family"], g["scene"].replace("bengaluru-indiranagar-", "B-"), g["split"], g["variant"], g["backend"], g["receivers"],
                          s["n"], s.get("geometric_mean"), s["ci95"][0] if s["ci95"] else None,
                          s["ci95"][1] if s["ci95"] else None, g["metrics"]["full_calls"].get("mean")])
    T.write("T11-speed-vs-full", "Complete-process FULL/method time ratio (paired with exact FULL)",
            ["Family", "Scene", "Split", "Method", "Backend", "Receivers", "n", "FULL/method geo-mean", "Boot. 2.5%", "Boot. 97.5%", "Method FULL calls mean"],
            full_rows, "Ratio >1 means the method's complete process was faster than its paired FULL process. Includes startup, initialization, fallback and shutdown.")

    # ---------------- Kernel benchmark ----------------
    kernel_rows = []
    for k in kernels["rows"]:
        samples = k["samples"]
        med = lambda key: float(np.median([s[key] for s in samples])) if all(key in s for s in samples) else None  # noqa: E731
        cuda, cpu = med("cuda_wall_s"), med("optimized_cpu_s")
        kernel_rows.append([k["scene"], k["triangles"], k["segments"], k["pairs"], len(samples), k["warmups"],
                            med("kernel"), med("h2d"), med("d2h"), cuda, cpu,
                            # Zero-work cells have no speedup ratio (AGENTS.md).
                            cpu / cuda if k["pairs"] and cuda and cpu else None,
                            k["categorical_mismatches"], k["geometry_bytes"], k["pool_bytes"]])
    T.write("T12-kernel-benchmark", "Unchanged custom CUDA visibility microbenchmark (median of repetitions)",
            ["Scene", "Triangles", "Segments", "Pairs", "Reps", "Warm-ups", "Kernel s", "H2D s", "D2H s", "CUDA call wall s", "Optimized CPU s",
             "CPU/CUDA", "Categorical mismatches", "Geometry bytes", "Pool bytes"],
            kernel_rows, "Device " + str(kernels.get('device')) + "; float64; block 128; one-time initialization excluded from rows (" + ", ".join(f"{k} {fmt(v)} s" for k, v in kernels.get('initialization_s', {}).items()) + "). Microbenchmark of attempt a002 (a001 failed before measurement); not complete-frame speedup.")
    summary["kernels"] = kernel_rows

    # ---------------- Scalability, memory, decomposition ----------------
    def max_device(r):
        values = [s["memory_used_mb"] for s in r.get("device_samples", []) if s.get("memory_used_mb") is not None]
        return max(values) if values else None

    scale_rows = []
    for r_fam in ["p9-scale-r1", "p9-scale-r4", "p9-scale-r8", "p9-scale-r16", "p9-scale-r32", "p9-scale-r64",
                  "p9-geometry-b1", "p9-geometry-b2", "p9-heldout-3"]:
        for variant, backend in [("FULL", "REFERENCE"), ("FULL", "CPU"), ("ADAPT-b6", "CPU"), ("ADAPT-b6", "CUDA")]:
            rs = [r for r in rows if (r["realization"] == r_fam or family(r) == r_fam) and r["variant"] == variant and r["backend"] == backend]
            if not rs:
                continue
            steady = [r["subsequent_frame_total_s"] / (r["frames"] - 1) for r in rs if r["frames"] > 1]
            scale_rows.append([r_fam, rs[0]["scene_id"].replace("bengaluru-indiranagar-", "B-"), rs[0]["receiver_count"], rs[0]["vehicle_count"],
                               variant, backend, len(rs), rs[0]["frames"],
                               describe([r["process_wall_s"] for r in rs]).get("mean"), describe([r["process_wall_s"] for r in rs]).get("sd"),
                               describe([r["first_frame_s"] for r in rs]).get("mean"), describe(steady).get("mean"),
                               describe([r["process_outside_frame_s"] for r in rs]).get("mean"),
                               describe([r["full_calls"] for r in rs]).get("mean"),
                               describe([value(r, "channel_nmse") for r in rs]).get("mean"),
                               describe([max_device(r) for r in rs]).get("max"),
                               describe([r["maximum_sampled_worker_rss_bytes"] for r in rs]).get("max"),
                               describe([r["maximum_custom_buffer_bytes"] for r in rs]).get("max")])
    T.write("T13-scalability", "Receiver-population and B1/B2 scalability (complete workers)",
            ["Realization", "Scene", "Receivers", "Vehicles", "Method", "Backend", "n", "Frames", "Process s mean", "Process s SD",
             "First frame s", "Steady frame s", "Outside-frame s", "FULL calls", "Channel NMSE mean", "Max sampled GPU MB (device-wide)",
             "Max sampled worker RSS B", "Max custom buffer B"],
            scale_rows, "Population cells are exact receiver subsets of one 64-receiver realization (timing repeats at r16/n=5). Device memory is sampled device-wide; RSS is launcher-sampled, not a peak.")

    stage_names = ["authoritative_state", "visibility_scene_update", "geometry_reconstruction", "visibility_validation",
                   "candidate_visibility", "coefficient_calculation", "cache_maintenance", "discovery_total_including_cache_insertion",
                   "risk_feature_extraction", "risk_score_computation", "receiver_prioritization_and_allocation",
                   "full_geometry_update", "full_trace_including_lazy_acceleration_update", "full_result_extraction",
                   "discarded_incremental_work_before_full"]
    decomposition = {}
    deco_rows = []
    for fam in ["p9-scale-r16", "p9-geometry-b1", "p9-geometry-b2", "p9-scheduling-1", "p9-heldout-3"]:
        for variant, backend in [("FULL", "CPU"), ("FULL", "REFERENCE"), ("ADAPT-b6", "CPU"), ("ADAPT-b6", "CUDA"), ("RR-b6", "CPU")]:
            rs = [r for r in rows if (r["realization"] == fam or family(r) == fam) and r["variant"] == variant and r["backend"] == backend]
            if not rs:
                continue
            totals = {s: float(np.mean([sum(f["timings_s"].get(s, 0) for f in r["frame_costs_s"]) for r in rs])) for s in stage_names}
            no_fallback = [f["timings_s"]["frame_end_to_end"] for r in rs for f in r["frame_costs_s"] if f["full_calls"] == 0]
            decomposition[f"{fam}:{variant}/{backend}"] = dict(n=len(rs), process_mean=float(np.mean([r["process_wall_s"] for r in rs])),
                                                               outside_frame_mean=float(np.mean([r["process_outside_frame_s"] for r in rs])),
                                                               stage_means=totals, trials=[r["trial_id"] for r in rs],
                                                               conditional_no_fallback_frame_median=float(np.median(no_fallback)) if no_fallback else None,
                                                               no_fallback_frames=len(no_fallback))
            deco_rows.append([fam, variant, backend, len(rs), float(np.mean([r["process_wall_s"] for r in rs])),
                              float(np.mean([r["process_outside_frame_s"] for r in rs])),
                              totals["full_trace_including_lazy_acceleration_update"] + totals["full_geometry_update"] + totals["full_result_extraction"],
                              totals["visibility_validation"] + totals["candidate_visibility"], totals["coefficient_calculation"],
                              totals["discovery_total_including_cache_insertion"],
                              totals["risk_feature_extraction"] + totals["risk_score_computation"] + totals["receiver_prioritization_and_allocation"],
                              totals["authoritative_state"], totals["discarded_incremental_work_before_full"],
                              decomposition[f"{fam}:{variant}/{backend}"]["conditional_no_fallback_frame_median"], len(no_fallback)])
    T.write("T14-runtime-decomposition", "Runtime decomposition: per-run mean of named stage totals (s)",
            ["Family", "Method", "Backend", "n", "Process", "Outside frames", "FULL (geom+trace+extract)", "Visibility", "Coefficients",
             "Discovery", "Risk+allocation", "Authoritative state", "Discarded before FULL", "Median no-fallback frame s", "No-fallback frames"],
            deco_rows, "Named stages may nest and are NOT additive; compare columns, do not sum them. Outside-frame time = process minus recorded frame totals (imports, initialization, shutdown). Conditional no-fallback frame time is secondary to complete-run time.")
    summary["decomposition"] = decomposition

    # ---------------- FULL fallback frequency and reasons ----------------
    fallback = defaultdict(lambda: dict(frames=0, full=0, reasons=Counter(), runs=0))
    for r in rows:
        if r["variant"] == "FULL":
            continue
        f = fallback[(family(r), r["variant"], r["backend"])]
        f["frames"] += r["frames"]
        f["full"] += r["full_calls"]
        f["runs"] += 1
        f["reasons"].update(r.get("refresh_reasons") or {})
    T.write("T18-full-fallback", "FULL calls and recorded refresh reasons per family and method",
            ["Family", "Method", "Backend", "Runs", "Frames", "FULL calls", "FULL fraction", "Reasons (counts over runs)"],
            [[k[0], k[1], k[2], v["runs"], v["frames"], v["full"], v["full"] / v["frames"],
              "; ".join(f"{a}={b}" for a, b in sorted(v["reasons"].items())) or "none"]
             for k, v in sorted(fallback.items())],
            "Every FULL call is counted, including the initial solve. near_grazing_outside_verified_reuse_domain is the preserved cos(incidence)>=0.2 guard; it was not relaxed.")
    summary["fallback"] = {":".join(k): dict(v, reasons=dict(v["reasons"])) for k, v in fallback.items()}

    # ---------------- Held-out ----------------
    held_rows = []
    for fam in ["p9-heldout-0", "p9-heldout-1", "p9-heldout-2", "p9-heldout-3"]:
        for variant in ["REFIT", "DISCOVER-b6", "RR-b6", "ADAPT-b6"]:
            for backend in ["CPU", "CUDA"]:
                rs = [r for r in rows if family(r) == fam and r["variant"] == variant and r["backend"] == backend]
                if not rs:
                    continue
                held_rows.append([fam, rs[0]["scene_id"].replace("bengaluru-indiranagar-", "B-"), rs[0]["receiver_count"], variant, backend, len(rs),
                                  describe([value(r, "channel_nmse") for r in rs]).get("mean"),
                                  describe([value(r, "channel_nmse") for r in rs]).get("max"),
                                  sum(r["missing_path_frames"] for r in rs), describe([value(r, "path_recall") for r in rs]).get("mean"),
                                  describe([r["full_calls"] for r in rs]).get("mean"), describe([r["process_wall_s"] for r in rs]).get("mean")])
    T.write("T15-held-out", "Held-out movement realizations (41 frames each, existing geography)",
            ["Family", "Scene", "Receivers", "Method", "Backend", "n", "Channel NMSE mean", "Channel NMSE max", "Missing path-frames total",
             "Recall mean", "FULL calls mean", "Process s mean"],
            held_rows, "Frozen before inspection; no retuning. Not held-out-city generalization. 41 correlated frames per run are not 41 samples.")

    # ---------------- HOLD-4 ----------------
    hold_rows = []
    by_trial = {r["trial_id"]: r for r in rows}
    for h in hold["rows"]:
        ref = by_trial[h["reference_trial_id"]]
        comparators = {v: [r for r in rows if r["scenario_sha256"] == ref["scenario_sha256"] and r["repeat"] == ref["repeat"]
                           and r["variant"] == v and r["backend"] == "CPU"] for v in ["REFIT", "RR-b6", "ADAPT-b6"]}
        hold_rows.append([h["id"], h["frames"], value(h, "channel_nmse"), h["full_calls"], h["process_wall_s"], h["initialization_s"],
                          ref["process_wall_s"], ref["full_calls"],
                          *[value(comparators[v][0], "channel_nmse") if comparators[v] else None for v in ["REFIT", "RR-b6", "ADAPT-b6"]]])
    T.write("T16-hold4", "Auxiliary HOLD-4 (channel-only) versus paired FULL",
            ["Realization", "Frames", "HOLD-4 channel NMSE", "FULL calls", "Process s", "Initialization s", "Paired FULL process s", "FULL calls (FULL run)",
             "REFIT NMSE (same realization)", "RR-b6 NMSE", "ADAPT-b6 NMSE"],
            hold_rows, "HOLD-4 holds the previous FULL channel for 3 of every 4 frames. No path geometry, recall or reflection metrics exist for it. Process time comes from an independent Sionna session.")
    summary["hold"] = hold_rows

    # ---------------- Coverage ----------------
    cov_rows = []
    conv = {c["id"]: c for c in coverage["convergence"]}
    for c in coverage["rows"]:
        cfg = c["config"]
        t = c["timings_s"]
        cov_rows.append([c["id"], cfg["scene_id"].replace("bengaluru-indiranagar-", "B-"), cfg["cell_size_m"], cfg["height_m"],
                         cfg["samples_per_tx"], cfg["seed"], max(1, len(cfg.get("transmitters") or [])),
                         "x".join(str(x) for x in c["shape"]), c["eligible_outdoor_cells"], c["positive_estimates"], c["zero_estimates"],
                         c["process_wall_s"], t.get("scene_setup_and_initialization"), t.get("solver"), t.get("extraction"),
                         t.get("serialization_storage"), t.get("total"),
                         value(conv[c["id"]], "relative_squared_gain_difference") if c["id"] in conv else None])
    from wave_twin import coverage_storage
    seed_rows = []
    coverage_root = PROJECT_ROOT / "data/experiments/p9-coverage-v1/runs"
    for scene in ["b1", "b2"]:
        for samples in [100000, 500000, 1000000]:
            ids = [f"{scene}-samples-{samples}-seed-{seed}" for seed in (12001, 12002, 12003)]
            arrays = [coverage_storage.arrays(i, coverage_root) for i in ids]
            mask = arrays[0]["inside"] & arrays[0]["outdoor"]
            gains = [a["gain"][:, mask].astype(np.float64) for a in arrays]
            mean = np.mean(gains, axis=0)
            spread = float(np.sum([(g - mean) ** 2 for g in gains])) / max(float(np.sum(mean ** 2)) * len(gains), 1e-300)
            seed_rows.append([scene.upper(), samples, len(ids), int(mask.sum()),
                              all(np.array_equal(arrays[0]["gain"], a["gain"]) for a in arrays[1:]), spread])
    T.write("T19-coverage-seed-spread", "Coverage seed-to-seed spread of native estimates",
            ["Scene", "Samples/tx", "Seeds", "Outdoor cells", "Arrays identical", "Mean seed variance / mean energy"],
            seed_rows, "Numerical sampling variability across solver seeds on identical geometry; not physical uncertainty.")
    summary["coverage_seed_spread"] = seed_rows
    T.write("T17-coverage", "Separate native Sionna coverage capability study",
            ["Case", "Scene", "Cell m", "Height m", "Samples/tx", "Seed", "Tx", "Shape", "Outdoor cells", "Positive", "Zero",
             "Process s", "Setup+init s", "Solver s", "Extraction s", "Storage s", "Worker total s", "Rel. sq. diff vs 1M samples"],
            cov_rows, "Native noncoherent matched-receiver cell averages; not incremental point links and not accelerated by custom CUDA. Zero estimates do not prove absence; convergence is numerical, not physical error.")
    summary["coverage"] = cov_rows

    # ---------------- Figures ----------------
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 9, "svg.fonttype": "none", "pdf.fonttype": 42})
    figure_index = []

    def save(name, fig, data, note):
        fig.text(0.01, 0.01, note, fontsize=7, wrap=True)
        fig.tight_layout(rect=(0, 0.08, 1, 1))
        for extension in ["svg", "pdf", "png"]:
            fig.savefig(figures_dir / f"{name}.{extension}", dpi=300)
        plt.close(fig)
        atomic_json(figures_dir / f"{name}-data.json", {**provenance, "data": data, "note": note})
        figure_index.append(dict(name=name, data_sha256=digest(figures_dir / f"{name}-data.json"),
                                 files={e: digest(figures_dir / f"{name}.{e}") for e in ["svg", "pdf", "png"]}))

    # 15: kernel performance versus pairs.
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(10, 4.2))
    data = []
    for scene, marker in [("Indiranagar", "o"), ("B2", "s")]:
        ks = [k for k in kernel_rows if k[0] == scene and k[3] > 0]
        if not ks:
            continue
        x = [k[3] for k in ks]
        label = "B1" if scene == "Indiranagar" else "B2"
        ax.plot(x, [k[9] for k in ks], marker=marker, color=COLOR, label=f"{label} CUDA call wall")
        ax.plot(x, [k[6] for k in ks], marker=marker, color=THIRD, linestyle=":", label=f"{label} kernel only")
        ax.plot(x, [k[10] for k in ks], marker=marker, color=SECOND, linestyle="--", label=f"{label} optimized CPU")
        bx.plot(x, [k[11] for k in ks], marker=marker, color=COLOR if label == "B1" else SECOND, label=label)
        data.append(dict(scene=label, rows=ks))
    ax.set(xscale="log", yscale="log", xlabel="Segment-triangle pairs", ylabel="Median time (s)",
           title="Visibility predicate microbenchmark")
    ax.legend(fontsize=7)
    ax.grid(alpha=0.2, which="both")
    bx.axhline(1, color="black", linestyle="--", linewidth=0.8)
    bx.set(xscale="log", xlabel="Segment-triangle pairs", ylabel="Optimized CPU / CUDA call wall",
           title="Observed ratio (>1: CUDA faster)")
    bx.legend(fontsize=7)
    bx.grid(alpha=0.2, which="both")
    save("15-kernel-microbenchmark", fig, data,
         "Medians of 7 repetitions after 2 warm-ups; zero-segment rows omitted from log axes (see T12). "
         "Synthetic segments on canonical geometry; not complete-frame or propagation speedup.")

    # 22: runtime decomposition (side-by-side, not stacked).
    keys = [k for k in decomposition if k.startswith(("p9-scale-r16", "p9-geometry-b2"))]
    if keys:
        categories = [("process_mean", "Complete process"), ("outside_frame_mean", "Outside frames")]
        stage_groups = [("FULL", ["full_geometry_update", "full_trace_including_lazy_acceleration_update", "full_result_extraction"]),
                        ("Visibility", ["visibility_validation", "candidate_visibility"]),
                        ("Coefficients", ["coefficient_calculation"]),
                        ("Discovery", ["discovery_total_including_cache_insertion"]),
                        ("Risk+allocation", ["risk_feature_extraction", "risk_score_computation", "receiver_prioritization_and_allocation"]),
                        ("Authoritative state", ["authoritative_state"])]
        fig, ax = plt.subplots(figsize=(10, 5.2))
        labels = [c[1] for c in categories] + [g[0] for g in stage_groups]
        offset = 0.7 / len(keys)
        plotted = {}
        markers = ["o", "s", "D", "^", "v", "P"]
        positive = [v for key in keys for v in ([decomposition[key][c[0]] for c in categories] + [sum(decomposition[key]["stage_means"][s] for s in g[1]) for g in stage_groups]) if v > 0]
        floor = min(positive) / 3
        zeros = {}
        for i, key in enumerate(keys):
            d = decomposition[key]
            values = [d[c[0]] for c in categories] + [sum(d["stage_means"][s] for s in g[1]) for g in stage_groups]
            plotted[key] = dict(zip(labels, values, strict=True))
            ys = np.arange(len(labels)) + (i - (len(keys) - 1) / 2) * offset
            ax.scatter([v for v in values if v > 0], [y for y, v in zip(ys, values, strict=True) if v > 0],
                       marker=markers[i % len(markers)], s=22, label=f"{key} (n={d['n']})")
            for row, v in enumerate(values):
                if v == 0:
                    zeros.setdefault(row, []).append(key)
        for row, series in zeros.items():
            ax.annotate(f"exactly 0 in {len(series)} of {len(keys)} series (stage not executed)", (floor * 1.3, row),
                        fontsize=7, va="center", color="#555555")
        ax.set_yticks(np.arange(len(labels)), labels)
        ax.invert_yaxis()
        ax.set(xscale="log", xlim=(floor, None), xlabel="Mean per-run time (s, log)",
               title="B2 runtime decomposition: named stages are NOT additive")
        ax.legend(fontsize=6, loc="lower right")
        ax.grid(alpha=0.2, which="both")
        save("22-runtime-decomposition", fig, plotted,
             "Point estimates per scope (means over n runs), not a stack: stage timers may nest. FULL includes every fallback; in these B2 runs every frame used FULL, so risk allocation did not run.")

    # 26/27: coverage runtime vs resolution and sampling.
    def cov_select(predicate):
        return [c for c in coverage["rows"] if predicate(c)]

    fig, ax = plt.subplots(figsize=(7, 4.2))
    res_data = []
    for cell, cases in [(2, cov_select(lambda c: c["id"] == "b2-cell-2")),
                        (5, cov_select(lambda c: c["id"].startswith("b2-samples-100000-"))),
                        (10, cov_select(lambda c: c["id"] == "b2-cell-10"))]:
        if not cases:
            continue
        cells = cases[0]["shape"][-1] * cases[0]["shape"][-2]
        for key, color, label in [("process_wall_s", COLOR, "Complete worker process"), ("solver", SECOND, "Native solver call")]:
            values = [c[key] if key == "process_wall_s" else c["timings_s"]["solver"] for c in cases]
            mean = float(np.mean(values))
            ax.errorbar(cells, mean, yerr=[[mean - min(values)], [max(values) - mean]], fmt="o", color=color, capsize=3,
                        label=label if cell == 2 else None)
            ax.annotate(f"{cell} m, n={len(values)}: {mean:.3g} s", (cells, mean), xytext=(-5 if cell == 2 else 5, 6),
                        textcoords="offset points", fontsize=7, ha="right" if cell == 2 else "left")
            res_data.append(dict(cell_m=cell, cells=cells, scope=key, values=values, cases=[c["id"] for c in cases]))
    ax.set(xscale="log", xlabel="Grid cells (B2, 1000 x 1000 m, 100k samples/tx)", ylabel="Time (s)",
           title="Native coverage runtime versus resolution", ylim=(0, None))
    ax.legend(fontsize=7)
    ax.grid(alpha=0.2, which="both")
    save("26-coverage-runtime-resolution", fig, res_data,
         "5 m uses seeds 12001-12003 (mean, min-max); 2 m and 10 m are single runs with seed 42. Not incremental acceleration.")

    fig, (ax, bx) = plt.subplots(1, 2, figsize=(10, 4.2))
    samp_data = []
    for scene, color in [("b1", COLOR), ("b2", SECOND)]:
        xs, means = [], []
        for samples in [100000, 500000, 1000000]:
            cases = cov_select(lambda c, s=samples, p=scene: c["id"].startswith(f"{p}-samples-{s}-"))
            if not cases:
                continue
            values = [c["timings_s"]["solver"] for c in cases]
            mean = float(np.mean(values))
            ax.errorbar(samples, mean, yerr=[[mean - min(values)], [max(values) - mean]], fmt="o", color=color, capsize=3)
            xs.append(samples)
            means.append(mean)
            conv_values = [value(conv[c["id"]], "relative_squared_gain_difference") for c in cases if c["id"] in conv]
            if conv_values:
                cm = float(np.mean(conv_values))
                bx.errorbar(samples, cm, yerr=[[cm - min(conv_values)], [max(conv_values) - cm]], fmt="o", color=color, capsize=3)
                bx.annotate(f"{cm:.3g}", (samples, cm), xytext=(5, 6), textcoords="offset points", fontsize=7)
            samp_data.append(dict(scene=scene, samples=samples, solver_s=values, convergence=conv_values,
                                  cases=[c["id"] for c in cases]))
        ax.plot(xs, means, color=color, label=scene.upper())
    ticks = ([100000, 500000, 1000000], ["100k", "500k", "1M"])
    ax.set_xticks(*ticks)
    bx.set_xticks(*ticks)
    bx.set_xlim(50000, 1050000)
    ax.set(xlabel="Samples per transmitter", ylabel="Native solver time (s)", title="Coverage runtime versus sampling", ylim=(0, None))
    ax.legend(fontsize=7)
    ax.grid(alpha=0.2)
    bx.set(xlabel="Samples per transmitter", ylabel="Relative squared gain difference vs 1M samples",
           title="Numerical convergence (same seed)")
    bx.set_ylim(0, bx.get_ylim()[1] * 1.15)
    bx.grid(alpha=0.2)
    save("27-coverage-runtime-sampling", fig, samp_data,
         "Three runs per point (seeds 12001-12003; estimates differ only at ~1e-14 relative level, T19, so they are timing repeats, not sampling replicates). "
         "Mean and observed min-max. Convergence is relative to the same-seed 1M estimate, not physical error.")

    # S1: HOLD-4 channel NMSE.
    fig, ax = plt.subplots(figsize=(8, 4.2))
    labels = [h[0] for h in hold_rows]
    for i, (col, label, color) in enumerate([(2, "HOLD-4", COLOR), (8, "REFIT", THIRD), (9, "RR-b6", SECOND), (10, "ADAPT-b6", "#777777")]):
        xs = [j + (i - 1.5) * 0.18 for j in range(len(hold_rows)) if hold_rows[j][col] is not None]
        ys = [h[col] for h in hold_rows if h[col] is not None]
        ax.scatter(xs, ys, color=color, label=label, s=18)
    ax.set_xticks(range(len(labels)), labels, rotation=45, ha="right")
    ax.set(yscale="log", ylabel="Run all-path channel NMSE (log)", title="HOLD-4 channel-only baseline versus path-producing methods")
    ax.legend(fontsize=7)
    ax.grid(alpha=0.2, which="both")
    save("S1-hold4-channel-nmse", fig, hold_rows,
         "Exact paired FULL references. Zero-valued NMSE cannot appear on a log axis (see T16 for exact values). HOLD-4 has no geometry metrics.")

    atomic_json(figures_dir / "figure-index.json", {**provenance, "figures": figure_index})
    atomic_json(tables_dir / "table-index.json", {**provenance, "tables": T.index})
    atomic_json(summary_dir / "summary.json", summary)
    print(json.dumps(dict(tables=len(T.index), figures=len(figure_index), output=args.stamp,
                          equivalence=summary["equivalence"])))


if __name__ == "__main__":
    main()
