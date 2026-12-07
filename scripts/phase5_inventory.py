"""Reproducible source delta and prior-evidence preservation, without VCS."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    out=ROOT/'docs/phase5'
    old=json.loads((ROOT/'backups/before-phase5-20261206T185447Z/inventory.json').read_text(encoding='utf-8'))
    previous={e['path']:e for e in old}
    files={p for p in ROOT.iterdir() if p.is_file() and not p.name.startswith('.env')}
    for folder in ('src','frontend','tests','scripts','contracts','docs'):
        for p in (ROOT/folder).rglob('*'):
            if not p.is_file() or any(x in {'node_modules','dist','__pycache__','test-results','playwright-report'} or x.endswith('.egg-info') for x in p.relative_to(ROOT).parts):continue
            if folder=='docs' and (p.suffix!='.md' or 'browser-attempt1' in p.parts):continue
            files.add(p)
    rows=[]
    for p in sorted(files):
        relative=p.relative_to(ROOT).as_posix();digest=hashlib.sha256(p.read_bytes()).hexdigest();before=previous.get(relative)
        rows.append({'path':relative,'bytes':p.stat().st_size,'sha256':digest,
            'status':'new' if before is None else 'unchanged' if before['sha256']==digest else 'modified'})
    deleted=sorted(set(previous)-{r['path'] for r in rows})
    assert not deleted,deleted
    preserved=json.loads((out/'preserved-evidence.json').read_text(encoding='utf-8'))
    changed=[e['path'] for e in preserved if not (ROOT/e['path']).is_file() or hashlib.sha256((ROOT/e['path']).read_bytes()).hexdigest()!=e['sha256']]
    assert not changed,changed
    result={'scope':'Source/config/generated contracts and Markdown documents; excludes environments, builds and raw experiment artifacts',
        'checkpoint':'backups/before-phase5-20261206T185447Z','counts':{s:sum(r['status']==s for r in rows) for s in ('new','modified','unchanged')},
        'deleted':deleted,'prior_evidence_files_unchanged':len(preserved),'files':rows}
    (out/'source-inventory.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='files'}))


if __name__=='__main__':main()
