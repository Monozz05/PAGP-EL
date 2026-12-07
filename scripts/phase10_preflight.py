"""Read-only preflight for starting the normal (simulation) API.

The normal API's startup recovery rewrites nonterminal runs. This check reads top-level run
manifests and experiment progress files only (no CUDA, no writes) and reports anything that is
not in a known terminal state. Unknown states are treated as unsafe.

Exit code 0: safe to start. 2: nonterminal or unreadable evidence found. Prints JSON.
"""

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
TERMINAL = {"completed", "failed", "cancelled", "invalid-artifact", "stopped-on-failure"}
KINDS = {
    "dynamic": ("dynamic-runs", "run.json"),
    "research": ("research-runs", "run.json"),
    "coverage": ("coverage-runs", "run.json"),
    "static": ("runs", "job.json"),
}


def check(data: Path = DATA) -> dict:
    blocking, counts = [], {}
    for kind, (folder, name) in KINDS.items():
        root = data / folder
        counts[kind] = 0
        if not root.is_dir():
            continue
        for entry in os.scandir(root):
            path = Path(entry.path) / name
            if not (entry.is_dir() and path.is_file()):
                continue
            counts[kind] += 1
            try:
                state = json.loads(path.read_text(encoding="utf-8")).get("state")
            except (OSError, ValueError) as exc:
                blocking.append(
                    dict(kind=kind, id=entry.name, state="unreadable", detail=str(exc)[:120])
                )
                continue
            if state not in TERMINAL:
                blocking.append(dict(kind=kind, id=entry.name, state=state))
    experiments = data / "experiments"
    if experiments.is_dir():
        for entry in os.scandir(experiments):
            path = Path(entry.path) / "progress.json"
            if not path.is_file():
                continue
            try:
                progress = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                blocking.append(
                    dict(
                        kind="experiment", id=entry.name, state="unreadable", detail=str(exc)[:120]
                    )
                )
                continue
            if progress.get("state") not in TERMINAL:
                blocking.append(dict(kind="experiment", id=entry.name, state=progress.get("state")))
            trials = progress.get("trials")
            if isinstance(trials, dict):
                for trial, record in trials.items():
                    if record.get("state") not in TERMINAL:
                        blocking.append(
                            dict(
                                kind="trial", id=f"{entry.name}/{trial}", state=record.get("state")
                            )
                        )
    return dict(
        safe=not blocking,
        counts=counts,
        blocking=blocking[:50],
        blocking_total=len(blocking),
        terminal_states=sorted(TERMINAL),
    )


if __name__ == "__main__":
    result = check()
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["safe"] else 2)
