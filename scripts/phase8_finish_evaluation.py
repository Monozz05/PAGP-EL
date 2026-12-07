"""Sequential owned evaluation after the running frozen pilot; no GPU overlap."""
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = ROOT/'docs/phase8/pipeline-20261207T050430Z/execution.json'
while json.loads(source.read_text())['status'] == 'running':
    time.sleep(2)
assert json.loads(source.read_text())['status'] == 'passed'
commands = [[sys.executable,'scripts/'+s+'.py'] for s in [
    'phase8_geometry_pair','phase8_los_pair','phase8_coverage','phase8_kernels',
    'phase8_restart','phase8_lifecycle']]
commands.append([sys.executable,'-m','wave_twin','dynamic','--scenario','p8-b2-intersection',
                 '--run-id','p8-b2-intersection-recorded'])
results=[]
for command in commands:
    start=time.perf_counter()
    print('Starting',command,flush=True)
    result=subprocess.run(command,cwd=ROOT,timeout=3600)
    results.append(dict(command=command,exit_code=result.returncode,wall_s=time.perf_counter()-start))
    (ROOT/'docs/phase8/evaluation-sequence.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    if result.returncode:
        raise SystemExit(result.returncode)
