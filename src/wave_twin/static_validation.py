"""Explicitly labeled controlled geometry fixtures; never published as urban results."""

import numpy as np

from wave_twin.contracts import EntityState, Material, Mesh, Provenance, SceneManifest
from wave_twin.static_engine import solve
from wave_twin.urban_contracts import StaticConfig


def reflector_fixture():
    provenance = Provenance(
        source="Analytical test fixture",
        license="Project test fixture",
        description="Finite vertical plane y=0, x in [-20,20], z in [0,15]",
        height_method="not_applicable",
    )
    scene = SceneManifest(
        id="fixture-reflector",
        name="CONTROLLED TEST: finite planar reflector",
        kind="compatibility_fixture",
        origin=None,
        materials=[
            Material(id="concrete", name="ITU concrete", radio_model="concrete", color="#aaaaaa")
        ],
        meshes=[
            Mesh(
                id="wall",
                material_id="concrete",
                role="electromagnetic",
                vertices_m=[(-20, 0, 0), (20, 0, 0), (20, 0, 15), (-20, 0, 15)],
                triangles=[(0, 1, 2), (0, 2, 3)],
                provenance=provenance,
            )
        ],
        provenance=provenance,
    )
    config = StaticConfig(
        scene_id=scene.id,
        max_depth=1,
        samples_per_src=20000,
        entities=[
            EntityState(id="tx", kind="transmitter", position_m=(-5, -5, 2)),
            EntityState(id="rx", kind="receiver", position_m=(5, -5, 2)),
        ],
    )
    return scene, config


def obstruction_fixture():
    scene, config = reflector_fixture()
    scene.id = "fixture-obstruction"
    scene.name = "CONTROLLED TEST: LOS obstruction"
    config.scene_id = scene.id
    config.entities[0].position_m = (0, -5, 2)
    config.entities[1].position_m = (0, 5, 2)
    return scene, config


def run_validation(progress=lambda stage: None):
    from wave_twin.compatibility import check_sionna

    free_space, _, _ = check_sionna()
    scene, config = reflector_fixture()
    reflection = solve(scene, config, "fixture-reflector-check", progress=progress)
    paths = [p for p in reflection.frame.paths if p.kind == "specular"]
    if len(paths) != 1:
        raise AssertionError(f"Expected one finite-wall reflected path; received {len(paths)}")
    path = paths[0]
    point_error = float(np.linalg.norm(np.array(path.vertices_m[1]) - [0, 0, 2]))
    detail = next(d for d in reflection.path_details if d.path_id == path.id)
    length_error = abs(detail.length_m - np.sqrt(200))
    if point_error > 0.001 or length_error > 0.001 or path.interaction_object_ids != ["wall"]:
        raise AssertionError("Image-source reflection geometry mismatch")
    blocked_scene, blocked_config = obstruction_fixture()
    blocked = solve(blocked_scene, blocked_config, "fixture-obstruction-check", progress=progress)
    if any(p.kind == "los" for p in blocked.frame.paths):
        raise AssertionError("Direct LOS survives an opaque intersecting wall")
    # Remove wall using the same endpoints: establishes the unobstructed control.
    blocked_scene.meshes = []
    unblocked = solve(
        blocked_scene, blocked_config, "fixture-obstruction-control", progress=progress
    )
    if sum(p.kind == "los" for p in unblocked.frame.paths) != 1:
        raise AssertionError("Unobstructed control did not produce LOS")
    return {
        "purpose": "controlled_numerical_fixtures",
        "status": "passed",
        "free_space": free_space,
        "reflection": {
            "point_error_m": point_error,
            "length_error_m": float(length_error),
            "expected_point_m": [0, 0, 2],
            "expected_length_m": float(np.sqrt(200)),
            "result": reflection.model_dump(mode="json"),
            "scope": (
                "Image-source point, length, delay and specular geometry; no "
                "analytical reflected-amplitude claim"
            ),
        },
        "obstruction": {
            "blocked_path_count": len(blocked.frame.paths),
            "blocked_los_count": 0,
            "unblocked_los_count": 1,
            "blocked_result": blocked.model_dump(mode="json"),
            "unblocked_result": unblocked.model_dump(mode="json"),
        },
        "limitation": "Numerical model checks, not physical-world measurement validation",
    }
