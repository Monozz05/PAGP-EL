"""Offline paired accuracy/cost, fairness, risk association and descriptive plots."""
import argparse
import csv
import json
from copy import deepcopy
from pathlib import Path
import numpy as np
from phase3_validate import summarize
from wave_twin.comparison import compare_frames
from wave_twin.discovery_metrics import recording_events
from wave_twin.research_storage import read_run,read_frame


def stats(values):
    a=np.asarray(values,dtype=float)
    return {'n':len(a),'median':float(np.median(a)),'p95':float(np.percentile(a,95)),
        'mean':float(a.mean()),'std':float(a.std()),'min':float(a.min()),'max':float(a.max())} if len(a) else {'n':0,'unavailable_reason':'No observations'}


def correlation(pairs):
    if len(pairs)<3 or min(np.std(np.asarray(pairs),axis=0))==0:
        return {'value':None,'unavailable_reason':'Fewer than three pairs or constant score/error','n':len(pairs)}
    return {'value':float(np.corrcoef(np.asarray(pairs).T)[0,1]),'unavailable_reason':None,'n':len(pairs)}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('directory',type=Path);args=parser.parse_args();out=args.directory
    raw=json.loads((out/'validation.json').read_text(encoding='utf-8'));assert raw['status']=='passed'
    result={'scope':'Short paired pilots; descriptive variability, not statistical speedup or physical validation','comparisons':[],'pareto':{},'scheduled_runs':[]}
    flat=[]
    for entry in raw['runs']:
        run=read_run(entry['id']);frames=[read_frame(run.id,i) for i in range(run.expected_frames)]
        if entry['label']=='full':continue
        refentry=next(r for r in raw['runs'] if r['scenario']==entry['scenario'] and r['repeat']==entry['repeat'] and r['label']=='full')
        ref=read_run(refentry['id']);reference=[read_frame(ref.id,i) for i in range(ref.expected_frames)]
        rows=[compare_frames(a,b,ref,run) for a,b in zip(reference,frames,strict=True)]
        timed=deepcopy(run);keys={k for f in timed.frames for k in f.timings_s}
        for f in timed.frames:
            for k in keys:f.timings_s.setdefault(k,0.) # absent stage was not executed
        summary=summarize(ref,timed,rows)
        summary.update({k:entry[k] for k in ('scenario','label','repeat','split')})
        summary['steady_time_s']=stats([f.timings_s['frame_end_to_end'] for f in run.frames[1:]])
        summary['path_recall']=summary['matched_paths']/summary['reference_paths'] if summary['reference_paths'] else None
        summary['path_precision']=summary['matched_paths']/summary['method_paths'] if summary['method_paths'] else None
        summary['output_reuse_ratio']=summary['reused_paths']/summary['method_paths'] if summary['method_paths'] else None
        summary['unavailable_reason']='Zero denominator/no matched observations where a metric is null'
        summary['absolute_coherent_power_error_db']=stats([abs(l.coherent_power_error_db.value) for r in rows for l in r.links if l.coherent_power_error_db.value is not None])
        summary['undefined_coherent_power_samples']=sum(l.coherent_power_error_db.value is None for r in rows for l in r.links)
        summary['unmatched_reference_energy']=stats([r.unmatched_reference_energy_ratio.value for r in rows if r.unmatched_reference_energy_ratio.value is not None])
        summary['discovered_paths']=sum(f.accounting.independently_discovered_paths for f in frames)
        events=recording_events(reference,frames,ref,run)
        summary['births']={k:v for k,v in events.items() if k!='frames'}
        (out/(run.id+'-events.json')).write_text(json.dumps(events,indent=2)+'\n',encoding='utf-8')
        if frames[0].scheduler:
            pairs=[];following=[];fair=[]
            for i,(frame,row) in enumerate(zip(frames,rows,strict=True)):
                s=frame.scheduler
                for rx in s.receivers:
                    link=next(l for l in row.links if l.receiver_id==rx.receiver_id)
                    if rx.score is not None and link.channel_nmse.value is not None:pairs.append((rx.score,link.channel_nmse.value))
                    if i+1<len(rows):
                        after=next(l for l in rows[i+1].links if l.receiver_id==rx.receiver_id)
                        if rx.score is not None and after.channel_nmse.value is not None:following.append((rx.score,after.channel_nmse.value))
                    fair.append({'frame':i,**rx.model_dump(mode='json')})
                assert s.used_budget==sum(r.executed for r in s.receivers)==frame.discovery.reconstruction_attempts
                assert all(r.executed<=run.method.policy.maximum_allocation for r in s.receivers)
            summary['scheduler']={'risk_vs_same_frame_postallocation_error':correlation(pairs),
                'risk_vs_next_frame_error':correlation(following),
                'correlation_scope':'Offline association; links/frames dependent, refresh confounding, not calibration or independent predictions',
                'insufficient_budget_frames':sum(f.scheduler.insufficient_minimum_budget for f in frames),
                'maximum_service_age_frames':max(r['service_age_before'] for r in fair),
                'minimum_misses_with_sufficient_budget':sum(not r.minimum_satisfied and r.requested>0 and not f.scheduler.insufficient_minimum_budget and not f.accounting.full_solver_calls for f in frames for r in f.scheduler.receivers),
                'executed_by_receiver':{r.receiver_id:sum(x['executed'] for x in fair if x['receiver_id']==r.receiver_id) for r in frames[0].scheduler.receivers},
                'refresh_kinds':{k:sum(f.scheduler.refresh_kind==k for f in frames) for k in ('mandatory','quality','mandatory_and_quality','none')},
                'max_score':max((r['score'] for r in fair if r['score'] is not None),default=None),
                'deferred_age':stats([r['oldest_deferred_age_frames'] for r in fair]),
                'policy_sha256':frames[0].scheduler.policy_sha256}
            assert summary['scheduler']['minimum_misses_with_sufficient_budget']==0
            (out/(run.id+'-schedule.json')).write_text(json.dumps(fair,indent=2)+'\n',encoding='utf-8')
        for f in run.frames:
            flat.append({'run':run.id,'scenario':entry['scenario'],'label':entry['label'],'repeat':entry['repeat'],'frame':f.index,**f.timings_s})
        result['comparisons'].append(summary)
    for scenario in sorted({s['scenario'] for s in result['comparisons']}):
        candidates=[s for s in result['comparisons'] if s['scenario']==scenario and s['repeat']==0 and s['aggregate_channel_nmse'] is not None]
        # Measured mean includes refresh frames, unlike a median that can hide them.
        result['pareto'][scenario]=[s['label'] for s in candidates if not any(
            t['steady_time_s']['mean']<=s['steady_time_s']['mean'] and t['aggregate_channel_nmse']<=s['aggregate_channel_nmse'] and
            (t['steady_time_s']['mean']<s['steady_time_s']['mean'] or t['aggregate_channel_nmse']<s['aggregate_channel_nmse']) for t in candidates)]
    (out/'analysis.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    with (out/'frame-timings.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=sorted({k for row in flat for k in row}));writer.writeheader();writer.writerows(flat)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    for scenario in ('p5-urban-multi','p5-controlled-multi','p5-heldout-urban'):
        fig,(ax,tab)=plt.subplots(1,2,figsize=(14,7),gridspec_kw={'width_ratios':[1.15,1]},layout='constrained')
        selected=[s for s in result['comparisons'] if s['scenario']==scenario and not s['repeat'] and s['aggregate_channel_nmse'] is not None]
        colors=plt.get_cmap('tab20').colors
        cells=[]
        for i,s in enumerate(selected):
            x=s['steady_time_s']['mean']*1000;y=s['aggregate_channel_nmse']
            ax.scatter(x,y,s=48,color=colors[i%len(colors)],edgecolors='black',linewidths=.3)
            cells.append([s['label'],f'{x:.3f}',f'{y:.5g}'])
        ax.set(xlabel='Mean measured steady frame time (ms)',ylabel='Aggregate channel NMSE relative to matched FULL',title='Measured accuracy-cost points')
        ax.grid(alpha=.2);tab.axis('off')
        table=tab.table(cellText=cells,colLabels=['Method','Mean ms','Channel NMSE'],loc='center',cellLoc='left',colWidths=[.47,.22,.31])
        table.auto_set_font_size(False);table.set_fontsize(9);table.scale(1,1.7)
        for i in range(len(cells)):table[(i+1,0)].set_facecolor((*colors[i%len(colors)][:3],.25))
        fig.suptitle(scenario+' | short paired pilot; linear axes; overlapping points are retained',fontsize=12)
        fig.savefig(out/(scenario+'-accuracy-cost.png'),dpi=160);plt.close(fig)
    print(out/'analysis.json',flush=True)


if __name__=='__main__':main()
