"""CPU geometry/contracts and supervisor tests. Synthetic children use isolated tmp storage."""

import sys
import time
from collections import Counter

import numpy as np
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from shapely.geometry import Polygon

from wave_twin.api import create_app
from wave_twin.geodesy import from_enu, rotation, to_enu
from wave_twin.jobs import JobManager, QueueFullError
from wave_twin.meshing import triangulate, validate_arrays, write_ply
from wave_twin.paths import PROJECT_ROOT
from wave_twin.scene_import import (
    SCENE_ID,
    build_scene,
    building_height,
    footprint,
    load_scene,
    number,
    road_width,
    validate_placement,
)
from wave_twin.static_engine import geometric_details
from wave_twin.storage import content_hash
from wave_twin.urban_contracts import StaticConfig, StaticResult, UrbanScene


@pytest.fixture(scope="module")
def scene():
    return load_scene(SCENE_ID)


def test_wgs84_enu_origin_orientation_and_round_trip():
    origin = [12.9738, 77.6405, 0]
    np.testing.assert_allclose(to_enu(*origin, origin), [0, 0, 0], atol=1e-12)
    assert np.linalg.det(rotation(*origin[:2])) == pytest.approx(1)
    assert to_enu(origin[0], origin[1] + 0.001, 0, origin)[0] == pytest.approx(108.5, abs=0.1)
    assert to_enu(origin[0] + 0.001, origin[1], 0, origin)[1] == pytest.approx(110.63, abs=0.1)
    point = [12.9745, 77.6397, 19.2]
    np.testing.assert_allclose(from_enu(to_enu(*point, origin), origin), point, atol=1e-8)
    with pytest.raises(ValueError):
        to_enu(np.nan, 77, 0, origin)


@pytest.mark.parametrize(
    "polygon",
    [
        Polygon([(0, 0), (8, 0), (8, 2), (3, 2), (3, 8), (0, 8)]),
        Polygon([(0, 0), (10, 0), (10, 10), (0, 10)], [[(3, 3), (3, 7), (7, 7), (7, 3)]]),
    ],
)
def test_concave_and_courtyard_extrusions_are_closed(polygon):
    vertices, faces = triangulate(polygon, 0, 12)
    validate_arrays(vertices, faces, closed=True)
    v, f = np.array(vertices), np.array(faces)
    top = v[f][np.all(v[f, 2] == 12, axis=1)]
    assert sum(Polygon(t[:, :2]).area for t in top) == pytest.approx(polygon.area)
    assert all(polygon.covers(Polygon(t[:, :2])) for t in top)
    volume = np.einsum("ij,ij->i", v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum() / 6
    assert volume == pytest.approx(12 * polygon.area)
    edges = Counter(
        tuple(sorted((a, b))) for t in faces for a, b in zip(t, (*t[1:], t[0]), strict=True)
    )
    assert set(edges.values()) == {2}


def test_invalid_duplicate_and_degenerate_faces_are_rejected():
    for vertices, faces in [
        ([(0, 0, 0), (1, 0, 0), (2, 0, 0)], [(0, 1, 2)]),
        ([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [(0, 1, 2), (2, 1, 0)]),
    ]:
        with pytest.raises(ValueError):
            validate_arrays(vertices, faces)
    with pytest.raises(ValueError, match="closed manifold"):
        validate_arrays([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [(0, 1, 2)], closed=True)


def test_heights_widths_and_unsupported_values_keep_provenance():
    assert building_height({"height": "40 ft"})[0] == pytest.approx(12.192)
    assert "contributor" in building_height({"height": "10 m"})[1]
    assert building_height({"building:levels": "4"})[0] == 12.8
    assert "estimated" in building_height({"height": "unknown"})[1]
    assert building_height({"building": "house"})[0] == 6.4
    assert number("8;12") is None
    assert road_width({"highway": "residential"}) == (6, "estimated: highway class default")
    assert road_width({"lanes": "2"})[0] == 6.4


def test_osm_multipolygon_preserves_holes_and_rejects_open_rings():
    origin = [12.9738, 77.6405, 0]

    def geom(points):
        return [{"lat": origin[0] + y * 0.0001, "lon": origin[1] + x * 0.0001} for x, y in points]

    relation = {
        "type": "relation",
        "tags": {"type": "multipolygon"},
        "members": [
            {
                "type": "way",
                "role": "outer",
                "geometry": geom([(0, 0), (4, 0), (4, 4), (0, 4), (0, 0)]),
            },
            {
                "type": "way",
                "role": "inner",
                "geometry": geom([(1, 1), (2, 1), (2, 2), (1, 2), (1, 1)]),
            },
        ],
    }
    polygon = footprint(relation, origin)
    assert len(polygon.interiors) == 1
    relation["members"][0]["geometry"].pop()
    with pytest.raises(ValueError, match="outer rings"):
        footprint(relation, origin)


def test_offline_import_is_reproducible_and_retains_source(scene):
    rebuilt = build_scene()
    assert rebuilt == scene
    assert scene.statistics.buildings == 197
    assert len([o for o in scene.objects if o.category == "road"]) == scene.statistics.roads
    assert scene.statistics.tagged_heights == 0
    assert scene.statistics.levels_heights + scene.statistics.default_heights == 197
    assert all(
        o.osm_id and o.tags and o.height_method for o in scene.objects if o.category == "building"
    )
    assert any("proposed" in d for d in scene.diagnostics)
    for mesh in scene.scene.meshes:
        validate_arrays(mesh.vertices_m, mesh.triangles, closed=mesh.id.startswith("osm-"))
        if mesh.role == "electromagnetic":
            assert next(m for m in scene.scene.materials if m.id == mesh.material_id).radio_model


def test_contract_hashes_and_source_are_validated(scene):
    data = scene.model_dump()
    data["scene"]["meshes"][0]["vertices_m"][0] = (0, 0, 0)
    with pytest.raises(ValidationError, match="hash"):
        UrbanScene.model_validate(data)
    with pytest.raises(ValueError, match="Invalid scene ID"):
        load_scene("../private")


def test_ply_preserves_primitive_order_and_enu(scene, tmp_path):
    mesh = scene.scene.meshes[0]
    path = tmp_path / "mesh.ply"
    write_ply(mesh, path)
    text = path.read_text("ascii").split("end_header\n")[1].splitlines()
    n = len(mesh.vertices_m)
    np.testing.assert_allclose(
        [[float(v) for v in row.split()] for row in text[:n]], mesh.vertices_m, atol=1e-6
    )
    assert [tuple(int(v) for v in row.split()[1:]) for row in text[n:]] == mesh.triangles


def test_placement_rejects_indoor_and_outside_entities(scene):
    validate_placement(scene, scene.defaults)
    config = scene.defaults.model_copy(deep=True)
    building = next(o for o in scene.objects if o.category == "building")
    config.entities[0].position_m = (*building.center_m[:2], 1.5)
    with pytest.raises(ValueError, match="building"):
        validate_placement(scene, config)
    config.entities[0].position_m = (1000, 1000, 1.5)
    with pytest.raises(ValueError, match="outside"):
        validate_placement(scene, config)


@pytest.mark.parametrize(
    "update",
    [
        {"frequency_hz": float("nan")},
        {"frequency_hz": 0},
        {"max_depth": 4},
        {"samples_per_src": 1000001},
        {"scene_id": "../escape"},
        {"extra": 1},
    ],
)
def test_configuration_limits(scene, update):
    with pytest.raises(ValidationError):
        StaticConfig.model_validate(scene.defaults.model_dump() | update)


def test_recorded_urban_gpu_paths_bind_to_geometry(scene):
    result = StaticResult.model_validate_json(
        (PROJECT_ROOT / "docs/phase1/urban-baseline-01.json").read_text("utf-8")
    )
    assert result.frame.scene_sha256 == content_hash(scene.scene)
    meshes = {m.id: m for m in scene.scene.meshes}
    for path, detail in zip(result.frame.paths, result.path_details, strict=True):
        checked = geometric_details(path, detail.primitive_indices, meshes)
        assert checked == detail
        if path.kind == "specular":
            invalid = path.model_copy(deep=True)
            invalid.vertices_m[1] = (0, 0, 100)
            with pytest.raises(ValueError):
                geometric_details(invalid, detail.primitive_indices, meshes)
    assert result.links[0].los_count == 1
    assert result.links[1].los_count == 0 and result.links[1].reflected_count > 0


def wait_for(manager, identity, states, timeout=6):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        job = manager.get(identity)
        if job.state in states:
            return job
        time.sleep(0.02)
    raise AssertionError(f"Job did not reach {states}: {manager.get(identity)}")


def test_supervisor_bounded_queue_cancel_failure_and_restart(scene, tmp_path):
    manager = JobManager(
        tmp_path, command_factory=lambda job: [sys.executable, "-c", "import time; time.sleep(30)"]
    )
    manager.start()
    try:
        active = manager.submit(scene.defaults)
        wait_for(manager, active.id, {"running"})
        queued = [manager.submit(scene.defaults) for _ in range(3)]
        with pytest.raises(QueueFullError):
            manager.submit(scene.defaults)
        assert manager.cancel(queued[0].id).state == "cancelled"
        manager.cancel(active.id)
        assert wait_for(manager, active.id, {"cancelled"}).result_url is None
        with pytest.raises(ValueError, match="completed"):
            manager.result(active.id)
    finally:
        manager.close()
    failed = JobManager(
        tmp_path,
        command_factory=lambda job: [
            sys.executable,
            "-c",
            "raise RuntimeError('TEST FIXTURE worker failure')",
        ],
    )
    failed.start()
    try:
        job = failed.submit(scene.defaults)
        status = wait_for(failed, job.id, {"failed"})
        assert "TEST FIXTURE worker failure" in status.error
    finally:
        failed.close()


def test_supervisor_timeout(scene, tmp_path):
    manager = JobManager(
        tmp_path,
        timeout_s=0.15,
        command_factory=lambda job: [sys.executable, "-c", "import time; time.sleep(30)"],
    )
    manager.start()
    try:
        job = manager.submit(scene.defaults)
        assert "Exceeded" in wait_for(manager, job.id, {"failed"}).error
    finally:
        manager.close()


def test_supervisor_completion_contract_validation(scene, tmp_path):
    # Transport test only: replay actual recorded output through an isolated synthetic child.
    baseline = PROJECT_ROOT / "docs/phase1/urban-baseline-01.json"

    def command(job):
        code = (
            "import json,sys; from pathlib import Path; "
            "d=json.loads(Path(sys.argv[1]).read_text()); d['id']=sys.argv[2]; "
            "d['frame']['run_id']=sys.argv[2]; Path(sys.argv[3]).write_text(json.dumps(d))"
        )
        return [
            sys.executable,
            "-c",
            code,
            str(baseline),
            job.id,
            str(tmp_path / job.id / "result.json"),
        ]

    manager = JobManager(tmp_path, command_factory=command)
    manager.start()
    try:
        job = manager.submit(scene.defaults)
        assert wait_for(manager, job.id, {"completed", "failed"}).state == "completed"
        assert len(manager.result(job.id).frame.paths) == 8
    finally:
        manager.close()


def test_api_scene_contract_and_bad_requests(tmp_path, scene):
    with TestClient(create_app(jobs_root=tmp_path)) as client:
        assert client.get("/api/scenes").json()["scenes"][0]["id"] == scene.scene.id
        response = client.get("/api/scenes/" + scene.scene.id)
        assert response.status_code == 200
        assert UrbanScene.model_validate(response.json()).scene_sha256 == scene.scene_sha256
        assert client.get("/api/scenes/missing").status_code == 404
        assert client.post("/api/jobs", json={"scene_id": scene.scene.id}).status_code == 422
        invalid = scene.defaults.model_dump(mode="json")
        invalid["entities"][0]["position_m"] = [999, 999, 3]
        assert client.post("/api/jobs", json=invalid).status_code == 422
        assert client.get("/api/jobs/missing").status_code == 404
        assert client.get("/api/jobs").json() == {"runs": []}
    assert not any(m in sys.modules for m in ("mitsuba", "drjit", "sionna.rt", "cupy"))
