from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from wave_twin.dynamic_scenes import demos, dynamic_scene
from wave_twin.motion import state_at, vehicle_mesh
from wave_twin.static_validation import reflector_fixture
from wave_twin.storage import content_hash
from wave_twin.topology import (
    Reconstruction,
    SurfaceIndex,
    Visibility,
    extract_topology,
    reconstruct,
    triangle_hit,
)


def fixture():
    scene, config = reflector_fixture()
    index = SurfaceIndex(scene.meshes, content_hash(scene))
    path = SimpleNamespace(
        id="fixture-path", transmitter_id="tx", receiver_id="rx", interaction_object_ids=["wall"]
    )
    topology = extract_topology(path, SimpleNamespace(primitive_indices=[0]), index, "fixture", 0)
    return scene, config, index, topology


def test_connected_coplanar_faces_and_triangle_seams():
    scene, config, index, topology = fixture()
    assert len(index.surfaces) == 1
    assert index.from_interaction("wall", 0).id == index.from_interaction("wall", 1).id
    config.entities[0].position_m = (-5, -5, 7.5)
    config.entities[1].position_m = (5, -5, 7.5)
    result = reconstruct(topology, config.entities, index)
    assert result.status == "valid"  # Exactly on the internal diagonal seam.
    assert np.allclose(result.vertices[1], [0, 0, 7.5])
    primitives = []
    for x in [-1, 1]:
        config.entities[1].position_m = (5 + x, -5, 7.5)
        current = reconstruct(topology, config.entities, index)
        assert current.status == "valid"
        primitives.extend(current.primitive_indices)
    assert len(set(primitives)) == 2
    assert Visibility(scene.meshes).validate(result).status == "valid"


def test_unrelated_coplanar_objects_and_disconnected_patches_remain_separate():
    scene, _, _, _ = fixture()
    mesh = scene.meshes[0].model_copy(deep=True)
    mesh.id = "other-wall"
    mesh.vertices_m = [(x + 100, y, z) for x, y, z in mesh.vertices_m]
    index = SurfaceIndex([*scene.meshes, mesh], content_hash(scene))
    assert len(index.surfaces) == 2
    first = scene.meshes[0].model_copy(deep=True)
    first.triangles += [tuple(i + 4 for i in face) for face in mesh.triangles]
    first.vertices_m += mesh.vertices_m
    assert len(SurfaceIndex([first], content_hash(scene)).surfaces) == 2


def test_image_source_reflection_law_and_finite_face_rejection():
    _, config, index, topology = fixture()
    for x in [-10, 0, 10]:
        config.entities[1].position_m = (x, -7, 3)
        result = reconstruct(topology, config.entities, index)
        assert result.status == "valid"
        tx = np.array(config.entities[0].position_m)
        rx = np.array(config.entities[1].position_m)
        image = tx.copy()
        image[1] *= -1
        expected = image + (rx - image) * (image[1] / (image[1] - rx[1]))
        assert np.linalg.norm(result.vertices[1] - expected) < 1e-12
        assert np.linalg.norm(
            np.diff(np.array(result.vertices), axis=0), axis=1
        ).sum() == pytest.approx(np.linalg.norm(rx - image), abs=1e-12)
    config.entities[0].position_m = (21, -5, 2)
    config.entities[1].position_m = (22, -5, 2)
    assert (
        reconstruct(topology, config.entities, index).reason == "reflection_outside_finite_surface"
    )
    config.entities[0].position_m = (20, -5, 2)
    config.entities[1].position_m = (20, -7, 2)
    assert reconstruct(topology, config.entities, index).status == "uncertain"


def test_sidedness_degeneracy_unsupported_and_geometry_versions():
    _, config, index, topology = fixture()
    config.entities[1].position_m = (5, 5, 2)
    assert (
        reconstruct(topology, config.entities, index).reason
        == "endpoints_on_opposite_surface_sides"
    )
    config.entities[1].position_m = (5, 0, 2)
    assert reconstruct(topology, config.entities, index).status == "uncertain"
    config.entities[1].position_m = (5, -5, 2)
    assert (
        reconstruct(replace(topology, scene_sha256="0" * 64), config.entities, index).status
        == "unsupported"
    )
    assert (
        reconstruct(replace(topology, geometry_versions=("0" * 64,)), config.entities, index).status
        == "unsupported"
    )
    assert reconstruct(topology, config.entities[:1], index).status == "invalid"
    config.entities[0].position_m = (-10, -0.1, 2)
    config.entities[1].position_m = (10, -0.1, 2)
    assert (
        reconstruct(topology, config.entities, index).reason
        == "near_grazing_outside_verified_reuse_domain"
    )
    config.entities[0].position_m = (0, -0.001, 2)
    config.entities[1].position_m = (0, -0.002, 2)
    assert reconstruct(topology, config.entities, index).reason == "segment_below_minimum"


def test_unknown_moving_and_multibounce_topologies():
    scene, _, index, _ = fixture()
    path = SimpleNamespace(
        id="p", transmitter_id="tx", receiver_id="rx", interaction_object_ids=["wall"]
    )
    assert (
        extract_topology(path, SimpleNamespace(primitive_indices=[99]), index, "fixture", 0).status
        == "ambiguous"
    )
    moving = SurfaceIndex(scene.meshes, content_hash(scene), moving_ids=["wall"])
    assert (
        extract_topology(path, SimpleNamespace(primitive_indices=[0]), moving, "fixture", 0).status
        == "unsupported"
    )
    path.interaction_object_ids = ["wall", "wall"]
    assert (
        extract_topology(
            path, SimpleNamespace(primitive_indices=[0, 1]), index, "fixture", 0
        ).reason
        == "multiple_reflections_outside_verified_model"
    )


def test_visibility_endpoint_exclusion_is_specific_to_intended_surface():
    scene, config, index, topology = fixture()
    candidate = reconstruct(topology, config.entities, index)
    assert Visibility(scene.meshes).validate(deepcopy(candidate)).status == "valid"
    near = scene.meshes[0].model_copy(deep=True)
    near.id = "nearby-independent-obstacle"
    near.vertices_m = [(x, y - 5e-7, z) for x, y, z in near.vertices_m]
    blocked = Visibility([*scene.meshes, near]).validate(deepcopy(candidate))
    assert blocked.status == "invalid" and blocked.blocker_object_id == near.id
    # Entire objects are never excluded merely because they own a reflecting face.
    appended = scene.meshes[0].model_copy(deep=True)
    appended.triangles += [tuple(i + 4 for i in face) for face in appended.triangles]
    appended.vertices_m += [(x, y - 2, z) for x, y, z in appended.vertices_m]
    assert Visibility([appended]).validate(deepcopy(candidate)).status == "invalid"


def test_reflection_segment_blocker_and_visual_geometry_exclusion():
    scene, config, index, topology = fixture()
    candidate = reconstruct(topology, config.entities, index)
    blocker = scene.meshes[0].model_copy(deep=True)
    blocker.id = "blocker"
    blocker.vertices_m = [(-3, -2, 0), (-1, -2, 0), (-1, -2, 5), (-3, -2, 5)]
    assert Visibility([*scene.meshes, blocker]).validate(deepcopy(candidate)).status == "invalid"
    blocker.role = "visual_only"
    assert Visibility([*scene.meshes, blocker]).validate(deepcopy(candidate)).status == "valid"


def test_broad_phase_matches_brute_force_on_random_and_coplanar_segments():
    scene, _, _, _ = fixture()
    vis = Visibility(scene.meshes)
    random = np.random.default_rng(19)
    segments = [random.uniform([-30, -10, 0], [30, 10, 20], size=(2, 3)) for _ in range(300)]
    segments += [
        np.array([[-21, 0, 2], [21, 0, 2]]),
        np.array([[-1, -5, 2], [1, 5, 2]]),
        np.array([[50, 0, 2], [60, 0, 2]]),
    ]
    for points in segments:
        reference = vis.validate(
            Reconstruction("valid", "fixture", points.tolist()), brute_force=True
        )
        fast = vis.validate(Reconstruction("valid", "fixture", points.tolist()))
        assert (reference.status, reference.reason) == (fast.status, fast.reason)
    assert triangle_hit([0, -1, 2], [0, 1, 2], vis.triangles[0])[0] == "hit"
    assert triangle_hit([0, 0, 2], [1, 0, 2], vis.triangles[0])[0] == "coplanar"


def test_current_vehicle_meshes_remove_and_restore_visibility():
    scenario = next(s for s in demos() if s.id == "controlled-obstruction")
    scene = dynamic_scene(scenario.scene_id)
    states = []
    for i in range(scenario.clock.frame_count):
        entities, poses = state_at(scenario, i)
        meshes = [
            *scene.scene.meshes,
            *[vehicle_mesh(v, p) for v, p in zip(scenario.vehicles, poses, strict=True)],
        ]
        result = Visibility(meshes).validate(
            Reconstruction("valid", "fixture", [entities[0].position_m, entities[1].position_m])
        )
        states.append(result.status == "valid")
    assert states == [True] * 6 + [False] * 5 + [True] * 6
