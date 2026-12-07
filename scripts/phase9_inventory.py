"""Phase 9 preservation audit and changed-file inventory (no VCS, read-only on evidence)."""

import hashlib
import json
import os
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/phase9"
SKIP = {"node_modules", "dist", "__pycache__", "test-results", "playwright-report", ".pytest_cache", ".ruff_cache"}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_checkpoint(directory):
    inventory = json.loads((directory / "inventory.json").read_text())
    with zipfile.ZipFile(directory / "source.zip") as archive:
        bad = [r["path"] for r in inventory if hashlib.sha256(archive.read(r["path"])).hexdigest() != r["sha256"]]
    return inventory, bad


def explain(record, handover_paths):
    """Justify a recorded change to a file present at handover, or return None.

    Two cases are accepted and reported, never silently skipped:
    (1) a Phase 9 document intentionally rewritten after handover whose interim copy is held in the
        hash-verified handover checkpoint; (2) a trial that was still running when the stat snapshot
        was taken and was later completed by the runner: the file must hash to the trial seal, every
        sealed file must still verify, and the snapshot must predate the seal completion time.
    """
    path = record["path"]
    if path.startswith("docs/phase9/") and path in handover_paths:
        return "intentional post-handover rewrite; interim copy in verified handover checkpoint"
    parts = path.split("/")
    if path.startswith("data/experiments/p9-final-v2/runs/") and len(parts) > 5:
        attempt = ROOT / "/".join(parts[:5])
        seal_path = attempt / "seal.json"
        if not seal_path.is_file():
            return None
        seal = json.loads(seal_path.read_text())
        relative = "/".join(parts[5:])
        completed = datetime.fromisoformat(seal["completed_at"]).timestamp() * 1e9
        if (relative in seal["files"] and record["mtime_ns"] < completed
                and all(sha(attempt / k) == v for k, v in seal["files"].items())):
            return "trial running at snapshot; completed by runner and seal-verified"
    return None


def changed(records):
    return [r["path"] for r in records if not (ROOT / r["path"]).is_file() or sha(ROOT / r["path"]) != r["sha256"]]


def main():
    before_phase9, bad9 = verify_checkpoint(ROOT / "backups/before-phase9-20261207T062732Z")
    handover, bad_handover = verify_checkpoint(ROOT / "backups/claude-handover-phase9-20261207T1045Z")
    historical = json.loads((ROOT / "docs/phase8/preserved-evidence.json").read_text())
    expanded = json.loads((OUT / "preserved-evidence.json").read_text())
    historical_changed, expanded_changed = changed(historical), changed(expanded)

    # Pre-handover Phase 9 evidence: every file present at handover must still exist with the
    # same size; files not written by active processes must keep their modification time.
    snapshot = json.loads((OUT / "handover-evidence-snapshot.json").read_text())
    active = ("data/experiments/p9-final-v2/progress.json", "data/experiments/p9-final-v2/runs/t0410-a001",
              "docs/phase9/postprocess-status.json", "data/experiments/p9-final-v2/analysis-pointer.json")
    handover_paths = {r["path"] for r in handover} if not bad_handover else set()
    missing, altered, explained = [], [], []
    for r in snapshot["files"]:
        p = ROOT / r["path"]
        if not p.is_file():
            if not r["path"].endswith(".lock"):
                missing.append(r["path"])
            continue
        if r["path"].startswith(active) or r["path"].endswith(".lock"):
            continue
        s = p.stat()
        if s.st_size != r["bytes"] or s.st_mtime_ns != r["mtime_ns"]:
            reason = explain(r, handover_paths)
            if reason:
                explained.append(dict(path=r["path"], reason=reason))
            else:
                altered.append(r["path"])

    # Phase 9 evidence hash inventory (all experiment data and Phase 9 docs/evidence).
    evidence = []
    for top in ["data/experiments", "docs/phase9"]:
        for dirpath, _, names in os.walk(ROOT / top):
            for n in names:
                p = Path(dirpath) / n
                rel = p.relative_to(ROOT).as_posix()
                if rel.endswith(".lock") or rel == "docs/phase9/evidence-inventory.json":
                    continue
                evidence.append(dict(path=rel, bytes=p.stat().st_size, sha256=sha(p)))

    # Source inventory relative to the pre-Phase-9 and handover checkpoints.
    previous = {r["path"]: r["sha256"] for r in before_phase9}
    at_handover = {r["path"]: r["sha256"] for r in handover}
    files = {p for p in ROOT.iterdir() if p.is_file() and not p.name.startswith(".env")}
    for folder in ["src", "tests", "frontend", "scripts", "contracts", "docs"]:
        for p in (ROOT / folder).rglob("*"):
            if not p.is_file() or set(p.relative_to(ROOT).parts) & SKIP or any(x.endswith(".egg-info") for x in p.parts):
                continue
            if folder == "docs" and p.suffix != ".md":
                continue
            files.add(p)
    rows = []
    for p in sorted(files):
        name = p.relative_to(ROOT).as_posix()
        digest = sha(p)
        rows.append(dict(path=name, sha256=digest, bytes=p.stat().st_size,
                         since_phase9_start="new" if name not in previous else "unchanged" if digest == previous[name] else "modified",
                         since_handover="new" if name not in at_handover else "unchanged" if digest == at_handover[name] else "modified"))
    result = dict(before_phase9_checkpoint_files=len(before_phase9), before_phase9_checkpoint_bad=bad9,
                  handover_checkpoint_files=len(handover), handover_checkpoint_bad=bad_handover,
                  historical_12583_verified=len(historical) - len(historical_changed), historical_changed=historical_changed,
                  expanded_63187_verified=len(expanded) - len(expanded_changed), expanded_changed=expanded_changed,
                  handover_evidence_files=len(snapshot["files"]), handover_evidence_missing=missing,
                  handover_evidence_altered=altered, handover_evidence_explained=explained, phase9_evidence_files=len(evidence),
                  source_changed_since_handover=[r["path"] for r in rows if r["since_handover"] != "unchanged"])
    (OUT / "preservation-verification.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    (OUT / "source-inventory.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    (OUT / "evidence-inventory.json").write_text(json.dumps(evidence, indent=1), encoding="utf-8")
    print(json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in result.items()}))
    assert not (bad9 or bad_handover or historical_changed or expanded_changed or missing or altered), result


if __name__ == "__main__":
    main()
