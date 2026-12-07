"""Matched backend matrix. Workers receive no paired reference recording."""
import argparse
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

from wave_twin.adaptive_scenarios import presets
from wave_twin.research_scenarios import presets as original_presets
from wave_twin.gpu.contracts import ExecutionConfig
from wave_twin.research_contracts import ResearchRequest,MethodConfig,DiscoverConfig,SchedulerConfig
from wave_twin.research_storage import RUNS,create_run,read_run

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--smoke',action='store_true');parser.add_argument('--free-space',action='store_true');args=parser.parse_args()
    stamp=datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')
    out=ROOT/'docs/phase8'/(('pipeline-smoke-' if args.smoke else 'pipeline-')+stamp);out.mkdir()
    scenarios={s.id:s for s in [*original_presets(),*presets()]}
    wanted=['p5-controlled-stable','p3-los-obstruction','p4-reflection-entry','p5-controlled-multi','p5-urban-multi','p5-heldout-obstruction','p5-heldout-urban','p3-urban-reflections']
    if args.smoke:wanted=['p5-controlled-multi','p5-urban-multi']
    if args.free_space:wanted=['p3-stationary-free','p3-moving-free']
    methods=[MethodConfig(id='FULL',refresh_interval=None),MethodConfig(id='REFIT',refresh_interval=4),DiscoverConfig(refresh_interval=None,search_mode='bounded',candidate_budget=6),SchedulerConfig(id='ROUND_ROBIN',candidate_budget=6),SchedulerConfig(id='ADAPT',candidate_budget=6)]
    plan=[]
    for si,sid in enumerate(wanted):
        repeats=1 if args.smoke or sid not in ('p5-controlled-multi','p5-urban-multi') else 2
        for repeat in range(repeats):
            for method in (methods[-1:] if args.smoke else methods):
                backends=['CPU'] if method.id=='FULL' else ['CPU','CUDA']
                if not args.smoke and repeat==0 and sid in ('p5-controlled-multi','p5-urban-multi') and method.id!='FULL':backends.insert(0,'REFERENCE')
                if (si+repeat)%2:backends.reverse()
                for backend in backends:
                    request=ResearchRequest(scenario=scenarios[sid],method=method,execution=ExecutionConfig(backend=backend))
                    plan.append({'id':f'p8-baseline-{sid}-{method.id.lower()}-{backend.lower()}-r{repeat}-{stamp}','request':request.model_dump(mode='json'),'repeat':repeat})
    (out/'frozen-plan.json').write_text(json.dumps({'plan':plan,'source_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'src/wave_twin').rglob('*') if p.suffix in ('.py','.cu')}},indent=2),encoding='utf-8')
    report={'status':'running','runs':[]}
    for entry in plan:
        run=create_run(entry['id'],ResearchRequest.model_validate(entry['request']))
        cmd=[sys.executable,'-m','wave_twin.research_worker','--root',str(RUNS),'--run-id',run.id]
        start=time.perf_counter()
        result=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,timeout=180)
        (out/(run.id+'.log')).write_text(result.stdout+'\n'+result.stderr,encoding='utf-8')
        current=read_run(run.id)
        report['runs'].append({'id':run.id,'scenario':run.scenario.id,'method':run.method.id,'backend':run.execution.backend,'repeat':entry['repeat'],'exit_code':result.returncode,'state':current.state,'frames':len(current.frames),'worker_process_wall_s':time.perf_counter()-start,'command':cmd})
        (out/'execution.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(run.id,current.state,flush=True)
        if result.returncode or current.state!='completed':raise RuntimeError(current.error)
    report['status']='passed'
    (out/'execution.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(out)


if __name__=='__main__':main()
