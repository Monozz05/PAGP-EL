"""Run the unchanged Phase 8 kernel workload into fresh Phase 9 evidence.

Attempt a001 (no flag) failed before execution: the script began with a mis-encoded BOM.
Retries use --attempt aNNN and never overwrite earlier configuration/log/execution files.
"""

import argparse
import json
import subprocess
import sys
import time

from wave_twin.evaluation import digest, fingerprint
from wave_twin.paths import PROJECT_ROOT
from wave_twin.storage import atomic_json, read_atomic_text


def main(attempt=None):
    suffix = "" if attempt is None else "-" + attempt
    configuration = PROJECT_ROOT / f"docs/phase9/configurations/kernel-plan{suffix}.json"
    script = PROJECT_ROOT / "scripts/phase9_kernels.py"
    plan = dict(implementation=fingerprint(), script_sha256=digest(script),
                source="Same computational workload as Phase 8, redirected output only",
                command=[sys.executable, str(script)],
                repetitions=7, warmups=2, block_size=128,
                scenes=["B1", "B2"], segments=[0, 1, 8, 32], attempt=attempt or "a001")
    if attempt:
        plan["retry_reason"] = ("a001 exited with SyntaxError before any measurement: the script began "
                                "with a mis-encoded BOM (C3 AF C2 BB C2 BF). The BOM was restored to EF BB BF; "
                                "the script is now byte-identical to scripts/phase8_kernels.py except its "
                                "docs/phase9 output directory.")
        plan["phase8_script_sha256"] = digest(PROJECT_ROOT / "scripts/phase8_kernels.py")
    with configuration.open("x", encoding="utf-8") as stream:
        json.dump(plan, stream, indent=2)
    previous = PROJECT_ROOT / "data/experiments/p9-coverage-v1/progress.json"
    while True:
        if previous.exists():
            state = json.loads(read_atomic_text(previous))["state"]
            if state == "completed":
                break
            if state != "running":
                raise RuntimeError("Coverage study failed; kernel study not started")
        main_state = json.loads(read_atomic_text(
            PROJECT_ROOT / "data/experiments/p9-final-v2/progress.json"))["state"]
        if main_state not in {"running", "completed"}:
            raise RuntimeError("Main matrix stopped; kernel study not started")
        time.sleep(5)
    assert plan["implementation"] == fingerprint() and plan["script_sha256"] == digest(script)
    start = time.perf_counter()
    log = PROJECT_ROOT / f"docs/phase9/logs/kernel-worker{suffix}.log"
    with log.open("x", encoding="utf-8") as stream:
        result = subprocess.run(plan["command"], cwd=PROJECT_ROOT, stdout=stream, stderr=stream,
                                timeout=1800, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    atomic_json(PROJECT_ROOT / f"docs/phase9/kernel-execution{suffix}.json",
                dict(exit_code=result.returncode, process_wall_s=time.perf_counter()-start,
                     configuration_sha256=digest(configuration), log=str(log), attempt=attempt or "a001"))
    if result.returncode:
        raise RuntimeError("Kernel worker failed; logs preserved")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--attempt", help="Retry identity, e.g. a002")
    main(parser.parse_args().attempt)
