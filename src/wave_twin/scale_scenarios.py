"""Bounded deterministic urban populations; no calibrated traffic claim."""

from wave_twin.dynamic_contracts import ReceiverMotion, Vehicle
from wave_twin.dynamic_scenes import (
    dynamic_scene,
    make_scenario,
    route_portion,
    trajectory,
)
from wave_twin.scene_import import load_scene

B1 = "bengaluru-indiranagar-300"
B2 = "bengaluru-indiranagar-1200"


def workload(scene_id=B2, receivers=16, vehicles=8, duration=2, step=0.5):
    if not 1 <= receivers <= 64 or not 0 <= vehicles <= 16:
        raise ValueError("Pilot capacity: 1-64 receivers and 0-16 vehicles")
    scene = dynamic_scene(scene_id)
    routes = [r for r in scene.routes if r.length_m >= 40]
    if not routes:
        raise ValueError("No supported collision-screened routes")
    tx = load_scene(scene_id).defaults.entities[0].position_m
    motions = []
    for i in range(receivers):
        route = routes[i % len(routes)]
        # Different initial stations remain unique when a route is reused.
        start = 5 + (i // len(routes)) * 3
        points = route_portion(route, start, min(12, route.length_m - start - 2), height=1.5)
        motions.append(
            ReceiverMotion(
                id=f"rx-{i:03d}",
                kind="pedestrian",
                trajectory=trajectory(points, speed=1, route_id=route.id),
            )
        )
    selected = []
    # Place cars well ahead of walking receivers, screen every proposed full route
    # and every authoritative pose using the existing conservative validator.
    for i, route in enumerate(routes):
        if len(selected) >= vehicles:
            break
        start = min(25, route.length_m - 12)
        car = Vehicle(
            id=f"car-{i:03d}",
            trajectory=trajectory(route_portion(route, start, 10), speed=2, route_id=route.id),
        )
        try:
            make_scenario(
                "screen",
                "Route screening",
                scene,
                tx,
                motions,
                [*selected, car],
                duration=duration,
                step=step,
                depth=1,
            )
        except ValueError:
            continue
        selected.append(car)
    if len(selected) != vehicles:
        raise ValueError(f"Only {len(selected)} noncolliding vehicle routes fit this request")
    name = f"p8-{'b2' if scene_id == B2 else 'b1'}-r{receivers}-v{vehicles}"
    return make_scenario(
        name, name.upper(), scene, tx, motions, selected, duration=duration, step=step, depth=1
    )
