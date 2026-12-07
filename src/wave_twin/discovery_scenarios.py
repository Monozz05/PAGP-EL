"""Frozen Phase 4 controlled fixtures and near-link urban development/held-out motion."""

from wave_twin.dynamic_contracts import ReceiverMotion
from wave_twin.dynamic_scenes import dynamic_scene, make_scenario
from wave_twin.motion import validate_scenario
from wave_twin.research_scenarios import presets as phase3
from wave_twin.research_scenarios import trajectory


def presets():
    old = {s.id: s for s in phase3()}
    wall = dynamic_scene("dynamic-reflection")

    def receiver(points):
        return ReceiverMotion(id="rx-01", trajectory=trajectory(points))

    entry = make_scenario(
        "p4-reflection-entry",
        "CONTROLLED | reflection enters finite wall",
        wall,
        (14, -5, 2),
        [receiver([((32, -5, 2), 0), ((18, -5, 2), 4)])],
        depth=1,
    )
    turn = make_scenario(
        "p4-receiver-los-birth",
        "CONTROLLED | receiver emerges beyond wall",
        wall,
        (0, -5, 2),
        [receiver([((0, 5, 2), 0), ((50, 5, 2), 4)])],
        depth=0,
    )
    seam = make_scenario(
        "p4-seam",
        "CONTROLLED | reflection crosses triangulation seam",
        wall,
        (-5, -5, 7.5),
        [receiver([((3, -5, 7.5), 0), ((7, -5, 7.5), 4)])],
        depth=1,
    )
    restoration = old["p3-reflection-blocker"].model_copy(deep=True)
    restoration.id, restoration.name = (
        "p4-reflection-restoration",
        "CONTROLLED | reflected segment blocks and restores",
    )
    restoration.vehicles[0].trajectory = trajectory(
        [((-12, -4, 0), 0), ((-4, -4, 0), 2), ((-12, -4, 0), 4)]
    )
    urban = dynamic_scene("bengaluru-indiranagar-300")
    near = make_scenario(
        "p4-urban-near-reflections",
        "Indiranagar | near-link reflection development",
        urban,
        (61.1, 73.9, 6),
        [receiver([((61.3, 67.9, 1.5), 0), ((61.5, 61.9, 1.5), 4)])],
        depth=1,
    )
    held = make_scenario(
        "p4-urban-heldout-reflections",
        "Indiranagar | frozen held-out near-link motion",
        urban,
        (61.7, 55.9, 6),
        [receiver([((61.5, 61.9, 1.5), 0), ((61.3, 67.9, 1.5), 4)])],
        depth=1,
    )
    result = [
        turn,
        old["p3-los-birth"],
        old["p3-los-obstruction"],
        entry,
        restoration,
        seam,
        old["p3-moving-free"],
        old["p3-urban-los"],
        old["p3-urban-reflections"],
        near,
        held,
    ]
    for s in result:
        validate_scenario(dynamic_scene(s.scene_id), s)
    return result
