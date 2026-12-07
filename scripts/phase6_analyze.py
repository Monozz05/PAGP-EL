"""Offline scientific pairing, pipeline equivalence, plots and dashboard exports."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from wave_twin.comparison import compare_frames
from wave_twin.gpu.reports import BenchmarkReport
from wave_twin.research_storage import read_run, read_frame


def stats(values):
    a=np.asarray(values,float)
    return dict(mean=float(a.mean()),median=float(np.median(a)),p95=float(np.percentile(a,95)),std=float(a.std()),min=float(a.min()),max=float(a.max()),n=len(a))


def write(path,data):path.write_text(json.dumps(data,indent=2),encoding='utf-8')


def plots(out,points,title):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    labels=[p['label'] for p in points];x=np.arange(len(points))
    for name,columns,ylabel in [('cpu-cuda',['cpu_ms','cuda_ms'],'Milliseconds (complete operation/frame)'),('kernel-transfer',['kernel_ms','transfer_ms'],'Milliseconds'),('memory',['device_bytes'],'Custom live buffer bytes'),('speedup',['speedup'],'CPU / CUDA ratio'),('numerical',['mismatches'],'Categorical mismatches')]:
        fig,ax=plt.subplots(figsize=(max(9,len(points)*.55),5))
        for j,key in enumerate(columns):
            vals=[p[key] if p[key] is not None else np.nan for p in points]
            ax.bar(x+(j-.5*(len(columns)-1))*.32,vals,width=.30,label=key)
        ax.set_xticks(x,labels,rotation=65,ha='right',fontsize=8);ax.set_ylabel(ylabel);ax.set_title(title);ax.legend();ax.grid(axis='y',alpha=.2);fig.tight_layout();fig.savefig(out/(name+'.png'),dpi=160);plt.close(fig)


def kernels(out):
    raw=json.loads((out/'results.json').read_text(encoding='utf-8'));points=[];summaries=[]
    for row in raw['rows']:
        summary={k:v for k,v in row.items() if k!='samples'}
        summary['statistics_s']={k:stats([r.get(k,0) for r in row['samples']]) for k in ['cuda_wall_s','optimized_cpu_s','kernel','h2d','d2h','allocation']}
        summaries.append(summary)
        if row['block']!=128:continue
        med=lambda k:summary['statistics_s'][k]['median']*1000
        points.append(dict(label=f"{row['scene']} / {row['segments']} segments",work_items=row['pairs'],cpu_ms=med('optimized_cpu_s'),cuda_ms=med('cuda_wall_s'),kernel_ms=med('kernel'),transfer_ms=med('h2d')+med('d2h'),device_bytes=row['geometry_bytes']+row['pairs']+row['segments']*48,mismatches=0,full_calls=None,speedup=med('optimized_cpu_s')/med('cuda_wall_s') if med('cuda_wall_s') and row['pairs'] else None))
    dashboard=dict(id=out.name,kind='Visibility microbenchmark',device=raw['device'],source=raw['source'],limitations=['Seven repeats after two warm-ups. CUDA operation includes allocation/transfer/synchronization; CPU vectorized predicate baseline excludes shared scalar resolution, as does CUDA.','128-thread summary; raw evidence includes all four block sizes. No AUTO threshold or universal speedup claim.'],points=points)
    BenchmarkReport.model_validate(dashboard)
    write(out/'dashboard.json',dashboard);write(out/'analysis.json',{'rows':summaries});plots(out,points,'Float64 visibility predicates / recorded medians')


def canonical(value):
    if isinstance(value,dict):return {k:canonical(v) for k,v in value.items() if k not in {'source_run_id','recorded_at','timings_s'}}
    if isinstance(value,list):return [canonical(v) for v in value]
    return value


def pipeline(out):
    execution=json.loads((out/'execution.json').read_text());rows=execution['runs'];loaded={r['id']:read_run(r['id']) for r in rows}
    points=[];pairs=[];metrics=[];flat=[]
    key=lambda r:(r['scenario'],r['method'],r['repeat'])
    for row in rows:
        run=loaded[row['id']]
        times=[f.timings_s['frame_end_to_end'] for f in run.frames]
        full=next((r for r in rows if r['scenario']==row['scenario'] and r['method']=='FULL' and r['repeat']==row['repeat']),None)
        comparisons=[]
        if full is not None and row['method']!='FULL':
            ref=loaded[full['id']]
            for i in range(len(run.frames)):
                comparisons.append(compare_frames(read_frame(ref.id,i),read_frame(run.id,i),ref,run).model_dump(mode='json'))
        write(out/(run.id+'-comparison.json'),comparisons)
        errors=sum(c['channel_error_energy'] for c in comparisons) if comparisons and 'channel_error_energy' in comparisons[0] else sum(sum(x['channel_error_energy'] for x in c['links']) for c in comparisons)
        energy=sum(sum(x['reference_channel_energy'] for x in c['links']) for c in comparisons)
        metrics.append({'id':run.id,'scenario':row['scenario'],'method':row['method'],'backend':row['backend'],'frame_seconds_including_all_full':stats(times),'steady_seconds_including_refresh':stats(times[1:]),'sum_frame_s':sum(times),'worker_process_wall_s':row['worker_process_wall_s'],'full_calls':sum(f.full_solver_calls for f in run.frames),'missing_path_frames':sum(len(c['missing_reference_path_ids']) for c in comparisons),'additional_path_frames':sum(len(c['additional_method_path_ids']) for c in comparisons),'channel_nmse':errors/energy if energy else None})
        for f in run.frames:flat.append({'run':run.id,'index':f.index,'backend':row['backend'],'full':f.full_solver_calls,**f.timings_s})
        if row['backend']!='CUDA':continue
        other=next(r for r in rows if key(r)==key(row) and r['backend']=='CPU');cpu=loaded[other['id']]
        mismatches=[];gpu_frames=[]
        for i in range(len(run.frames)):
            a,b=read_frame(cpu.id,i),read_frame(run.id,i);gpu_frames.append(b)
            for field in ['path_details','links','path_audits','diagnostics','accounting','discovery','scheduler']:
                av=canonical(a.model_dump(mode='json')[field]);bv=canonical(b.model_dump(mode='json')[field])
                if av!=bv:mismatches.append({'index':i,'field':field,'cpu':av,'cuda':bv})
            if a.frame.paths!=b.frame.paths:mismatches.append({'index':i,'field':'paths'})
            assert a.scenario_sha256==b.scenario_sha256 and a.method_sha256==b.method_sha256 and a.state_sha256==b.state_sha256
        pair={'cpu':cpu.id,'cuda':run.id,'frames':len(run.frames),'mismatches':mismatches,'cuda_frames':sum(bool(f.execution.kernels) for f in gpu_frames),'calls':sum(f.execution.calls for f in gpu_frames)}
        pairs.append(pair)
        if mismatches:write(out/'equivalence-failure.json',pairs);raise AssertionError(f"Pipeline mismatch {run.id}: {mismatches[:1]}")
        ctime=sum(f.timings_s['frame_end_to_end'] for f in cpu.frames)/len(cpu.frames)*1000
        gtime=sum(times)/len(times)*1000
        diag=[f.execution for f in gpu_frames]
        points.append(dict(label=f"{row['scenario'].replace('p5-','').replace('p3-','').replace('p4-','')} {row['method']} r{row['repeat']}",work_items=sum(d.work_items for d in diag),cpu_ms=ctime,cuda_ms=gtime,kernel_ms=sum(d.timings_s.get('kernel',0) for d in diag)/len(diag)*1000,transfer_ms=sum(d.timings_s.get('h2d',0)+d.timings_s.get('d2h',0) for d in diag)/len(diag)*1000,device_bytes=max(d.device_buffer_bytes for d in diag),mismatches=len(mismatches),full_calls=sum(f.full_solver_calls for f in run.frames),speedup=ctime/gtime if any(d.kernels for d in diag) else None))
    dashboard=dict(id=out.name,kind='Complete pipeline',device='RTX 3060 Laptop / recorded worker evidence',source='Same-method matched CPU/CUDA frames on controlled and real Indiranagar scenarios. All FULL frames included.',limitations=['Count budgets and frozen ADAPT unchanged. Descriptive short runs, not thermally isolated trials.','CPU coefficients/scheduler/resolution remain. CUDA denotes hybrid visibility acceleration, not an all-GPU pipeline. Zero-work cells have no custom CUDA speedup ratio.'],points=points)
    BenchmarkReport.model_validate(dashboard);write(out/'dashboard.json',dashboard)
    write(out/'analysis.json',{'equivalence':pairs,'runs':metrics})
    columns=sorted({k for r in flat for k in r})
    with (out/'frame-times.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=columns);w.writeheader();w.writerows(flat)
    plots(out,points,'Complete matched-method frame means / includes FULL')
    print(json.dumps({'pairs':len(pairs),'frames':sum(p['frames'] for p in pairs),'mismatches':sum(len(p['mismatches']) for p in pairs)}))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path);args=p.parse_args()
    (kernels if (args.folder/'results.json').exists() else pipeline)(args.folder)
