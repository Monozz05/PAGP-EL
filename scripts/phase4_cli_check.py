"""Exercise the public DISCOVER CLI and both explicit comparison modes."""

import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

from wave_twin.research_storage import read_frame, read_run

root = Path(__file__).resolve().parents[1]
stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
out = root / "docs/phase4" / ("cli-" + stamp)
out.mkdir(parents=True)
identity = "p4-cli-entry-" + stamp
base = [sys.executable, "-m", "wave_twin"]
commands = [
    base
    + [
        "research",
        "--scenario",
        "p4-reflection-entry",
        "--method",
        "DISCOVER",
        "--search-mode",
        "filtered",
        "--refresh-interval",
        "0",
        "--run-id",
        identity,
    ]
]
for reference, kind in [("full", "FULL"), ("refit-off", "REFIT")]:
    commands.append(
        base
        + [
            "compare",
            "--reference",
            f"p4-p4-reflection-entry-{reference}-r0-20261206T181430Z",
            "--reference-kind",
            kind,
            "--method-run",
            identity,
            "--frame",
            "7",
            "--output",
            str(out / (kind.lower() + "-comparison.json")),
        ]
    )
report = {"commands": [], "status": "running", "run": identity}
for i, command in enumerate(commands):
    child = subprocess.run(
        command,
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
    )
    (out / f"{i}.log").write_text(child.stdout + child.stderr, encoding="utf-8")
    report["commands"].append({"command": command, "exit_code": child.returncode})
    (out / "verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    assert child.returncode == 0, child.stderr
run = read_run(identity)
assert run.state == "completed" and run.reference_recording_guard_active
assert read_frame(identity, 7).accounting.independently_discovered_paths == 1
paired = json.loads((out / "full-comparison.json").read_text())
assert paired["discovery_recall"]["value"] == 1 and not paired["missing_reference_path_ids"]
assert json.loads((out / "refit-comparison.json").read_text())["reference_method"] == "REFIT"
report.update(
    status="passed", frames=len(run.frames), guard_active=run.reference_recording_guard_active
)
(out / "verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(out)
