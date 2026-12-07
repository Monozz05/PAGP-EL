"""Wait for the owned final matrix, then produce immutable analysis and figures.

This is not Phase 9 acceptance: auxiliary studies and human visual review remain.
No GPU imports or job submission; stops on runner failure/cancellation.
"""

import json
import time
from datetime import UTC, datetime
from pathlib import Path

from wave_twin.evaluation import load_plan
from wave_twin.paths import PROJECT_ROOT
from wave_twin.storage import atomic_json, read_atomic_text


def main():
    directory = PROJECT_ROOT / "data/experiments/p9-final-v2"
    plan = load_plan(directory)
    state_path = PROJECT_ROOT / "docs/phase9/postprocess-status.json"
    last = None
    while True:
        progress = json.loads(read_atomic_text(directory / "progress.json"))
        completed = sum(r["state"] == "completed" for r in progress["trials"].values())
        if completed != last:
            atomic_json(state_path, dict(state="waiting-for-matrix", completed=completed,
                                         planned=len(plan.trials), updated_at=progress["updated_at"]))
            print(f"Waiting: {completed}/{len(plan.trials)}", flush=True)
            last = completed
        if progress["state"] == "completed":
            break
        if progress["state"] != "running":
            atomic_json(state_path, dict(state="stopped", runner_state=progress["state"]))
            raise RuntimeError("Final runner stopped before completing the matrix")
        time.sleep(5)
    stamp = "matrix-" + datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    # Import only after waiting: analysis development must not leave this process
    # executing an old in-memory module while reporting a newer disk source hash.
    from wave_twin.evaluation_analysis import analyze, publish
    from wave_twin.evaluation_exports import export
    from wave_twin.evaluation_publication import figures as focused_figures
    processed = PROJECT_ROOT / "docs/phase9/processed" / stamp
    figures = PROJECT_ROOT / "docs/phase9/figures" / stamp
    atomic_json(state_path, dict(state="analyzing", processed=str(processed)))
    report = analyze(directory, processed)
    assert report["complete"]
    count = export(processed / "results.json", figures)
    focused = focused_figures(processed / "results.json", figures / "focused")
    publish(directory, processed / "results.json")
    atomic_json(state_path, dict(state="matrix-analysis-completed", processed=str(processed),
                                 figures=str(figures), figure_count=count,
                                 focused_figure_count=focused,
                                 trials=report["completed_trials"], frames=report["frames"],
                                 phase9_complete=False,
                                 remaining="Auxiliary studies, final evidence review, regressions and report"))
    print(json.dumps(dict(processed=str(processed), figures=count)), flush=True)


if __name__ == "__main__":
    main()
