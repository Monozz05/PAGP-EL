"""Pre-result scenario generation and fixed Phase 9 matrix; no metric inputs."""
import argparse
import json
import random
from collections import Counter
from pathlib import Path

import numpy as np

from wave_twin.adaptive_scenarios import presets as adaptive
from wave_twin.discovery_scenarios import presets as discovery
from wave_twin.dynamic_contracts import ClockConfig, Trajectory, Waypoint
from wave_twin.dynamic_scenes import dynamic_scene
from wave_twin.dynamic_storage import scenarios
from wave_twin.evaluation import ExperimentPlan, Trial, fingerprint, freeze
from wave_twin.gpu.contracts import ExecutionConfig
from wave_twin.motion import validate_scenario
from wave_twin.research_contracts import DiscoverConfig, MethodConfig, ResearchRequest, SchedulerConfig
from wave_twin.research_scenarios import presets
from wave_twin.scale_scenarios import B1, B2

ROOT=Path(__file__).resolve().parents[1]


def realized(base, identity, seed, *, duration=4, step=.25, held=False, still=False):
    s=base.model_copy(deep=True)
    s.id=identity; s.name=identity
    s.description='Phase 9 frozen physical realization; same existing geography; no field validation.'
    s.clock=ClockConfig(duration_s=duration,step_s=step)
    s.solver.seed=seed
    rng=np.random.default_rng(seed)
    for r in s.receivers:
        points=list(r.trajectory.waypoints)
        dz=float(rng.uniform(-.08,.08)) if s.purpose=='compatibility_fixture' else 0
        # Vertical perturbation remains inside supported controlled scene bounds.
        if held and len(points)>1: points=list(reversed(points))
        if still or r.kind=='stationary':points=points[:1]
        if len(points)>1:
            fraction=float(rng.uniform(.78,.98))
            end=np.asarray(points[0].position_m)+fraction*(np.asarray(points[-1].position_m)-points[0].position_m)
            points[-1]=points[-1].model_copy(update={'position_m':tuple(end)})
        r.trajectory=Trajectory(waypoints=[Waypoint(position_m=(p.position_m[0],p.position_m[1],p.position_m[2]+dz),time_s=duration*i/(len(points)-1) if len(points)>1 else None) for i,p in enumerate(points)],route_id=r.trajectory.route_id)
    for v in s.vehicles:
        points=v.trajectory.waypoints
        if still: points=points[:1]
        if held and len(points)>1:
            points=[points[0],points[-1],points[0],points[-1]]
        # New timing realizations; final state may hold after reaching its endpoint.
        finish=duration*float(rng.uniform(.78,.98))
        v.trajectory=Trajectory(waypoints=[Waypoint(position_m=p.position_m,time_s=finish*i/(len(points)-1) if len(points)>1 else None) for i,p in enumerate(points)],route_id=v.trajectory.route_id)
    return validate_scenario(dynamic_scene(s.scene_id),s)


def method(label):
    if label in ['FULL','REFIT','DISTANCE']:
        return MethodConfig(id=label,refresh_interval=None)
    if label in ['DISCOVER-exhaustive','DISCOVER-filtered']:
        return DiscoverConfig(search_mode=label.split('-')[1],refresh_interval=None)
    if label.startswith('DISCOVER-b'):
        return DiscoverConfig(search_mode='bounded',candidate_budget=int(label.split('-b')[1]),refresh_interval=None)
    prefix,budget=label.split('-b'); budget=int(budget)
    cfg=SchedulerConfig(id='ROUND_ROBIN' if prefix=='RR' else 'ADAPT',candidate_budget=budget)
    if prefix=='ADAPT-no-age':
        cfg.policy.weights.age=0
    if prefix=='ADAPT-no-quality':
        cfg.policy.discretionary_refresh=False
    return cfg


def build():
    available={s.id:s for s in [*presets(),*discovery(),*adaptive(),*scenarios()]}
    trials=[];order=random.Random(9009)
    def block(s,groups,labels,realization,split='development',repeat=0):
        entries=[]
        for label,backend in labels:
            entries.append(Trial(id=f't{len(trials)+len(entries):04d}',groups=groups,split=split,realization=realization,repeat=repeat,variant=label,request=ResearchRequest(scenario=s,method=method(label),execution=ExecutionConfig(backend=backend))))
        order.shuffle(entries);trials.extend(entries)
    cpu=lambda labels:[(x,'CPU') for x in labels]
    for k,sid in enumerate(['p3-stationary-free','p3-planar-motion','p4-urban-near-reflections']):
        s=realized(available[sid],f'p9-static-{k}',9100+k,still=True)
        block(s,['E01'],cpu(['FULL','REFIT']),s.id)
    for kind,sid,n in [('planar','p3-planar-motion',5),('free','p3-moving-free',1),('urban','p4-urban-near-reflections',5)]:
        for i in range(n):
            s=realized(available[sid],f'p9-physics-{kind}-{i}',9200+100*['planar','free','urban'].index(kind)+i)
            block(s,['E02','E09'],cpu(['FULL','DISTANCE','REFIT']),s.id)
    for k,sid in enumerate(['p3-los-obstruction','p4-reflection-restoration']):
        for i in range(5):
            s=realized(available[sid],f'p9-obstruction-{k}-{i}',9500+10*k+i)
            block(s,['E03','E09'],cpu(['FULL','REFIT','DISCOVER-filtered']),s.id)
    for k,sid in enumerate(['p4-reflection-entry','p3-finite-exit','p4-seam']):
        for i in range(5 if k==0 else 1):
            s=realized(available[sid],f'p9-discovery-{k}-{i}',9600+10*k+i)
            block(s,['E04','E09'],cpu(['FULL','REFIT','DISCOVER-exhaustive','DISCOVER-b1']),s.id)
    for k,sid in enumerate(['p5-controlled-multi','p5-urban-multi']):
        for i in range(5):
            s=realized(available[sid],f'p9-scheduling-{k}-{i}',9700+10*k+i)
            labels=cpu(['FULL','REFIT','DISCOVER-b6','RR-b1','ADAPT-b1','RR-b6','ADAPT-b6','RR-b24','ADAPT-b24','ADAPT-no-age-b6','ADAPT-no-quality-b6'])
            labels += [(x,'CUDA') for x in ['REFIT','DISCOVER-b6','RR-b6','ADAPT-b6']]
            block(s,['E05','E06','E09'],labels,s.id)
    for sid in ['p5-urban-multi','p5-heldout-urban']:
        block(available[sid],['E05'],cpu(['FULL','RR-b6','ADAPT-b6']),sid+'-historical-reproduction')
    # Fixed-total budget population series. Lower populations are exact subsets.
    base=available['p8-b2-r64-v8']
    population=realized(base,'p9-scale-r64',9800,duration=2,step=.5)
    for n in [1,4,8,16,32,64]:
        s=population.model_copy(deep=True);s.receivers=s.receivers[:n]
        s.id=f'p9-scale-r{n}';s.name=s.id
        s=validate_scenario(dynamic_scene(s.scene_id),s)
        for rep in range(5 if n==16 else 1):
            block(s,['E07','E06'],[('FULL','CPU'),('ADAPT-b6','CPU'),('ADAPT-b6','CUDA')],s.id,'timing_repeat',rep)
    for i in range(5):
        b=realized(available['p8-b1-r4-v2'],f'p9-geometry-b1-{i}',9900+i,duration=4,step=.5)
        for scene_id in [B1,B2]:
            s=b.model_copy(deep=True);s.scene_id=scene_id;s.scene_sha256=dynamic_scene(scene_id).scene_sha256;s.solver.scene_id=scene_id
            s.id=f'p9-geometry-{"b1" if scene_id==B1 else "b2"}-{i}';s.name=s.id
            s=validate_scenario(dynamic_scene(scene_id),s)
            block(s,['E08','E06'],[('FULL','CPU'),('ADAPT-b6','CPU'),('ADAPT-b6','CUDA')],s.id)
    for k,sid in enumerate(['p5-controlled-multi','p3-los-obstruction','p5-urban-multi','p8-b2-r16-v8']):
        for i in range(5):
            s=realized(available[sid],f'p9-heldout-{k}-{i}',11000+10*k+i,duration=12,step=.3,held=True)
            labels=[('FULL','CPU'),('ADAPT-b6','CPU'),('ADAPT-b6','CUDA')]
            if k<3:labels+=cpu(['REFIT','DISCOVER-b6','RR-b6'])
            block(s,['E10','E06'],labels,s.id,'held_out')
    return ExperimentPlan(id='p9-final-v2',description='Prospective paired evaluation on fixed existing geography; all fallback retained. Dedicated exit timing; exact population subsets.',ordering_seed=9009,implementation=fingerprint(),trials=trials)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--freeze',action='store_true');args=parser.parse_args()
    plan=build()
    out=ROOT/'docs/phase9/configurations/final-plan-v2.json'
    if out.exists():raise FileExistsError('Preserve frozen configuration; select a new protocol version')
    out.write_text(plan.model_dump_json(indent=2),encoding='utf-8')
    print(json.dumps(dict(trials=len(plan.trials),frames=sum(t.request.scenario.clock.frame_count for t in plan.trials),groups=Counter(g for t in plan.trials for g in t.groups))))
    if args.freeze:print(freeze(plan))


if __name__=='__main__':main()
