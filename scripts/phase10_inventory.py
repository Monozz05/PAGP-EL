"""Phase 10 preservation audit and changed-file inventory (no VCS; read-only on all evidence).

Verifies the historical 12,583-file and expanded 63,187-file evidence sets, the complete Phase 9
evidence inventory (data/experiments and docs/phase9, including files that should not exist), the
sealed p9-final-v2 publication manifest, the frozen implementation fingerprint and the
before-phase10 source checkpoint. Lists source changes relative to that checkpoint and every data
file added since it was taken (for example recordings created by the browser regression suite).
Writes only to docs/phase10.
"""

import hashlib
import json
import os
import sys
import zipfile
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/phase10"
CHECKPOINT = ROOT / "backups/before-phase10-20261207T123228Z"
SKIP = {
    "node_modules",
    "dist",
    "__pycache__",
    "test-results",
    "playwright-report",
    ".pytest_cache",
    ".ruff_cache",
}


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def changed(records):
    return [
        r["path"]
        for r in records
        if not (ROOT / r["path"]).is_file() or sha(ROOT / r["path"]) != r["sha256"]
    ]


def walk(top):
    for dirpath, _, names in os.walk(ROOT / top):
        for n in names:
            yield Path(dirpath) / n


def main():
    # 1. Source checkpoint taken before any Phase 10 change.
    checkpoint = json.loads((CHECKPOINT / "inventory.json").read_text())
    with zipfile.ZipFile(CHECKPOINT / "source.zip") as archive:
        checkpoint_bad = [
            r["path"]
            for r in checkpoint
            if hashlib.sha256(archive.read(r["path"])).hexdigest() != r["sha256"]
        ]
    started = datetime.fromtimestamp((CHECKPOINT / "inventory.json").stat().st_mtime, UTC)

    # 2. Historical and expanded preserved-evidence sets.
    historical = json.loads((ROOT / "docs/phase8/preserved-evidence.json").read_text())
    expanded = json.loads((ROOT / "docs/phase9/preserved-evidence.json").read_text())
    historical_changed, expanded_changed = changed(historical), changed(expanded)

    # 3. Complete Phase 9 evidence inventory: every recorded file unchanged and no new files.
    evidence = json.loads((ROOT / "docs/phase9/evidence-inventory.json").read_text())
    evidence_changed = changed(evidence)
    recorded = {r["path"] for r in evidence} | {"docs/phase9/evidence-inventory.json"}
    evidence_added = sorted(
        p.relative_to(ROOT).as_posix()
        for top in ["data/experiments", "docs/phase9"]
        for p in walk(top)
        if p.relative_to(ROOT).as_posix() not in recorded and not p.name.endswith(".lock")
    )
    # Differences are explained only by two checked rules; anything else is a failure.
    by_path = {r["path"]: r for r in evidence}
    at_checkpoint = {r["path"]: r["sha256"] for r in checkpoint}

    def explain(path):
        f = ROOT / path
        if not f.is_file():
            return None
        mtime = datetime.fromtimestamp(f.stat().st_mtime, UTC)
        if path in at_checkpoint and sha(f) != at_checkpoint[path]:
            return None  # changed since the Phase 10 checkpoint: never explained
        if mtime < started:
            return "last written before the Phase 10 checkpoint (Phase 9 finalisation)"
        record = by_path.get(path)
        if record and path.endswith(".log"):
            data = f.read_bytes()
            if hashlib.sha256(data[: record["bytes"]]).hexdigest() == record["sha256"]:
                return "append-only log; recorded content intact as prefix"
        return None

    explained, unexplained = [], []
    for path in evidence_changed + evidence_added:
        reason = explain(path)
        (explained if reason else unexplained).append(dict(path=path, reason=reason))

    # 4. Sealed publication manifest (figures, tables and analysis).
    publication = json.loads((ROOT / "docs/phase9/publication/p9-final-v2.json").read_text())
    published = publication["figures"] + publication["tables"]
    publication_bad = [
        a["path"]
        for a in published
        if not (ROOT / a["path"]).is_file() or sha(ROOT / a["path"]) != a["sha256"]
    ]
    analysis_ok = sha(ROOT / publication["analysis_path"]) == publication["analysis_sha256"]
    plan_ok = sha(ROOT / "data/experiments/p9-final-v2/plan.json") == publication["plan_sha256"]

    # 5. Frozen implementation fingerprint (pure hashing of source and versions; no GPU work).
    sys.path.insert(0, str(ROOT / "src"))
    from wave_twin.evaluation import fingerprint

    frozen = json.loads((ROOT / "data/experiments/p9-final-v2/plan.json").read_text())[
        "implementation"
    ]
    current = fingerprint()
    fingerprint_match = current == frozen
    fingerprint_sha = hashlib.sha256(json.dumps(current, sort_keys=True).encode()).hexdigest()

    # 6. Source changes relative to the before-phase10 checkpoint.
    previous = {r["path"]: r["sha256"] for r in checkpoint}
    files = {p for p in ROOT.iterdir() if p.is_file() and not p.name.startswith(".env")}
    for folder in ["src", "tests", "frontend", "scripts", "contracts", "docs"]:
        for p in (ROOT / folder).rglob("*"):
            rel = p.relative_to(ROOT)
            if (
                not p.is_file()
                or set(rel.parts) & SKIP
                or any(x.endswith(".egg-info") for x in rel.parts)
            ):
                continue
            if folder == "docs" and p.suffix != ".md":
                continue
            files.add(p)
    rows = []
    for p in sorted(files):
        name = p.relative_to(ROOT).as_posix()
        digest = sha(p)
        rows.append(
            dict(
                path=name,
                sha256=digest,
                bytes=p.stat().st_size,
                since_phase10_start="new"
                if name not in previous
                else "unchanged"
                if digest == previous[name]
                else "modified",
            )
        )
    present = {r["path"] for r in rows}
    removed = sorted(n for n in previous if n not in present and not (ROOT / n).is_file())

    # 7. Data files added since the checkpoint outside data/experiments (never modifications).
    preserved = {r["path"] for r in expanded}
    added = {}
    for p in walk("data"):
        rel = p.relative_to(ROOT).as_posix()
        if rel.startswith("data/experiments/") or rel in preserved or p.name.endswith(".lock"):
            continue
        if datetime.fromtimestamp(p.stat().st_mtime, UTC) < started:
            continue
        parts = rel.split("/")
        key = "/".join(parts[:3]) if len(parts) > 3 else rel
        added.setdefault(key, 0)
        added[key] += 1

    result = dict(
        generated_at=datetime.now(UTC).isoformat(),
        phase10_checkpoint=CHECKPOINT.name,
        phase10_checkpoint_started=started.isoformat(),
        phase10_checkpoint_files=len(checkpoint),
        phase10_checkpoint_bad=checkpoint_bad,
        historical_12583_verified=len(historical) - len(historical_changed),
        historical_changed=historical_changed,
        expanded_63187_verified=len(expanded) - len(expanded_changed),
        expanded_changed=expanded_changed,
        phase9_evidence_files=len(evidence),
        phase9_evidence_changed=evidence_changed,
        phase9_evidence_added=evidence_added,
        phase9_evidence_explained=explained,
        phase9_evidence_unexplained=unexplained,
        publication_artifacts=len(published),
        publication_bad=publication_bad,
        publication_analysis_ok=analysis_ok,
        publication_plan_ok=plan_ok,
        fingerprint_match=fingerprint_match,
        fingerprint_sha256=fingerprint_sha,
        source_new=[r["path"] for r in rows if r["since_phase10_start"] == "new"],
        source_modified=[r["path"] for r in rows if r["since_phase10_start"] == "modified"],
        source_removed=removed,
        data_added_since_checkpoint=dict(sorted(added.items())),
    )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "preservation-verification.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )
    (OUT / "source-inventory.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print(
        json.dumps(
            {k: (v if not isinstance(v, (list, dict)) else len(v)) for k, v in result.items()}
        )
    )
    assert not (
        checkpoint_bad
        or historical_changed
        or expanded_changed
        or unexplained
        or publication_bad
        or not analysis_ok
        or not plan_ok
        or not fingerprint_match
    ), "preservation failure"


if __name__ == "__main__":
    main()
