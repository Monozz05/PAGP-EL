"""Leased real CUDA validation and microbenchmarks; synthetic fixtures labeled."""
import argparse
from copy import deepcopy
from datetime import UTC, datetime
import json
from pathlib import Path
import time
from types import SimpleNamespace

import numpy as np

from wave_twin.gpu.backend import Backend
from wave_twin.gpu.contracts import ExecutionConfig
from wave_twin.gpu.visibility import numpy_flags, resolve
from wave_twin.lease import GpuLease
from wave_twin.dynamic_scenes import dynamic_scene
from wave_twin.topology import Reconstruction, Visibility

ROOT=Path(__file__).resolve().parents[1]


def synthetic(n):
    rng=np.random.default_rng(610)
    return Visibility([SimpleNamespace(id="synthetic-triangles",role="electromagnetic",vertices_m=rng.uniform(-10,10,(n*3,3)),triangles=np.arange(n*3).reshape(-1,3))])


def main():
    p=argparse.ArgumentParser();p.add_argument('--quick',action='store_true');args=p.parse_args()
    out=ROOT/'docs/phase9'/('kernels-'+datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ'));out.mkdir()
    report={'status':'running','fixture_seed':610,'rows':[],'validation':[],'source':'Synthetic computational fixtures and unchanged canonical Indiranagar geometry; not propagation benchmark results'}
    def save(): (out/'results.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    with GpuLease() as lease:
        backend=Backend(ExecutionConfig(backend='CUDA'),lease)
        cp=backend.cuda
        report['device']=cp.cuda.runtime.getDeviceProperties(0)['name'].decode()
        report['runtime']=cp.cuda.runtime.runtimeGetVersion();report['driver']=cp.cuda.runtime.driverGetVersion()
        report['initialization_s']=backend.initialization
        scenes=[]
        urban=dynamic_scene('bengaluru-indiranagar-300')
        scenes.append(('Indiranagar',Visibility(urban.scene.meshes)))
        scenes.append(('B2',Visibility(dynamic_scene('bengaluru-indiranagar-1200').scene.meshes)))
        rng=np.random.default_rng(611)
        for label,ref in scenes:
            device=backend.upload(ref.triangles)
            for ns in ([0,1,8,129] if args.quick else [0,1,8,32]):
                segments=rng.uniform(-20,20,(ns,2,3)) if label=='synthetic' else rng.uniform([0,0,1],[150,150,15],(ns,2,3))
                if ns>8:
                    segments[:4]=[[[0,0,0],[0,0,0]],[[0,0,0],[1e-12,0,0]],[[0,0,0],[1e6,1e6,1e6]],[[0,0,0],[0,0,1]]]
                expected=[]
                for segment in segments:
                    r=ref.validate(Reconstruction('valid','fixture',segment.tolist()))
                    expected.append((r.status,r.reason,r.blocker_object_id))
                for block in ([128] if args.quick else [128]):
                    backend.config.block_size=block
                    # Two completed warm-ups; compilation separate above.
                    for _ in range(2): backend.cuda_flags(device,segments,len(ref.triangles))
                    samples=[]
                    for repeat in range(3 if args.quick else 7):
                        backend.begin_frame()
                        t=time.perf_counter()
                        flags=backend.cuda_flags(device,segments,len(ref.triangles))
                        wall=time.perf_counter()-t
                        t=time.perf_counter();cpu=numpy_flags(ref,segments);cpu_s=time.perf_counter()-t
                        mismatch=[]
                        for i,segment in enumerate(segments):
                            r,_=resolve(ref,Reconstruction('valid','fixture',segment.tolist()),flags[i:i+1])
                            c,_=resolve(ref,Reconstruction('valid','fixture',segment.tolist()),cpu[i:i+1])
                            actual=(r.status,r.reason,r.blocker_object_id)
                            if actual!=expected[i] or (c.status,c.reason,c.blocker_object_id)!=expected[i]:mismatch.append({'index':i,'input':segment.tolist(),'expected':expected[i],'cuda':actual})
                        if mismatch:
                            report['mismatches']=mismatch;save();raise AssertionError('Categorical mismatch')
                        samples.append({'repeat':repeat,'cuda_wall_s':wall,'optimized_cpu_s':cpu_s,**backend.timings})
                    report['rows'].append({'scene':label,'triangles':len(ref.triangles),'segments':ns,'pairs':ns*len(ref.triangles),'block':block,'grid':backend.counts['max_grid_blocks'],'dtype':'float64','geometry_bytes':device.nbytes,'pool_bytes':backend.pool.total_bytes(),'warmups':2,'samples':samples,'categorical_mismatches':0})
                    save()
            del device
        backend.close()
        report['pool_bytes_after_close']=backend.pool.total_bytes()
        report['status']='passed';save()
    print(out)


if __name__=='__main__':main()

