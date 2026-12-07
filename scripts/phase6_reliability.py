"""Explicitly labeled fault injection, GPU edge cases and real worker lifecycle."""
import argparse
from copy import deepcopy
from datetime import UTC, datetime
import json
from pathlib import Path
import subprocess
import sys
import time
from types import SimpleNamespace

import numpy as np

from wave_twin.gpu.backend import Backend
from wave_twin.gpu.contracts import ExecutionConfig
from wave_twin.gpu.visibility import BatchedVisibility, resolve
from wave_twin.lease import GpuLease
from wave_twin.topology import Visibility, Reconstruction, triangle_hit

ROOT=Path(__file__).resolve().parents[1]


def probe(out):
    report={'status':'running','cases':[],'faults':[]}
    with GpuLease() as lease:
        backend=Backend(ExecutionConfig(backend='CUDA'),lease)
        rng=np.random.default_rng(619)
        triangles=np.concatenate([rng.uniform(-10,10,(257,3,3)),np.array([[[0,0,0],[0,2,0],[0,0,2]],[[0,2,0],[0,2,2],[0,0,2]],[[8,0,0]]*3])])
        mesh=SimpleNamespace(id='synthetic-boundary-triangles',role='electromagnetic',vertices_m=triangles.reshape(-1,3),triangles=np.arange(len(triangles)*3).reshape(-1,3))
        reference=Visibility([mesh]);view=BatchedVisibility([mesh],backend)
        segments=np.concatenate([rng.uniform(-11,11,(257,2,3)),np.array([[[1,1,1],[-1,1,1]],[[0,.5,.5],[0,1,1]],[[1,0,0],[1,1,1]],[[-1,.5,.5],[0,.5,.5]],[[0,0,0],[0,0,0]],[[1e-12,0,0],[-1e-12,0,0]],[[1e6,1,1],[-1e6,1,1]],[[1e-13,.1,.1],[1e-13,1,1]]])])
        for repeat in range(3):
            flags=backend.flags(view,segments)
            relevant=0
            for si,(a,b) in enumerate(segments):
                # Check EVERY scalar positive, not just the first blocker.
                for ti in reference.candidates(a,b):
                    kind,_,_=triangle_hit(a,b,reference.triangles[ti])
                    if kind is not None:
                        relevant+=1
                        assert flags[si,ti]!=0, json.dumps({'segment':segments[si].tolist(),'triangle':reference.triangles[ti].tolist(),'kind':kind})
                candidate=Reconstruction('valid','fixture',segments[si].tolist())
                expected=reference.validate(deepcopy(candidate))
                actual,_=resolve(reference,candidate,flags[si:si+1])
                assert (expected.status,expected.reason,expected.blocker_object_id)==(actual.status,actual.reason,actual.blocker_object_id)
            report['cases'].append({'repeat':repeat,'segments':len(segments),'triangles':len(triangles),'all_scalar_positive_pairs_preserved':relevant,'mismatches':0})
        nonfinite=backend.cuda_flags(view.device,np.array([[[np.nan,0,0],[1,0,0]]]),len(triangles))
        assert np.all(nonfinite==2)
        report['nonfinite']='all pairs conservatively flagged for reference resolution; production validator rejects before dispatch'
        oldmax=backend.config.max_pairs;backend.config.max_pairs=1
        try:backend.flags(view,segments)
        except MemoryError as exc:report['faults'].append({'type':'bounded capacity rejection','error':str(exc)})
        else:raise AssertionError('Capacity not enforced')
        backend.config.max_pairs=oldmax
        original=backend.cuda_flags
        def fail(*args):raise MemoryError('INJECTED bounded allocation failure; no system memory exhaustion attempted')
        backend.cuda_flags=fail
        try:backend.flags(view,segments[:1])
        except MemoryError as exc:report['faults'].append({'type':'strict injected failure','error':str(exc)})
        else:raise AssertionError('Strict CUDA silently fell back')
        backend.config.strict=False;backend.begin_frame()
        backend.flags(view,segments[:1])
        d=backend.diagnostics(False)
        assert d.actual=='CPU' and not d.kernels and d.fallback_reasons
        report['explicit_cpu_fallback']=d.model_dump(mode='json')
        backend.cuda_flags=original;backend.config.strict=True
        backend.begin_frame();backend.flags(view,segments[:1])
        assert backend.diagnostics(False).actual=='CUDA_HYBRID'
        report['recovery_after_injected_failure']='passed'
        del view
        backend.close();report['pool_after_close']=backend.pool.total_bytes()
        assert report['pool_after_close']==0
        initialize=Backend._initialize
        def no_device(self):raise RuntimeError('INJECTED unavailable GPU')
        Backend._initialize=no_device
        try:
            fallback=Backend(ExecutionConfig(backend='CUDA',strict=False),lease)
            assert fallback.cuda is None and fallback.fallbacks
            report['unavailable_gpu']=fallback.fallbacks
            try:Backend(ExecutionConfig(backend='CUDA'),lease)
            except RuntimeError:report['strict_unavailable']='passed'
            else:raise AssertionError('Strict missing device accepted')
        finally:Backend._initialize=initialize
    report['status']='passed'
    (out/'gpu-edge-and-faults.json').write_text(json.dumps(report,indent=2),encoding='utf-8')


def main():
    p=argparse.ArgumentParser();p.add_argument('--probe',type=Path);args=p.parse_args()
    if args.probe:return probe(args.probe)
    from wave_twin.adaptive_scenarios import presets
    from wave_twin.research_contracts import ResearchRequest,SchedulerConfig
    from wave_twin.research_storage import RUNS,create_run,read_run,read_frame
    from wave_twin.storage import atomic_json
    stamp=datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')
    out=ROOT/'docs/phase6'/('reliability-'+stamp);out.mkdir()
    command=[sys.executable,__file__,'--probe',str(out)]
    check=subprocess.run(command,capture_output=True,text=True,timeout=90)
    (out/'probe.log').write_text(check.stdout+check.stderr)
    if check.returncode:raise RuntimeError(check.stderr)
    report={'command':command,'exit_code':check.returncode,'workers':[]}
    scenario=next(s for s in presets() if s.id=='p5-urban-multi').model_copy(deep=True)
    scenario.clock.step_s=0.05
    request=ResearchRequest(scenario=scenario,method=SchedulerConfig(candidate_budget=24),execution=ExecutionConfig(backend='CUDA'))
    for mode in ('cancel','restart'):
        run=create_run(f'p6-lifecycle-{mode}-{stamp}',request)
        command=[sys.executable,'-m','wave_twin.research_worker','--root',str(RUNS),'--run-id',run.id]
        with (out/(mode+'.log')).open('w') as log:
            proc=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT)
            deadline=time.monotonic()+60
            while time.monotonic()<deadline:
                current=read_run(run.id)
                if len(current.frames)>=3:break
                if proc.poll() is not None:raise RuntimeError(current.error)
                time.sleep(.05)
            else:proc.terminate();proc.wait();raise TimeoutError('No committed prefix')
            atomic_json(RUNS/run.id/'control.json',{'pause':True})
            for _ in range(200):
                if read_run(run.id).state=='paused':break
                time.sleep(.05)
            else:raise AssertionError('Pause not observed')
            count=len(read_run(run.id).frames)
            atomic_json(RUNS/run.id/'control.json',{'pause':False})
            for _ in range(200):
                if len(read_run(run.id).frames)>count:break
                time.sleep(.02)
            else:raise AssertionError('Resume not observed')
            atomic_json(RUNS/run.id/'control.json',{'cancel':True})
            code=proc.wait(timeout=30)
        current=read_run(run.id)
        assert code==0 and current.state=='cancelled' and len(current.frames)>count
        for i in range(len(current.frames)):read_frame(current.id,i)
        report['workers'].append({'id':current.id,'exit_code':code,'state':current.state,'replayable_frames':len(current.frames),'pause_resume':'passed'})
    report['status']='passed'
    (out/'lifecycle.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(out)


if __name__=='__main__':main()
