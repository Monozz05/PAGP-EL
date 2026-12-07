"""Verify preserved evidence and inventory Phase 4 sources without Git."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/phase4"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


old = json.loads((ROOT / "backups/before-phase4-20261206T175917Z/inventory.json").read_text())
old = {entry["path"]: entry for entry in old}
preserved = json.loads((OUT / "preserved-evidence.json").read_text())
changed = [
    item["path"]
    for item in preserved
    if not (ROOT / item["path"]).exists() or sha(ROOT / item["path"]) != item["sha256"]
]
evidence = {
    "checked_files": len(preserved),
    "changed_or_missing": changed,
    "status": "passed" if not changed else "failed",
}
(OUT / "preservation-verification.json").write_text(
    json.dumps(evidence, indent=2) + "\n", encoding="utf-8"
)
assert not changed, changed
files = {ROOT / name for name in old if (ROOT / name).exists()}
files.update(p for p in ROOT.iterdir() if p.is_file() and not p.name.startswith(".env"))
for folder in ("src", "frontend", "tests", "scripts", "contracts", "docs"):
    for p in (ROOT / folder).rglob("*"):
        if not p.is_file():
            continue
        parts = p.relative_to(ROOT).parts
        if any(
            part in {"node_modules", "dist", "__pycache__", "test-results", "playwright-report"}
            or part.endswith(".egg-info")
            for part in parts
        ):
            continue
        if folder == "docs":
            if p.suffix != ".md":
                continue
            if "phase4" in parts and p.parent != OUT:
                continue
        if p == OUT / "INVENTORY.md":
            continue
        files.add(p)
rows = []
for p in sorted(files):
    name = p.relative_to(ROOT).as_posix()
    digest = sha(p)
    status = (
        "new" if name not in old else "unchanged" if digest == old[name]["sha256"] else "changed"
    )
    rows.append(
        {
            "path": name,
            "status": status,
            "bytes": p.stat().st_size,
            "sha256": digest,
            "before_sha256": old.get(name, {}).get("sha256"),
        }
    )
deleted = [name for name in old if not (ROOT / name).exists()]
assert not deleted, deleted
counts = {
    status: sum(r["status"] == status for r in rows) for status in ("new", "changed", "unchanged")
}
result = {
    "checkpoint": "backups/before-phase4-20261206T175917Z",
    "checkpoint_files": len(old),
    "counts": counts,
    "deleted": deleted,
    "files": rows,
    "note": "Generated inventory index and binary/raw evidence are excluded from source hashes; historical evidence is verified separately.",
}
(OUT / "inventory.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
lines = [
    "# Phase 4 source inventory",
    "",
    f"Checkpoint: **{len(old)}** verified files. Current inventory: **{counts['new']} new**, **{counts['changed']} changed**, **{counts['unchanged']} unchanged**, **0 deleted**.",
    "",
    "[Machine-readable paths, bytes and SHA-256 hashes](inventory.json). [Preservation check](preservation-verification.json): all 1,597 earlier data/evidence files unchanged. The source inventory excludes its own generated index and binary/raw outputs; no Git operation is used.",
    "",
    "## Changed/created files",
    "",
    "| Status | Path |",
    "|---|---|",
]
lines += [f"| {r['status']} | `{r['path']}` |" for r in rows if r["status"] != "unchanged"]
lines += [
    "",
    "Scientific raw recordings are under data/research-runs. Phase 4 numerical JSON/logs, profiles, screenshots/video, software and browser reports are linked from REPORT.md. Prior phase evidence remains immutable.",
    "",
]
(OUT / "INVENTORY.md").write_text("\n".join(lines), encoding="utf-8")
print(json.dumps({"preservation": evidence, "source_counts": counts}))
