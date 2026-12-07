"""Fixed small development fixtures and explicitly restricted urban evaluation cases."""

from wave_twin.dynamic_contracts import ReceiverMotion, Trajectory, Vehicle, Waypoint
from wave_twin.dynamic_scenes import demos as dynamic_demos
from wave_twin.dynamic_scenes import dynamic_scene, make_scenario
from wave_twin.motion import validate_scenario


def trajectory(points, *, speed=None):
    return Trajectory(
        waypoints=[
            Waypoint(position_m=point, time_s=None if speed is not None else time)
            for point, time in points
        ],
        speed_m_s=speed,
    )


def presets():
    free = dynamic_scene("dynamic-free-space")
    wall = dynamic_scene("dynamic-reflection")
    obstruction = dynamic_scene("dynamic-obstruction")
    still = ReceiverMotion(
        id="rx-01",
        kind="stationary",
        trajectory=Trajectory(waypoints=[Waypoint(position_m=(10, 0, 2))]),
    )
    stationary = make_scenario(
        "p3-stationary-free", "CONTROLLED | unchanged free space", free, (0, 0, 2), [still], depth=0
    )
    valid = make_scenario(
        "p3-planar-motion",
        "CONTROLLED | supported planar reflection",
        wall,
        (-8, -8, 2),
        [ReceiverMotion(id="rx-01", trajectory=trajectory([((3, -8, 3), 0), ((12, -8, 4), 4)]))],
        depth=1,
    )
    leave = make_scenario(
        "p3-finite-exit",
        "CONTROLLED | reflection leaves finite face",
        wall,
        (14, -5, 2),
        [ReceiverMotion(id="rx-01", trajectory=trajectory([((18, -5, 2), 0), ((32, -5, 2), 4)]))],
        depth=1,
    )
    vehicle = Vehicle(
        id="van-01",
        model="van",
        dimensions_m=(4.8, 2, 2.8),
        trajectory=trajectory([((0, -7, 0), 0), ((0, 7, 0), 4)]),
    )
    receiver = ReceiverMotion(
        id="rx-01",
        kind="stationary",
        trajectory=Trajectory(waypoints=[Waypoint(position_m=(10, 0, 1.5))]),
    )
    blocked = make_scenario(
        "p3-los-obstruction",
        "CONTROLLED | LOS blockage and restoration",
        obstruction,
        (-10, 0, 1.5),
        [receiver],
        [vehicle],
        depth=0,
    )
    departing = vehicle.model_copy(deep=True)
    departing.trajectory = trajectory([((0, 0, 0), 0), ((0, 10, 0), 4)])
    birth = make_scenario(
        "p3-los-birth",
        "CONTROLLED | initially absent LOS appears",
        obstruction,
        (-10, 0, 1.5),
        [receiver],
        [departing],
        depth=0,
    )
    cross = Vehicle(
        id="van-01",
        model="van",
        dimensions_m=(4.8, 1.9, 2.4),
        trajectory=trajectory([((-12, -4, 0), 0), ((4, -4, 0), 4)]),
    )
    reflected = make_scenario(
        "p3-reflection-blocker",
        "CONTROLLED | reflected segment obstruction",
        wall,
        (-8, -8, 1.5),
        [
            ReceiverMotion(
                id="rx-01",
                kind="stationary",
                trajectory=Trajectory(waypoints=[Waypoint(position_m=(8, -8, 1.5))]),
            )
        ],
        [cross],
        depth=1,
    )
    reflected.solver.los = False
    original = {s.id: s for s in dynamic_demos()}
    moving = original["free-space-motion"].model_copy(deep=True)
    moving.id, moving.name = "p3-moving-free", "CONTROLLED | two moving free-space receivers"
    moving.solver.max_depth = 0
    urban = original["urban-moving-receiver"].model_copy(deep=True)
    urban.id, urban.name = "p3-urban-los", "Indiranagar | LOS-only moving receiver"
    urban.description = (
        "Restricted-depth urban evaluation: same authoritative city, max_depth=0, LOS only."
    )
    urban.solver.max_depth = 0
    broad = original["urban-moving-receiver"].model_copy(deep=True)
    broad.id, broad.name = "p3-urban-reflections", "Indiranagar | reflection fallback evaluation"
    broad.description = (
        "Same city with max_depth=1; near-grazing paths can force full fallback. "
        "Retain this limitation."
    )
    broad.solver.max_depth = 1
    held = original["urban-mounted"].model_copy(deep=True)
    held.id, held.name = "p3-urban-heldout-los", "Indiranagar | held-out mounted LOS trajectory"
    held.description = (
        "Held-out motion/receiver configuration; same geography, LOS-only. "
        "No held-out-geography claim."
    )
    held.solver.max_depth = 0
    result = [stationary, moving, valid, leave, blocked, reflected, birth, urban, broad, held]
    for scenario in result:
        validate_scenario(dynamic_scene(scenario.scene_id), scenario)
    return result
