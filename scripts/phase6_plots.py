"""Additional scientific plots: complete frames, FULL impact, accuracy and stages."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from wave_twin.research_storage import read_run,read_frame


def main(out):
    analysis=json.loads((out/'analysis.json').read_text())
    rows=[r for r in analysis['runs'] if r['scenario']=='p5-urban-multi' and '-r0-' in r['id']]
    labels=[r['method']+' / '+r['backend'] for r in rows]
    runs=[read_run(r['id']) for r in rows]
    fig,ax=plt.subplots(figsize=(12,5));ax.boxplot([[f.timings_s['frame_end_to_end']*1000 for f in r.frames] for r in runs],tick_labels=labels,showmeans=True);ax.set_ylabel('Complete frame time (ms), includes initial and refresh FULL');ax.tick_params(axis='x',labelrotation=65);ax.set_title('Indiranagar / repeat 0 / all 17 frames');fig.tight_layout();fig.savefig(out/'frame-distributions.png',dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(12,5));x=np.arange(len(runs));inc=[sum(f.timings_s['frame_end_to_end'] for f in r.frames if not f.full_solver_calls)*1000 for r in runs];full=[sum(f.timings_s['frame_end_to_end'] for f in r.frames if f.full_solver_calls)*1000 for r in runs];ax.bar(x,inc,label='Frames without FULL');ax.bar(x,full,bottom=inc,label='Frames with FULL');ax.set_xticks(x,labels,rotation=65,ha='right');ax.set_ylabel('Sum of complete frame times (ms)');ax.set_title('FULL impact / never excluded from primary latency');ax.legend();fig.tight_layout();fig.savefig(out/'full-impact.png',dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(11,5))
    colors={'REFERENCE':'#2878b5','CPU':'#e58124','CUDA':'#32984d'}
    markers={'REFIT':'s','DISCOVER':'o','ROUND_ROBIN':'^','ADAPT':'D'}
    for r in rows:
        if r['channel_nmse'] is None:continue
        ax.scatter(r['frame_seconds_including_all_full']['mean']*1000,r['channel_nmse'],label=r['method']+' / '+r['backend'],c=colors[r['backend']],marker=markers[r['method']],s=45)
    ax.set_xlabel('Mean complete frame (ms)');ax.set_ylabel('All-path channel NMSE against FULL');ax.set_title('Same-method backend accuracy / Indiranagar repeat 0');ax.legend(loc='center left',bbox_to_anchor=(1,0.5),fontsize=8);ax.grid(alpha=.2);fig.tight_layout();fig.savefig(out/'accuracy-cost.png',dpi=160);plt.close(fig)
    selected=next(r for r in runs if r.method.id=='ADAPT' and r.execution.backend=='CUDA')
    frames=[read_frame(selected.id,i) for i in range(17)]
    stages=['h2d','kernel','d2h','cpu_resolution']
    fig,axes=plt.subplots(1,2,figsize=(13,5))
    for stage in stages:axes[0].plot(range(17),[f.execution.timings_s.get(stage,0)*1000 for f in frames],marker='.',label=stage)
    axes[0].set_ylabel('Milliseconds');axes[0].set_xlabel('Authoritative frame');axes[0].set_title('Disjoint measured visibility subscopes');axes[0].legend()
    axes[1].plot(range(17),[f.timings_s['frame_end_to_end']*1000 for f in selected.frames],label='Complete frame')
    axes[1].plot(range(17),[f.execution.timings_s.get('visibility_total',0)*1000 for f in frames],label='Nested visibility total')
    axes[1].set_title('Visibility versus complete frame (not additive)');axes[1].set_xlabel('Authoritative frame');axes[1].set_ylabel('Milliseconds');axes[1].legend();fig.tight_layout();fig.savefig(out/'runtime-stages.png',dpi=160);plt.close(fig)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path);args=p.parse_args();main(args.folder)
