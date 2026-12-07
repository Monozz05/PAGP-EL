"""Rebuild B2 from cached OSM without rewriting any canonical asset."""
import json
import time
from pathlib import Path
from wave_twin.scene_import import build_scene, load_scene

start = time.perf_counter()
rebuilt = build_scene('indiranagar-b2')
saved = load_scene('bengaluru-indiranagar-1200')
assert rebuilt.scene_sha256 == saved.scene_sha256
assert rebuilt.scene.model_dump() == saved.scene.model_dump()
assert rebuilt.objects == saved.objects
result = dict(scene_sha256=rebuilt.scene_sha256, source_sha256=rebuilt.source_sha256,
              physical_scene_exact=True, object_metadata_exact=True,
              elapsed_s=time.perf_counter()-start, statistics=rebuilt.statistics.model_dump())
Path('docs/phase8/regeneration.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
print(json.dumps(result))

