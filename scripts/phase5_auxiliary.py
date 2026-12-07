"""Independent leased selective-receiver feasibility and faithful channel-only HOLD-K."""
import argparse
import json
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
import numpy as np
from wave_twin.adaptive_scenarios import presets
from wave_twin.dynamic_scenes import dynamic_scene
from wave_twin.lease import GpuLease
from wave_twin.motion import state_at
from wave_twin.storage import content_hash

ROOT=Path(__file__).resolve().parents[1]


def write(path,value):
    with path.open('x',encoding='utf-8') as f:json.dump(value,f,indent=2);f.write('\n')


def worker(mode,scenario,out):
    # Worker receives no reference ID. It cannot read any research recording.
    from wave_twin.research_isolation import install_recording_guard
    from wave_twin.research_storage import RUNS
    install_recording_guard(RUNS,'p5-auxiliary-owned-session')
    with GpuLease():
        began=time.perf_counter()
        import mitsuba as mi
        mi.set_variant('cuda_ad_mono_polarized')
        import drjit as dr
        import sionna.rt as rt
        from wave_twin.dynamic_engine import FullSession
        from wave_twin.static_engine import extract,gpu_snapshot
        from wave_twin.environment import package_versions
        session=FullSession(dynamic_scene(scenario.scene_id),scenario)
        initialized=time.perf_counter()
        report={'mode':mode,'scenario':scenario.model_dump(mode='json'),
            'scenario_sha256':content_hash(scenario),'initialization_s':initialized-began,
            'packages':package_versions(),'adapter':mi.variant(),'rows':[],
            'reference_recording_guard_active':True}
        if mode=='hold':
            held=[];source=0
            for index in range(scenario.clock.frame_count):
                start=time.perf_counter();timings={};full=index%4==0
                if full:
                    fresh=session.compute('p5-hold-owned',index,None);source=index
                    held=[{'receiver_id':p.receiver_id,'coefficient_real':p.coefficient_real,
                        'coefficient_imag':p.coefficient_imag,'delay_s':p.delay_s} for p in fresh.frame.paths]
                    timings=fresh.timings_s
                row={'frame_index':index,'simulation_time_s':index*scenario.clock.step_s,
                    'source_frame':source,'full_calls':int(full),'held_channel_components':held,
                    'active_geometry':None,'geometry_unavailable_reason':'HOLD-K holds the previous channel, not current path geometry',
                    'timings_s':timings}
                write(out/f'hold-{index:05d}.json',row)
                row['timings_s']={**timings,'channel_frame_compute_and_write':time.perf_counter()-start}
                report['rows'].append(row)
            report['full_calls']=sum(r['full_calls'] for r in report['rows'])
            report['K']=4
        else:
            entities,_=state_at(scenario,0)
            txs=[e for e in entities if e.kind=='transmitter'];rxs=[e for e in entities if e.kind=='receiver']
            for e in entities:session.scene.get(e.id).position=list(e.position_m)
            # All-receiver warm-up is reported separately from measured batch tests.
            start=time.perf_counter();warm=session.solver(session.scene,**session.settings)
            dr.eval(warm.a,warm.tau);dr.sync_thread();report['all_receiver_warmup_s']=time.perf_counter()-start
            del warm
            for seed in (91,37):
                batches=[rxs,rxs[:1],rxs[1:2],rxs[2:],rxs[:2],rxs[1:],list(reversed(rxs))]
                for repeat in range(2):
                    for batch in (batches if repeat==0 else list(reversed(batches))):
                        start=time.perf_counter()
                        for identity in list(session.scene.receivers):session.scene.remove(identity)
                        for rx in batch:session.scene.add(rt.Receiver(name=rx.id,position=list(rx.position_m)))
                        assert list(session.scene.receivers)==[r.id for r in batch]
                        dr.sync_thread();updated=time.perf_counter()
                        paths=session.solver(session.scene,**{**session.settings,'seed':seed})
                        dr.eval(paths.a,paths.tau);dr.sync_thread();traced=time.perf_counter()
                        config=scenario.solver.model_copy(update={'entities':[*txs,*batch],'seed':seed})
                        frame,details,links=extract(paths,session.identity,session.manifest,config,'p5-selective-owned')
                        extracted=time.perf_counter()
                        row={'seed':seed,'repeat':repeat,'batch_ids':[r.id for r in batch],
                            'timings_s':{'receiver_remove_add_sync':updated-start,'trace_sync':traced-updated,
                                'extraction':extracted-traced,'batch_total':extracted-start},
                            'frame':frame.model_dump(mode='json'),'details':[d.model_dump(mode='json') for d in details],
                            'gpu_memory':gpu_snapshot()}
                        report['rows'].append(row)
            report['sampling']='Matched samples_per_src and path limit per source; receiver order/batch may change stochastic solver internals. Compare observed outputs, do not assume equivalence.'
        dr.sync_thread();report['gpu_memory_final']=gpu_snapshot();report['worker_wall_total_s']=time.perf_counter()-began
        write(out/'results.json',report)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--worker',choices=['hold','selective']);parser.add_argument('--scenario');parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    cases={s.id:s for s in presets()}
    if args.worker:
        worker(args.worker,cases[args.scenario],args.out);return
    out=ROOT/'docs/phase5'/('auxiliary-'+datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ'));out.mkdir(parents=True)
    runs=[]
    for mode in ('selective','hold'):
        for identity in ('p5-controlled-multi','p5-urban-multi'):
            directory=out/(mode+'-'+identity);directory.mkdir()
            cmd=[sys.executable,__file__,'--worker',mode,'--scenario',identity,'--out',str(directory)]
            child=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=300)
            (directory/'worker.log').write_text(child.stdout+child.stderr,encoding='utf-8')
            runs.append({'mode':mode,'scenario':identity,'command':cmd,'exit_code':child.returncode})
            write(directory/'command.json',runs[-1])
            assert child.returncode==0,child.stderr
            print(mode,identity,'passed',flush=True)
    write(out/'execution.json',{'runs':runs});print(out,flush=True)


if __name__=='__main__':main()
