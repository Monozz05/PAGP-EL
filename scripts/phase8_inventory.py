"""Verify historical bytes and inventory authorized changes without VCS."""
import hashlib
import json
import zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/phase8'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    checkpoint=json.loads((OUT/'checkpoint.json').read_text())
    backup=ROOT/checkpoint['checkpoint']
    before=json.loads((backup/'inventory.json').read_text())
    with zipfile.ZipFile(backup/'source.zip') as archive:
        for r in before:assert hashlib.sha256(archive.read(r['path'])).hexdigest()==r['sha256']
    preserved=json.loads((OUT/'preserved-evidence.json').read_text())
    changed=[r['path'] for r in preserved if not (ROOT/r['path']).is_file() or sha(ROOT/r['path'])!=r['sha256']]
    old=json.loads((ROOT/'docs/phase7/preserved-evidence.json').read_text())
    old=[r for r in old if not(r['path'].startswith('docs/') and len(Path(r['path']).parts)==2)]
    old_changed=[r['path'] for r in old if not (ROOT/r['path']).is_file() or sha(ROOT/r['path'])!=r['sha256']]
    result=dict(checkpoint_files_verified=len(before),historical_9138_verified=len(old),
                expanded_preserved_files=len(preserved),changed=changed,historical_changed=old_changed)
    (OUT/'preservation-verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    assert not changed and not old_changed,result
    files={p for p in ROOT.iterdir() if p.is_file() and not p.name.startswith('.env')}
    for folder in ['src','tests','frontend','scripts','contracts','docs']:
        for p in (ROOT/folder).rglob('*'):
            if not p.is_file() or any(x in {'node_modules','dist','__pycache__','test-results','playwright-report'} or x.endswith('.egg-info') for x in p.parts):continue
            if folder=='docs' and p.suffix!='.md':continue
            files.add(p)
    previous={r['path']:r['sha256'] for r in before}
    rows=[]
    for p in sorted(files):
        name=p.relative_to(ROOT).as_posix();digest=sha(p)
        rows.append(dict(path=name,sha256=digest,bytes=p.stat().st_size,
                         status='new' if name not in previous else 'unchanged' if digest==previous[name] else 'modified'))
    (OUT/'source-inventory.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
    artifacts=[dict(path=p.relative_to(OUT).as_posix(),sha256=sha(p),bytes=p.stat().st_size)
               for p in sorted(OUT.rglob('*')) if p.is_file() and p.suffix in {'.png','.webm'}]
    (OUT/'visual-inventory.json').write_text(json.dumps(artifacts,indent=2),encoding='utf-8')
    print(json.dumps(result))


if __name__=='__main__':main()
