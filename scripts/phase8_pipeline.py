"""Frozen manageable B1/B2 paired pilot; every failure retained."""
import json
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from filelock import FileLock
from wave_twin.dynamic_storage import scenarios
from wave_twin.gpu.contracts import ExecutionConfig
from wave_twin.research_contracts import ResearchRequest, MethodConfig, DiscoverConfig, SchedulerConfig
from wave_twin.research_storage import RUNS, create_run, read_run

ROOT = Path(__file__).resolve().parents[1]


def main():
    stamp = datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')
    out = ROOT/'docs/phase8'/('pipeline-'+stamp)
    out.mkdir()
    available = {s.id: s for s in scenarios()}
    methods = [MethodConfig(id='FULL', refresh_interval=None),
               MethodConfig(id='REFIT', refresh_interval=4),
               DiscoverConfig(search_mode='bounded', candidate_budget=6, refresh_interval=None),
               SchedulerConfig(id='ROUND_ROBIN', candidate_budget=6),
               SchedulerConfig(id='ADAPT', candidate_budget=6)]
    plan = []
    for sid in ['p8-b1-r4-v2', 'p8-b2-r16-v8', 'p8-b2-r32-v8', 'p8-b2-r64-v8']:
        chosen = methods if sid in ['p8-b1-r4-v2', 'p8-b2-r16-v8'] else [methods[0], methods[-1]]
        for repeat in range(2 if sid in ['p8-b1-r4-v2', 'p8-b2-r16-v8'] else 1):
            for method in chosen:
                for backend in (['CPU'] if method.id == 'FULL' else (['CPU','CUDA'] if repeat == 0 else ['CUDA','CPU'])):
                    request = ResearchRequest(scenario=available[sid], method=method,
                                              execution=ExecutionConfig(backend=backend))
                    plan.append(dict(id=f'{sid}-{method.id.lower()}-{backend.lower()}-{repeat}-{stamp}',
                                     request=request.model_dump(mode='json'), repeat=repeat))
    (out/'frozen-plan.json').write_text(json.dumps(plan, indent=2), encoding='utf-8')
    report = dict(status='running', runs=[])
    with FileLock(str(RUNS)+'.supervisor.lock', timeout=0):
        for entry in plan:
            run = create_run(entry['id'], ResearchRequest.model_validate(entry['request']))
            cmd = [sys.executable,'-m','wave_twin.research_worker','--root',str(RUNS),'--run-id',run.id]
            start = time.perf_counter()
            try:
                result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                                        encoding='utf-8', errors='replace', timeout=600)
                code = result.returncode
                log = result.stdout + result.stderr
            except subprocess.TimeoutExpired as exc:
                code = -1
                log = 'Owned worker exceeded 600 s and was terminated. '+str(exc)
            (out/(run.id+'.log')).write_text(log, encoding='utf-8')
            current = read_run(run.id)
            row = dict(id=run.id, scenario=run.scenario.id, method=run.method.id,
                       backend=run.execution.backend, repeat=entry['repeat'], exit_code=code,
                       state=current.state, error=current.error, frames=len(current.frames),
                       worker_process_wall_s=time.perf_counter()-start, command=cmd)
            report['runs'].append(row)
            (out/'execution.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
            print(run.id, current.state, round(row['worker_process_wall_s'],2), flush=True)
            if code or current.state != 'completed':
                report['status'] = 'stopped-on-failure'
                break
        else:
            report['status'] = 'passed'
    (out/'execution.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(out, flush=True)


if __name__ == '__main__':
    main()
