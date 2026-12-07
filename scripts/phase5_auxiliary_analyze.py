"""Post-worker selective feasibility and held-channel comparisons; no production inputs."""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from phase5_analyze import stats
from wave_twin.comparison import channel,DEFAULT_OFFSETS_HZ
from wave_twin.contracts import SimulationFrame
from wave_twin.urban_contracts import PathDetail
from wave_twin.dynamic_scenes import dynamic_scene
from wave_twin.topology import SurfaceIndex,extract_topology
from wave_twin.research_storage import read_run,read_frame


def main():
    parser=argparse.ArgumentParser();parser.add_argument('directory',type=Path);parser.add_argument('matrix',type=Path);args=parser.parse_args()
    report={'selective':[],'hold':[]}
    matrix=json.loads((args.matrix/'validation.json').read_text(encoding='utf-8'))
    for directory in args.directory.iterdir():
        if not directory.is_dir():continue
        raw=json.loads((directory/'results.json').read_text(encoding='utf-8'))
        if raw['mode']=='selective':
            scene=dynamic_scene(raw['scenario']['scene_id']);index=SurfaceIndex(scene.scene.meshes,raw['scenario']['scene_sha256'])
            def mapping(row):
                frame=SimulationFrame.model_validate(row['frame']);details={d['path_id']:PathDetail.model_validate(d) for d in row['details']}
                result={}
                for p in frame.paths:
                    t=extract_topology(p,details[p.id],index,'probe',0)
                    assert t.id not in result,'Ambiguous topology in selective probe requires separate treatment'
                    result[t.id]=p
                return result
            comparisons=[]
            for row in raw['rows']:
                baseline=next(r for r in raw['rows'] if r['seed']==row['seed'] and r['repeat']==0 and len(r['batch_ids'])==3)
                ref={k:p for k,p in mapping(baseline).items() if p.receiver_id in row['batch_ids']};met=mapping(row)
                match=set(ref)&set(met);energy=sum(abs(complex(ref[k].coefficient_real,ref[k].coefficient_imag))**2 for k in match)
                error=sum(abs(complex(ref[k].coefficient_real-met[k].coefficient_real,ref[k].coefficient_imag-met[k].coefficient_imag))**2 for k in match)
                comparisons.append({'seed':row['seed'],'repeat':row['repeat'],'batch':row['batch_ids'],
                    'missing':len(set(ref)-set(met)),'additional':len(set(met)-set(ref)),
                    'max_geometry_error_m':max((float(np.max(np.abs(np.asarray(ref[k].vertices_m)-met[k].vertices_m))) for k in match),default=None),
                    'matched_nmse':error/energy if energy else None,'unavailable_reason':None if energy else 'No nonzero matched reference coefficients',
                    'path_count':len(met),'timings_s':row['timings_s'],'memory':row['gpu_memory']})
            grouped={str(size):{key:stats([r['timings_s'][key] for r in comparisons if len(r['batch'])==size]) for key in comparisons[0]['timings_s']} for size in (1,2,3)}
            seed_a=next(r for r in raw['rows'] if r['seed']==91 and len(r['batch_ids'])==3)
            seed_b=next(r for r in raw['rows'] if r['seed']==37 and len(r['batch_ids'])==3)
            report['selective'].append({'scenario':raw['scenario']['id'],'comparisons':comparisons,'batch_times_s':grouped,
                'seed_91_vs_37_topology_symmetric_difference':len(set(mapping(seed_a))^set(mapping(seed_b))),
                'warmup_s':raw['all_receiver_warmup_s'],'initialization_s':raw['initialization_s'],
                'memory_scope':'Device-wide instantaneous nvidia-smi samples, not per-worker allocation/peak',
                'decision':'Feasibility only. Retain global FULL: short batch timing/identity evidence does not validate per-receiver cache replacement and safeguards in dynamic production.'})
        else:
            reference_id=next(r['id'] for r in matrix['runs'] if r['scenario']==raw['scenario']['id'] and r['label']=='full' and r['repeat']==0)
            reference=read_run(reference_id);assert reference.scenario_sha256==raw['scenario_sha256']
            total_error=total_energy=0.;rows=[]
            for row in raw['rows']:
                f=read_frame(reference_id,row['frame_index']);held=[SimpleNamespace(**p) for p in row['held_channel_components']]
                errors=[]
                for rx in (e for e in f.frame.entities if e.kind=='receiver'):
                    rp=[p for p in f.frame.paths if p.receiver_id==rx.id];mp=[p for p in held if p.receiver_id==rx.id]
                    hr=channel(rp,DEFAULT_OFFSETS_HZ);hm=channel(mp,DEFAULT_OFFSETS_HZ)
                    energy=float(np.sum(abs(hr)**2));error=float(np.sum(abs(hm-hr)**2));total_error+=error;total_energy+=energy
                    errors.append({'receiver':rx.id,'channel_nmse':error/energy if energy else None,'unavailable_reason':None if energy else 'Zero reference channel energy'})
                rows.append({'frame':row['frame_index'],'source_frame':row['source_frame'],'links':errors,'timings_s':row['timings_s']})
            report['hold'].append({'scenario':raw['scenario']['id'],'reference':reference_id,'K':4,'full_calls':raw['full_calls'],
                'aggregate_channel_nmse':total_error/total_energy if total_energy else None,'frames':rows,
                'steady_channel_only_time_s':stats([r['timings_s']['channel_frame_compute_and_write'] for r in raw['rows'][1:]]),
                'initialization_s':raw['initialization_s'],'worker_wall_total_s':raw['worker_wall_total_s'],
                'scope':'Faithful held previous channel, no current path geometry. Reduced export/validation workload makes cost distinct from path-producing methods; path recall/validity unavailable by design.'})
    (args.directory/'analysis.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(args.directory/'analysis.json')


if __name__=='__main__':main()
