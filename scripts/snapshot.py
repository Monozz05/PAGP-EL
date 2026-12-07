"""Create a local source checkpoint without environments, caches or large evidence."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    destination = ROOT / 'backups' / ('before-phase1-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
    destination.mkdir(parents=True, exist_ok=False)
    files = [p for p in ROOT.iterdir() if p.is_file() and not p.name.startswith('.env')]
    for folder in ('src', 'frontend', 'tests', 'scripts', 'contracts', 'docs'):
        for p in (ROOT / folder).rglob('*'):
            if not p.is_file() or any(part in {'node_modules', 'dist', '__pycache__', 'test-results', 'playwright-report'} or part.endswith('.egg-info') for part in p.relative_to(ROOT).parts):
                continue
            if folder == 'docs' and p.suffix != '.md':
                continue
            files.append(p)
    inventory = []
    with zipfile.ZipFile(destination / 'source.zip', 'x', zipfile.ZIP_DEFLATED) as archive:
        for p in sorted(set(files)):
            data = p.read_bytes()
            relative = p.relative_to(ROOT).as_posix()
            archive.writestr(relative, data)
            inventory.append({'path': relative, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
    with zipfile.ZipFile(destination / 'source.zip') as archive:
        for entry in inventory:
            assert hashlib.sha256(archive.read(entry['path'])).hexdigest() == entry['sha256']
    (destination / 'inventory.json').write_text(json.dumps(inventory, indent=2), encoding='utf-8')
    print(json.dumps({'backup': str(destination), 'files': len(inventory), 'verified': True}))


if __name__ == '__main__':
    main()
