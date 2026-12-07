"""Phase 5 development and new held-out trajectories on existing geometry."""

from wave_twin.discovery_scenarios import presets as previous
from wave_twin.dynamic_contracts import ReceiverMotion
from wave_twin.dynamic_scenes import dynamic_scene, make_scenario
from wave_twin.motion import validate_scenario
from wave_twin.research_scenarios import trajectory


def presets():
    old = {s.id: s for s in previous()}

    def rx(identity, points):
        return ReceiverMotion(id=identity, trajectory=trajectory(points))

    wall = dynamic_scene("dynamic-reflection")
    moving = [
        rx("rx-fast", [((32, -5, 2), 0), ((18, -5, 2), 4)]),
        rx("rx-stable", [((10, -5, 2), 0), ((10, -5, 2), 4)]),
        rx("rx-slow", [((28, -6, 2), 0), ((22, -6, 2), 4)]),
    ]
    multi = make_scenario(
        "p5-controlled-multi",
        "CONTROLLED | heterogeneous motion and finite boundary",
        wall,
        (14, -5, 2),
        moving,
        depth=1,
    )
    stable = multi.model_copy(deep=True)
    stable.id = "p5-controlled-stable"
    stable.name = "CONTROLLED | stationary supported links"
    for r in stable.receivers:
        point = r.trajectory.waypoints[0].position_m
        r.trajectory = trajectory([(point, 0), (point, 4)])
    alternating = multi.model_copy(deep=True)
    alternating.id = "p5-controlled-alternating"
    alternating.name = "CONTROLLED | alternating motion"
    alternating.receivers[0].trajectory = trajectory(
        [((32 if i % 2 == 0 else 18, -5, 2), i * 0.5) for i in range(9)]
    )
    urban = dynamic_scene("bengaluru-indiranagar-300")
    city = make_scenario(
        "p5-urban-multi",
        "Indiranagar | three receiver development routes",
        urban,
        (61.1, 73.9, 6),
        [
            rx("rx-stable", [((61.3, 67.9, 1.5), 0), ((61.3, 67.9, 1.5), 4)]),
            rx("rx-slow", [((61.5, 61.9, 1.5), 0), ((61.5, 67.9, 1.5), 4)]),
            rx("rx-fast", [((61.7, 55.9, 1.5), 0), ((61.7, 73, 1.5), 4)]),
        ],
        depth=1,
    )
    held = make_scenario(
        "p5-heldout-urban",
        "Indiranagar | NEW held-out trajectories, seed 19",
        urban,
        (61.7, 55.9, 6),
        [
            rx("rx-fast", [((61.2, 68, 1.5), 0), ((61.2, 60, 1.5), 4)]),
            rx("rx-stable", [((61.6, 64, 1.5), 0), ((61.6, 64, 1.5), 4)]),
            rx("rx-turn", [((61.4, 57, 1.5), 0), ((61.4, 72, 1.5), 2), ((61.4, 65, 1.5), 4)]),
        ],
        depth=1,
    )
    held.solver.seed = 19
    held_block = old["p3-los-obstruction"].model_copy(deep=True)
    held_block.id = "p5-heldout-obstruction"
    held_block.name = "CONTROLLED | held-out obstruction timing"
    held_block.solver.seed = 19
    v = held_block.vehicles[0]
    points = v.trajectory.waypoints
    v.trajectory = trajectory(
        [(points[0].position_m, 0), (points[-1].position_m, 3), (points[0].position_m, 4)]
    )
    result = [
        stable,
        old["p3-los-obstruction"],
        old["p4-reflection-entry"],
        multi,
        alternating,
        old["p3-urban-reflections"],
        city,
        held_block,
        held,
    ]
    for s in result:
        validate_scenario(dynamic_scene(s.scene_id), s)
    return result


def split(identity):
    return "held_out" if identity.startswith("p5-heldout-") else "development"
