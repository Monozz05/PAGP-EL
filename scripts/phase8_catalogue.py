"""Independent exhaustive/filtered B2 subset; no FULL recording is read."""
import json
import time
from pathlib import Path

from wave_twin.discovery import SurfaceCatalogue
from wave_twin.research_contracts import DiscoverConfig
from wave_twin.scene_import import load_scene, validate_placement
from wave_twin.contracts import EntityState
from shapely.geometry import LineString, Point
from wave_twin.topology import SurfaceIndex, Visibility

ROOT = Path(__file__).resolve().parents[1]
scene = load_scene('bengaluru-indiranagar-1200')
start = time.perf_counter()
index = SurfaceIndex(scene.scene.meshes, scene.scene_sha256)
indexed = time.perf_counter()
cat = SurfaceCatalogue(index, {m.id:m.radio_model for m in scene.scene.materials}, 3.5e9)
visibility = Visibility(scene.scene.meshes)
report = dict(scene_sha256=scene.scene_sha256, surfaces=len(index.surfaces),
              index_seconds=indexed-start, catalogue_seconds=cat.build_s, cases=[])
solver = scene.defaults.model_copy(update={'max_depth':1})
tx = solver.entities[0]
roads = [LineString([p[:2] for p in o.rings_m[0]]) for o in scene.objects if o.category == 'road']
road = min(roads, key=lambda line: line.distance(Point(tx.position_m[:2])))
pos = road.interpolate(min(road.length - 1, road.project(Point(tx.position_m[:2])) + 10))
near = EntityState(id='rx-near',kind='receiver',position_m=(pos.x,pos.y,1.5))
validate_placement(scene, solver.model_copy(update={'entities':[tx,near]}))
for rx in [*solver.entities[1:],near]:
    outputs = []
    for mode in ['exhaustive', 'filtered']:
        began = time.perf_counter()
        found, stats, timings, reasons = cat.search(
            [solver.entities[0],rx],visibility,DiscoverConfig(search_mode=mode),
            solver,'p8-independent-subset',1)
        outputs.append([(c.topology.id,c.geometry.vertices,c.coefficient.real,c.coefficient.imag)
                        for c in found])
        report['cases'].append(dict(receiver=rx.id,mode=mode,wall_s=time.perf_counter()-began,
                                    stats=stats.model_dump(mode='json'),timings_s=timings,
                                    fallback_reasons=reasons,accepted=outputs[-1]))
    assert outputs[0] == outputs[1], 'Filtered/exhaustive supported candidate mismatch'
report['status']='passed'
path = ROOT/'docs/phase8/catalogue-subset-near-verified.json'
with path.open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
print(json.dumps(dict(surfaces=report['surfaces'],cases=len(report['cases']),status=report['status'])))
