"""Actual B2 provenance/geometry and bounded-workload regression checks."""

import hashlib
import json

import numpy as np
import pytest
from pydantic import ValidationError
from shapely.geometry import Polygon

from wave_twin.coverage_contracts import CoverageConfig
from wave_twin.geodesy import to_enu, transform_enu
from wave_twin.paths import PROJECT_ROOT
from wave_twin.scale_scenarios import B1, B2, workload
from wave_twin.scene_import import load_scene


def test_b2_real_geometry_identity_and_origin_alignment():
    b1, b2 = load_scene(B1), load_scene(B2)
    assert b2.statistics.buildings == 3157
    assert b2.statistics.electromagnetic_triangles == 41406
    assert b2.scene.origin == b1.scene.origin
    original = {o.osm_id: o for o in b1.objects if o.category == "building"}
    shared = [o for o in b2.objects if o.osm_id in original]
    assert len(shared) >= 190
    # Current OSM acquisition is not assumed identical to the earlier snapshot.
    assert sum(o.rings_m == original[o.osm_id].rings_m for o in shared) >= 190
    for mesh in b2.scene.meshes:
        vertices = np.asarray(mesh.vertices_m)
        triangles = np.asarray(mesh.triangles)
        assert triangles.min() >= 0 and triangles.max() < len(vertices)
        faces = vertices[triangles]
        assert np.all(
            np.linalg.norm(np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0]), axis=1)
            > 0
        )
    raw = PROJECT_ROOT / "data/raw/indiranagar-b2"
    meta = json.loads((raw / "acquisition.json").read_text("utf-8"))
    assert meta["license"] == "ODbL-1.0"
    assert hashlib.sha256((raw / "osm.xml").read_bytes()).hexdigest() == meta["raw_sha256"]
    assert hashlib.sha256((raw / "osm.json").read_bytes()).hexdigest() == b2.source_sha256


def test_boundary_buildings_are_whole_not_clipped_at_analysis_edges():
    b2 = load_scene(B2)
    crossing = []
    for obj in b2.objects:
        if obj.category != "building":
            continue
        poly = Polygon([p[:2] for p in obj.rings_m[0]])
        if poly.bounds[0] < 500 < poly.bounds[2]:
            crossing.append(obj)
    assert crossing
    assert all(any(v[0] > 500 for v in obj.rings_m[0]) for obj in crossing)


def test_explicit_origin_transform_roundtrip():
    a, b = (12.9738, 77.6405, 0), (12.975, 77.645, 4)
    point = (12.976, 77.642, 8)
    p = to_enu(*point, a)
    q = transform_enu(p, a, b)
    np.testing.assert_allclose(q, to_enu(*point, b), atol=1e-8)
    np.testing.assert_allclose(transform_enu(q, b, a), p, atol=1e-8)


def test_large_coverage_retains_transmitter_cell_cap():
    assert CoverageConfig(size_m=(1000, 1000), cell_size_m=1).grid() == (1000, 1000)
    with pytest.raises(ValidationError, match="two million"):
        CoverageConfig(size_m=(1000, 1000), cell_size_m=0.5)
    with pytest.raises(ValidationError, match="dimensions"):
        CoverageConfig(size_m=(1500, 1500))


def test_workload_capacity_rejected_before_geometry_loading():
    with pytest.raises(ValueError, match="capacity"):
        workload(receivers=128)
    with pytest.raises(ValueError, match="capacity"):
        workload(vehicles=17)


def test_mask_chunking_is_exact_against_whole_grid_with_holes():
    import shapely

    from wave_twin.coverage_mask import outdoor_mask

    x, y = np.meshgrid(np.arange(-2, 12, 0.5), np.arange(-2, 12, 0.5))
    coordinates = np.stack([x, y, np.ones_like(x)], axis=-1)
    rings = [
        [(0, 0, 0), (10, 0, 0), (10, 10, 0), (0, 10, 0), (0, 0, 0)],
        [(3, 3, 0), (7, 3, 0), (7, 7, 0), (3, 7, 0), (3, 3, 0)],
    ]
    obj = dict(category="building", rings_m=rings)
    polygon = Polygon([p[:2] for p in rings[0]], [[p[:2] for p in rings[1]]])
    expected = ~shapely.intersects(polygon, shapely.box(x - 0.25, y - 0.25, x + 0.25, y + 0.25))
    for batch in [1, 37, 16384]:
        np.testing.assert_array_equal(outdoor_mask(coordinates, 0.5, [obj], batch), expected)

def test_ply_roundtrips_float32_midpoints(tmp_path):
    from types import SimpleNamespace

    from wave_twin.meshing import write_ply
    # Decimal formatting of the original double can cross a float32 midpoint.
    low = np.float32(123.456)
    high = np.nextafter(low, np.float32(np.inf))
    midpoint = (float(low) + float(high)) / 2
    vertices = [[midpoint - 1e-10, midpoint + 1e-10, 0], [600.123456789, 0, 0], [0, 1, 0]]
    mesh = SimpleNamespace(vertices_m=vertices, triangles=[(0, 1, 2)])
    target = tmp_path / 'midpoint.ply'
    write_ply(mesh, target)
    rows = target.read_text().split('end_header\n')[1].splitlines()[:3]
    actual = np.asarray([[float(v) for v in row.split()] for row in rows], dtype=np.float32)
    np.testing.assert_array_equal(actual, np.asarray(vertices, dtype=np.float32))
