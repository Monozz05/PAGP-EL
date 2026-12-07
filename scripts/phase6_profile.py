"""Leased CPU profiles at 1/3/8 receivers; preserves full recording overhead."""
from datetime import UTC,datetime
import json
from pathlib import Path
import pstats
import subprocess
import sys

from wave_twin.adaptive_scenarios import presets
from wave_twin.dynamic_contracts import ReceiverMotion
from wave_twin.motion import validate_scenario
from wave_twin.dynamic_scenes import dynamic_scene
from wave_twin.gpu.contracts import ExecutionConfig
from wave_twin.research_contracts import ResearchRequest,DiscoverConfig
from wave_twin.research_storage import RUNS,create_run,read_run

ROOT=Path(__file__).resolve().parents[1]


def main():
    stamp=datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ');out=ROOT/'docs/phase6'/('profiles-'+stamp);out.mkdir()
    rows=[]
    for count in (1,3,8):
        scenario=next(s for s in presets() if s.id=='p5-urban-multi').model_copy(deep=True)
        template=scenario.receivers
        scenario.id=f'p6-profile-{count}rx'
        scenario.name=f'Indiranagar CPU profiling / {count} receivers'
        scenario.receivers=[ReceiverMotion(id=f'rx-profile-{i}',trajectory=template[i%3].trajectory.model_copy(deep=True)) for i in range(count)]
        for i,r in enumerate(scenario.receivers):
            for w in r.trajectory.waypoints:
                w.position_m=(w.position_m[0]+0.02*i,w.position_m[1],w.position_m[2])
        # Synchronize static solver endpoint declarations with authoritative motion.
        tx=[e for e in scenario.solver.entities if e.kind=='transmitter']
        from wave_twin.contracts import EntityState
        scenario.solver.entities=[*tx,*[EntityState(id=r.id,kind='receiver',position_m=r.trajectory.waypoints[0].position_m) for r in scenario.receivers]]
        validate_scenario(dynamic_scene(scenario.scene_id),scenario)
        request=ResearchRequest(scenario=scenario,method=DiscoverConfig(search_mode='filtered',refresh_interval=None),execution=ExecutionConfig(backend='REFERENCE'))
        run=create_run(f'p6-profile-{count}-{stamp}',request)
        cmd=[sys.executable,'-m','cProfile','-o',str(out/f'{count}.pstats'),'-m','wave_twin.research_worker','--root',str(RUNS),'--run-id',run.id]
        result=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
        (out/f'{count}.log').write_text(result.stdout+result.stderr,encoding='utf-8')
        with (out/f'{count}.txt').open('w') as f:pstats.Stats(str(out/f'{count}.pstats'),stream=f).strip_dirs().sort_stats('cumulative').print_stats(110)
        current=read_run(run.id)
        rows.append({'receivers':count,'id':run.id,'exit_code':result.returncode,'command':cmd,'state':current.state})
        (out/'execution.json').write_text(json.dumps(rows,indent=2))
        if result.returncode:raise RuntimeError(current.error)
    print(out)


if __name__=='__main__':main()
