"""Sample actual worker RSS and device-wide GPU usage; never label samples as exact peak."""
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import psutil
from wave_twin.static_engine import gpu_snapshot

ROOT = Path(__file__).resolve().parents[1]
out = ROOT/'docs/phase8'/('resources-'+datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')+'.json')
rows = []
idle = 0
for _ in range(1800):
    workers = []
    pipeline = False
    for p in psutil.process_iter(['pid','name','cmdline','memory_info']):
        try:
            cmd = p.info['cmdline'] or []
            if not (p.info['name'] or '').lower().startswith('python'):
                continue
            if any('phase8_pipeline.py' in s for s in cmd):
                pipeline = True
            if 'wave_twin.research_worker' in cmd:
                workers.append(dict(pid=p.pid, rss_bytes=p.info['memory_info'].rss, command=cmd))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    rows.append(dict(at=datetime.now(UTC).isoformat(), workers=workers, gpu=gpu_snapshot()))
    out.write_text(json.dumps(dict(scope='2 s samples, worker RSS and device-wide GPU; sampled maxima are not exact peaks', samples=rows),indent=2),encoding='utf-8')
    idle = 0 if pipeline else idle+1
    if idle >= 3:
        break
    time.sleep(2)
print(out)
