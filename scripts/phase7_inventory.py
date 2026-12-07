"""Verify immutable previous evidence and inventory this milestone without VCS."""
import hashlib,json,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"docs/phase7"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 checkpoint=ROOT/"backups/before-phase7-20261206T213635Z"
 original=json.loads((checkpoint/"inventory.json").read_text())
 with zipfile.ZipFile(checkpoint/"source.zip") as z:
  for r in original:assert hashlib.sha256(z.read(r["path"])).hexdigest()==r["sha256"]
 historical=json.loads((ROOT/"docs/phase6/preserved-evidence.json").read_text())
 changed=[r["path"] for r in historical if not (ROOT/r["path"]).is_file() or sha(ROOT/r["path"])!=r["sha256"]]
 assert not changed,changed
 expanded=json.loads((OUT/"preserved-evidence.json").read_text())
 historical_expanded=[r for r in expanded if not (r["path"].startswith("docs/") and len(Path(r["path"]).parts)==2)]
 expanded_changed=[r["path"] for r in historical_expanded if not (ROOT/r["path"]).is_file() or sha(ROOT/r["path"])!=r["sha256"]]
 assert not expanded_changed,expanded_changed
 result=dict(checkpoint=str(checkpoint.relative_to(ROOT)),checkpoint_files_verified=len(original),historical_files_verified=len(historical),changed=changed,expanded_artifact_files_verified=len(historical_expanded),expanded_changed=expanded_changed,scope="Root-level architecture Markdown is intentionally updated source and is inventoried separately; all prior phase evidence and data are immutable")
 (OUT/"preservation-verification.json").write_text(json.dumps(result,indent=2))
 files={p for p in ROOT.iterdir() if p.is_file() and not p.name.startswith('.env')}
 for folder in ["src","tests","frontend","scripts","contracts","docs"]:
  for p in (ROOT/folder).rglob('*'):
   if not p.is_file() or any(x in {"node_modules","dist","__pycache__","test-results","playwright-report"} or x.endswith('.egg-info') for x in p.parts):continue
   if folder=="docs" and p.suffix!='.md':continue
   files.add(p)
 before={r['path']:r['sha256'] for r in original};rows=[]
 for p in sorted(files):
  name=p.relative_to(ROOT).as_posix();digest=sha(p);rows.append(dict(path=name,sha256=digest,bytes=p.stat().st_size,status='new' if name not in before else 'unchanged' if before[name]==digest else 'modified'))
 (OUT/"source-inventory.json").write_text(json.dumps(dict(files=rows,counts={s:sum(r['status']==s for r in rows) for s in ['new','modified','unchanged']}),indent=2))
 shots=[dict(path=p.relative_to(OUT).as_posix(),sha256=sha(p),bytes=p.stat().st_size) for p in sorted((OUT/'screenshots').glob('*')) if p.is_file()]
 (OUT/'screenshots-inventory.json').write_text(json.dumps(shots,indent=2));print(json.dumps(result))
if __name__=='__main__':main()
