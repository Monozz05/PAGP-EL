"""Explicit B2 spatial pilot; no tiled or incremental map claims."""
import json
import argparse
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from filelock import FileLock
from wave_twin import coverage_storage as store
from wave_twin.coverage_contracts import CoverageConfig, CoverageTx
from wave_twin.scene_import import load_scene

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--snapshots-only', action='store_true')
    args = parser.parse_args()
    stamp = datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')
    out = ROOT/'docs/phase8'/('coverage-'+stamp)
    out.mkdir()
    urban = load_scene('bengaluru-indiranagar-1200')
    base = CoverageConfig(scene_id=urban.scene.id,size_m=(1000,1000),samples_per_tx=500000)
    cases = [(f'cell-{cell}',base.model_copy(update={'cell_size_m':cell})) for cell in [10,5,2,1]]
    cases += [(f'samples-{n}',base.model_copy(update={'samples_per_tx':n})) for n in [100000,1000000]]
    cases.append(('height-5',base.model_copy(update={'height_m':5})))
    cases.append(('multi',base.model_copy(update={'transmitters':[
        CoverageTx(id='west',position_m=urban.defaults.entities[0].position_m,power_dbm=30),
        CoverageTx(id='north',position_m=(*urban.defaults.entities[1].position_m[:2],8),power_dbm=23)]})))
    source = sorted((ROOT/'data/research-runs').glob('p8-b2-r16-v8-full-cpu-0-*/run.json'))[-1].parent.name
    cases.extend((f'snapshot-{i}',base.model_copy(update={'source_kind':'research','source_run':source,
                                                       'source_frame':i})) for i in [0,2,4])
    if args.snapshots_only:
        cases = [(name, config) for name, config in cases if name.startswith('snapshot-')]
    (out/'plan.json').write_text(json.dumps([(n,c.model_dump(mode='json')) for n,c in cases],indent=2),encoding='utf-8')
    report=[]
    with FileLock(str(store.RUNS)+'.supervisor.lock',timeout=0):
        for label,config in cases:
            identity=f'p8-coverage-{label}-{stamp}'
            run=store.create_run(identity,config)
            cmd=[sys.executable,'-m','wave_twin.coverage_worker','--root',str(store.RUNS),'--run-id',run.id]
            start=time.perf_counter()
            result=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=600)
            (out/(label+'.log')).write_text(result.stdout+result.stderr,encoding='utf-8')
            row=dict(label=label,id=identity,exit_code=result.returncode,process_wall_s=time.perf_counter()-start,
                     state=store.read_run(identity).state,command=cmd)
            if row['state']=='completed':
                metadata=store.result(identity)
                row.update(shape=metadata['shape'],timings_s=metadata['timings_s'])
            report.append(row)
            (out/'execution.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
            print(label,row['state'],round(row['process_wall_s'],2),flush=True)
            if row['state']!='completed':break
    print(out)
    if any(row['state'] != 'completed' for row in report):
        raise SystemExit(1)


if __name__=='__main__':main()
