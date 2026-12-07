"""Actual pilot plots; short non-isolated runs, no statistical speedup claim."""
import json
import re
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/phase8/analysis'
OUT.mkdir(exist_ok=True)
rows=[]
for p in (ROOT/'docs/phase8').glob('pipeline-*/analysis.json'):
    rows.extend(json.loads(p.read_text())['runs'])


def finish(fig, ax, name, ylabel, xlabel):
    ax.set_ylabel(ylabel);ax.set_xlabel(xlabel);ax.grid(alpha=.2);ax.legend(fontsize=8)
    fig.tight_layout();fig.savefig(OUT/(name+'.png'),dpi=160);plt.close(fig)


fig,ax=plt.subplots(figsize=(8,5))
for method,backend in [('FULL','CPU'),('ADAPT','CPU'),('ADAPT','CUDA')]:
    data={}
    for row in rows:
        match=re.fullmatch(r'p8-b2-r(16|32|64)-v8',row['scenario'])
        if match and row['method']==method and row['backend']==backend:
            data.setdefault(int(match[1]),[]).append(row['frame_seconds_including_all_full']['mean']*1000)
    if data:
        x=sorted(data);ax.plot(x,[np.median(data[n]) for n in x],'o-',label='FULL / Sionna CUDA' if method=='FULL' else method+'/'+backend)
ax.set_title('B2 / 8 vehicles / includes all FULL fallbacks / short pilot')
finish(fig,ax,'receivers','Complete frame mean (ms), median across available repeats','Receiver count')

fig,ax=plt.subplots(figsize=(9,5))
for backend in ['CPU','CUDA']:
    points=[r for r in rows if r['scenario'] in ['p8-b1-r4-v2','p8-b2-r4-v2'] and r['backend']==backend]
    for method in ['FULL','ADAPT']:
        selected=[r for r in points if r['method']==method]
        if selected:
            ax.scatter([2510 if 'b1' in r['scenario'] else 41406 for r in selected],
                       [r['worker_process_wall_s'] for r in selected],label='FULL / Sionna CUDA' if method=='FULL' else method+'/'+backend)
ax.set_title('Matched central trajectories / complete process including initialization')
finish(fig,ax,'geometry-size','Worker process wall time (s)','RF triangles')

fig,ax=plt.subplots(figsize=(9,5))
for method in ['REFIT','DISCOVER','ROUND_ROBIN','ADAPT']:
    selected=[r for r in rows if r['method']==method and r['channel_nmse'] is not None]
    if selected:
        ax.scatter([r['frame_seconds_including_all_full']['mean']*1000 for r in selected],
                   [r['channel_nmse'] for r in selected],label=method,alpha=.65)
ax.set_title('Paired FULL channel difference / fallback retained; zero is meaningful')
finish(fig,ax,'accuracy-cost','Channel NMSE (linear)','Complete mean frame time (ms)')

fig,ax=plt.subplots(figsize=(9,5))
for p in sorted((ROOT/'docs/phase8').glob('resources-*.json')):
    samples=json.loads(p.read_text())['samples']
    gpu=[s['gpu']['device_used_mib'] for s in samples]
    rss=[max([w['rss_bytes']/2**20 for w in s['workers']],default=0) for s in samples]
    ax.plot(gpu,label='GPU device-wide sampled MiB');ax.plot(rss,label='Largest worker RSS sampled MiB')
ax.set_title('Sampled resource observations / not exact peaks or isolated GPU allocations')
finish(fig,ax,'resource-samples','MiB','Sample index (nominal 2 s plus query overhead)')

coverage=[]
for p in (ROOT/'docs/phase8').glob('coverage-*/execution.json'):
    for row in json.loads(p.read_text()):
        if row['state']=='completed':
            metadata=json.loads((ROOT/'data/coverage-runs'/row['id']/'result.json').read_text())
            coverage.append({**row,'config':metadata['config']})
for prefix,name,xlabel in [('cell-','coverage-resolution','Cell side length (m)'),
                           ('samples-','coverage-samples','Samples per transmitter')]:
    points=[r for r in coverage if r['label'].startswith(prefix)]
    if not points:continue
    points.sort(key=lambda r:float(r['label'].removeprefix(prefix)))
    fig,ax=plt.subplots(figsize=(8,5))
    x=[float(r['label'].removeprefix(prefix)) for r in points]
    ax.plot(x,[r['timings_s']['solver'] for r in points],'o-',label='Synchronized native solver')
    ax.plot(x,[r['process_wall_s'] for r in points],'o-',label='Complete worker process')
    ax.set_title('B2 1 km² native maps / single measurements, not convergence proof')
    finish(fig,ax,name,'Seconds',xlabel)
(OUT/'sources.json').write_text(json.dumps(dict(research_rows=len(rows),coverage=coverage),indent=2),encoding='utf-8')
print(OUT)
