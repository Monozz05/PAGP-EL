"""Bind curated final Phase 9 figures/tables to the published complete analysis.

Reads existing generated evidence only; writes docs/phase9/publication/<plan>.json.
Usage: phase9_publish_final.py FIGURE_DIR [FIGURE_DIR ...] --tables TABLE_DIR
"""

import argparse
import json
import re
from datetime import UTC, datetime
from pathlib import Path

from wave_twin.evaluation import digest
from wave_twin.paths import PROJECT_ROOT
from wave_twin.storage import atomic_json

PLAN = PROJECT_ROOT / "data/experiments/p9-final-v2"
CATEGORIES = {
    "01": "Scenes", "02": "Workflow", "03": "EM accuracy", "04": "DISTANCE vs REFIT",
    "05": "Obstruction", "06": "Discovery", "07": "Path recall", "08": "Channel NMSE",
    "09": "Power error", "10": "Accuracy-cost", "11": "Budgets", "12": "Candidate search",
    "13": "Fairness", "14": "FULL fallback", "15": "Kernel", "16": "CPU/CUDA end-to-end",
    "17": "Receiver scaling", "18": "B1/B2 scaling", "19": "Crossover", "20": "Frame times",
    "21": "Initialization", "22": "Decomposition", "23": "GPU memory", "24": "Ablations",
    "25": "Held-out", "26": "Coverage resolution", "27": "Coverage sampling", "S1": "HOLD-4",
}


def title(stem):
    words = re.sub(r"^(\d\d|S\d)-", "", stem).replace("-", " ")
    return words[0].upper() + words[1:]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("figures", nargs="+", type=Path)
    parser.add_argument("--tables", type=Path, required=True)
    args = parser.parse_args()
    pointer = json.loads((PLAN / "analysis-pointer.json").read_text())
    analysis = json.loads((PROJECT_ROOT / pointer["path"]).read_text())
    if not analysis["complete"]:
        raise RuntimeError("Final publication requires a complete matrix analysis")
    figures = []
    seen = set()
    for directory in args.figures:
        directory = directory.resolve()
        for png in sorted(directory.glob("*.png")):
            prefix = png.stem.split("-")[0]
            if prefix not in CATEGORIES:
                continue
            if png.stem in seen:
                raise ValueError(f"Duplicate figure {png.stem}")
            seen.add(png.stem)
            data = png.with_name(png.stem + "-data.json")
            figures.append(dict(name=png.stem, title=title(png.stem), category=CATEGORIES[prefix],
                                path=png.relative_to(PROJECT_ROOT).as_posix(), sha256=digest(png),
                                data_sha256=digest(data) if data.exists() else None))
    index = json.loads((args.tables / "table-index.json").read_text())
    if index["matrix_results_sha256"] != pointer["sha256"]:
        raise ValueError("Tables were generated from another analysis snapshot")
    tables = [dict(name=t["name"], title=t["title"], note=t["note"],
                   path=(args.tables / f"{t['name']}.csv").resolve().relative_to(PROJECT_ROOT).as_posix(),
                   sha256=t["files"]["csv"]) for t in index["tables"]]
    for t in tables:
        if digest(PROJECT_ROOT / t["path"]) != t["sha256"]:
            raise ValueError(f"Table changed after generation: {t['name']}")
    manifest = dict(plan_id=analysis["plan_id"], plan_sha256=analysis["plan_sha256"],
                    analysis_sha256=pointer["sha256"], analysis_path=pointer["path"],
                    status="complete matrix with auxiliary HOLD-4, coverage and kernel studies",
                    created_at=datetime.now(UTC).isoformat(),
                    note=("Numerical comparisons against finite-budget FULL, not field validation. "
                          "Run-level statistics; frames are not independent samples. Timings are "
                          "workstation observations with disclosed concurrent activity."),
                    figures=sorted(figures, key=lambda f: f["name"]), tables=tables)
    out = PROJECT_ROOT / "docs/phase9/publication" / (analysis["plan_id"] + ".json")
    out.parent.mkdir(exist_ok=True)
    if out.exists():
        raise FileExistsError("Publication manifest exists; preserve it and choose a new procedure")
    atomic_json(out, manifest)
    print(json.dumps(dict(figures=len(figures), tables=len(tables), manifest=str(out))))


if __name__ == "__main__":
    main()
