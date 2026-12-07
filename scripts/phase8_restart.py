"""Terminate only an owned worker; recover its immutable prefix in an isolated root."""
from datetime import UTC,datetime
import json
from pathlib import Path
import subprocess
import sys
import time

from wave_twin import research_storage as storage
from wave_twin.dynamic_storage import scenarios as presets
from wave_twin.dynamic_jobs import DynamicJobs
from wave_twin.gpu.contracts import ExecutionConfig
from wave_twin.research_contracts import ResearchRequest,SchedulerConfig

ROOT=Path(__file__).resolve().parents[1]


def main():
    out=ROOT/'docs/phase8'/('restart-'+datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ'));out.mkdir();root=out/'isolated-recordings'
    scenario=next(s for s in presets() if s.id=='p8-b2-r4-v2').model_copy(deep=True);scenario.clock.step_s=.05
    request=ResearchRequest(scenario=scenario,method=SchedulerConfig(candidate_budget=24),execution=ExecutionConfig(backend='CUDA'))
    run=storage.create_run('owned-interrupted-cuda',request,root)
    cmd=[sys.executable,'-m','wave_twin.research_worker','--root',str(root),'--run-id',run.id]
    with (out/'interrupted.log').open('w') as log:
        process=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT)
        try:
            for _ in range(9000):
                if len(storage.read_run(run.id,root).frames)>=3:break
                if process.poll() is not None:raise RuntimeError('Worker exited before prefix')
                time.sleep(.02)
            else:raise TimeoutError('No prefix')
        finally:
            if process.poll() is None:process.terminate()
            process.wait(timeout=30)
    prefix=storage.read_run(run.id,root)
    hashes=[f.sha256 for f in prefix.frames]
    manager=DynamicJobs(root,storage=storage,worker_module='wave_twin.research_worker',id_prefix='research')
    manager.start();manager.close()
    recovered=storage.read_run(run.id,root)
    assert recovered.state=='failed' and [f.sha256 for f in recovered.frames]==hashes
    for i in range(len(hashes)):storage.read_frame(run.id,i,root)
    scenario.clock.step_s=.25
    fresh=storage.create_run('fresh-after-interruption',ResearchRequest(scenario=scenario,method=request.method,execution=request.execution),root)
    command=[sys.executable,'-m','wave_twin.research_worker','--root',str(root),'--run-id',fresh.id]
    result=subprocess.run(command,capture_output=True,text=True,timeout=300)
    (out/'fresh.log').write_text(result.stdout+result.stderr)
    current=storage.read_run(fresh.id,root)
    assert result.returncode==0 and current.state=='completed'
    # Mandatory fallback can legitimately use only Sionna for a scene state.
    for i in range(len(current.frames)): storage.read_frame(fresh.id,i,root)
    report={'status':'passed','interrupted_pid':process.pid,'interrupted_exit_code':process.returncode,'recovered_state':recovered.state,'recovered_frames':len(hashes),'preserved_sha256':hashes,'fresh_exit_code':result.returncode,'fresh_frames':len(current.frames),'commands':[cmd,command]}
    (out/'results.json').write_text(json.dumps(report,indent=2));print(out)


if __name__=='__main__':main()
