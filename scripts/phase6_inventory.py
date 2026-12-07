"""Verify the source checkpoint and every pre-Phase-6 evidence hash, without VCS."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[1]
CHECKPOINT=ROOT/'backups/before-phase6-20261206T195048Z'
OUT=ROOT/'docs/phase6'


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    inventory=json.loads((CHECKPOINT/'inventory.json').read_text(encoding='utf-8'))
    with zipfile.ZipFile(CHECKPOINT/'source.zip') as archive:
        for entry in inventory:
            assert hashlib.sha256(archive.read(entry['path'])).hexdigest()==entry['sha256']
    preserved=json.loads((OUT/'preserved-evidence.json').read_text(encoding='utf-8'))
    changed=[r['path'] for r in preserved if not (ROOT/r['path']).is_file() or digest(ROOT/r['path'])!=r['sha256']]
    prior=json.loads((ROOT/'docs/phase5/preserved-evidence.json').read_text(encoding='utf-8'))
    prior_changed=[r['path'] for r in prior if not (ROOT/r['path']).is_file() or digest(ROOT/r['path'])!=r['sha256']]
    result={'checkpoint':str(CHECKPOINT.relative_to(ROOT)),'checkpoint_files_verified':len(inventory),'historical_evidence_files_verified':len(preserved),'historical_evidence_changed':changed,'phase5_original_evidence_files_verified':len(prior),'phase5_original_evidence_changed':prior_changed}
    (OUT/'preservation-verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    assert not changed and not prior_changed,result
    previous={e['path']:e for e in inventory}
    files={p for p in ROOT.iterdir() if p.is_file() and not p.name.startswith('.env')}
    for folder in ('src','frontend','tests','scripts','contracts','docs'):
        for p in (ROOT/folder).rglob('*'):
            if not p.is_file() or any(x in {'node_modules','dist','__pycache__','test-results','playwright-report'} or x.endswith('.egg-info') for x in p.relative_to(ROOT).parts):continue
            if folder=='docs' and p.suffix!='.md':continue
            files.add(p)
    rows=[]
    for p in sorted(files):
        name=p.relative_to(ROOT).as_posix();sha=digest(p);old=previous.get(name)
        rows.append({'path':name,'bytes':p.stat().st_size,'sha256':sha,'status':'new' if old is None else 'unchanged' if old['sha256']==sha else 'modified'})
    deleted=sorted(set(previous)-{r['path'] for r in rows})
    assert not deleted,deleted
    data={'checkpoint':str(CHECKPOINT.relative_to(ROOT)),'scope':'Source, configuration, generated contracts and Markdown; raw evidence separately inventoried','counts':{s:sum(r['status']==s for r in rows) for s in ('new','modified','unchanged')},'deleted':deleted,'files':rows}
    (OUT/'source-inventory.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
    screenshots=[{'path':p.relative_to(OUT).as_posix(),'bytes':p.stat().st_size,'sha256':digest(p)} for p in sorted((OUT/'screenshots').glob('*')) if p.is_file()]
    (OUT/'screenshots-inventory.json').write_text(json.dumps(screenshots,indent=2),encoding='utf-8')
    print(json.dumps({**result,'source_counts':data['counts'],'deleted':deleted,'visual_artifacts':len(screenshots)}))


if __name__=='__main__':main()
