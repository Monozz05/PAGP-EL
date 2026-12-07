# Indiranagar scene provenance and reproduction

The scene is centered at **12.9738° N, 77.6405° E**, around Bengaluru's 100 Feet Road and adjoining cross streets. The nominal selection is 300 × 300 m. Intersecting buildings are retained whole; ground spans E=[−164,168], N=[−163,168] m: **332 × 331 m**. Highest modeled roof: 19.2 m. Geometry outside this finite scene is absent.

## Source and cache

- © OpenStreetMap contributors, [ODbL attribution](https://www.openstreetmap.org/copyright).
- Acquisition timestamp: **2026-12-06T12:46:15.492441+00:00**.
- [Official map API request](https://api.openstreetmap.org/api/0.6/map?bbox=77.63911,12.97244,77.64189,12.97516), bbox west,south,east,north. [API semantics](https://wiki.openstreetmap.org/wiki/API_v0.6#Retrieving_map_data_by_bounding_box:_GET_/api/0.6/map).
- `data/raw/indiranagar/osm.xml`: original 500,048-byte response. `osm.json`: normalized geometry and original tags. `acquisition.json`: URL, time, bounds, origin, both checksums and attribution.
- Normalized source SHA-256: `8ae1275839597bf2e803f1fa52033a546fa9ab96be2de4a509351c3ca531c482`.
- Offline import validates raw and normalized checksums. Acquisition is an explicit CLI action, never a page-load request. Existing caches are reused without silent refresh.

## Geometry and estimates

WGS84 geodetic coordinates are transformed through ECEF to right-handed ENU. Horizontal coordinates are rounded to 1 µm; terrain is flattened to U=0. Origin altitude zero is a modeling reference, **not Bengaluru's surveyed elevation**. Renderer mapping is (E,N,U) → (E,U,−N), with determinant +1.

Of 200 building records, three fail the domain/minimum-area selection; 197 remain. None has an explicit height tag. **37** use `building:levels × 3.2 m`; **160** use class defaults: house/detached 2 storeys, apartments/commercial/office 4, retail 3, industrial/warehouse 2, garage 1, otherwise 3. These are estimates, not independent surveys. Source tags and the chosen method remain on each object. Ambiguous or unsupported height values are not treated as measurements.

Footprints preserve concavities and holes. Building ways must close; multipolygon members assemble into outer/inner rings, with incomplete or unsupported structures rejected. Invalid polygons pass through GEOS `make_valid` with diagnostics. Boundaries constrain roof/floor triangulation; exterior and courtyard walls are extruded consistently. Checks enforce valid indices, positive area/volume, no duplicate/degenerate faces, manifold edges and consistent orientation. [Shapely constrained triangulation](https://shapely.readthedocs.io/en/stable/reference/shapely.constrained_delaunay_triangles.html). This extract has no building multipolygons; synthetic unit fixtures independently exercise hole and concavity handling.

Ground and buildings form **198 electromagnetic meshes / 2,510 triangles**. Buildings use homogeneous ITU concrete unless explicitly tagged brick; ground uses ITU very-dry-ground. Materials, flat terrain and homogeneous roofs/facades are assumptions. No measured facade, interior, vegetation, terrain relief, RF calibration or elevated transport is included.

**35 ground-level road segments** supply centerlines. Width priority: tagged width, lanes × 3.2 m, then highway-class defaults: primary 15, secondary 11, tertiary 8, residential 6, living street 5, service 4, footway 1.8, path/steps 1.5 m; otherwise 6 m. Proposed/construction/elevated/tunnel/area roads are excluded with diagnostics. Road buffers are unioned at junctions, excluding buildings. Pavements are inferred 1.5 m buffers. Road/pavement surfaces are visual-only, snapped to 1 mm to remove numerical slivers. Road picking resolves the nearest original centerline at the selected point, not a surveyed junction boundary.

The **275 canonical meshes** have **2,736 vertices**, **2,510 RF triangles** and **946 visual surface triangles**. Decorative windows and paint derive from those shapes in merged renderer buffers and never enter electromagnetic calculations. Radio housings/masts are illustrative; configured antenna phase centers are authoritative. Their appearance does not imply a measured antenna pattern or acquired telecommunications infrastructure.

The transmitter and two receivers are deterministic experimental placements on actual unoccupied streets, screened against buildings. One modeled link has LOS and the other is obstructed. These are configurable virtual entities, not surveyed deployed base stations or receivers.

## Shared representation

`data/scenes/bengaluru-indiranagar-300/scene.json` is authoritative. Scene SHA-256: `e60d70022a577d2db8fec2dd0d68e6c0cf483d844d750d2deacc1cfa2884106f`. Formatted file: 926,052 bytes; compact JSON: 334,460 bytes, approximately 53.5 kB gzip. The API enables compression.

The solver writes only EM meshes to PLY in ENU. Faces retain source order. Mitsuba-loaded coordinates/faces are checked against the canonical source, allowing 30 µm for float32 quantization. Runtime shape pointers map back to stable source mesh IDs; primitive indices reference canonical triangles. The browser uses those same positions/indices under the rigid coordinate rotation. Scientific mode displays actual triangle edges and omits decorative facades/paving/paint.

```powershell
# Offline rebuild, including checksum validation:
.\.venv\Scripts\python.exe -m wave_twin import-scene
# Explicit acquisition only if the named raw cache is absent:
.\.venv\Scripts\python.exe -m wave_twin.acquisition --candidate indiranagar --fetch
```

To change geography or estimation policy, preserve the original cache/scene, create a new scene version/identity and recompute results. The importer refuses to overwrite installed canonical geometry with a different scene hash. Core operation needs no imagery, access token, paid API or online tiles.
