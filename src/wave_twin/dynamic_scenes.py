"""Cached urban road routes and explicitly segregated analytical scenes."""

import math
from functools import lru_cache

from shapely.geometry import LineString
from shapely.ops import substring, unary_union

from wave_twin.contracts import EntityState, Provenance, SceneManifest
from wave_twin.dynamic_contracts import (
    ClockConfig,
    DynamicScene,
    ReceiverMotion,
    Route,
    Scenario,
    Trajectory,
    Vehicle,
    Waypoint,
)
from wave_twin.motion import building_polygons, state_at, validate_scenario
from wave_twin.scene_import import load_scene
from wave_twin.static_validation import reflector_fixture
from wave_twin.storage import content_hash
from wave_twin.urban_contracts import SceneStatistics, StaticConfig

URBAN_ID = "bengaluru-indiranagar-300"


def road_network(urban):
    roads = [
        o
        for o in urban.objects
        if o.category == "road"
        and o.tags.get("highway") not in ("footway", "path", "steps", "pedestrian")
    ]
    lines = [LineString([p[:2] for p in o.rings_m[0]]) for o in roads]
    split = unary_union(lines)
    nodes, edges = {}, []
    for segment in split.geoms:
        ends = []
        for p in (segment.coords[0], segment.coords[-1]):
            key = f"n{round(p[0], 3)}_{round(p[1], 3)}"
            nodes[key] = (p[0], p[1], 0)
            ends.append(key)
        edges.append(tuple(ends))
    buildings = unary_union([p for p, _ in building_polygons(urban)])
    routes = []
    # Source direction is retained, not interpreted as an inferred traffic law.
    for road, line in sorted(
        zip(roads, lines, strict=True), key=lambda pair: pair[1].length, reverse=True
    ):
        if line.length < 45:
            continue
        trimmed = substring(line, 9, line.length - 9)
        if trimmed.buffer(2.7).intersects(buildings):
            continue
        routes.append(
            Route(
                id=road.id,
                name=road.tags.get("name", "Local road") + " · " + road.id.split("-")[1],
                source_ids=[road.id],
                points_m=[(x, y, 0) for x, y in trimmed.coords],
                length_m=trimmed.length,
                lane_offset_m=0,
                assumption=(
                    "OSM source direction, centerline motion, no lane/traffic-law "
                    "claim; instant piecewise-linear heading changes"
                ),
            )
        )
    if urban.scene.id == "bengaluru-indiranagar-1200":
        # Join actual noded centerlines, never invent links across nearby streets.
        junctions = {}
        for segment in split.geoms:
            if segment.length < 12:
                continue
            for reverse in (False, True):
                oriented = LineString(list(segment.coords)[::-1] if reverse else segment.coords)
                key = tuple(oriented.coords[0])
                junctions.setdefault(key, []).append(oriented)
        for point, arms in sorted(junctions.items()):
            if len(arms) < 2:
                continue
            for a in arms:
                for b in arms:
                    if a is b:
                        continue
                    pa, pb = a.interpolate(10), b.interpolate(10)
                    va, vb = (pa.x - point[0], pa.y - point[1]), (pb.x - point[0], pb.y - point[1])
                    cosine = sum(x * y for x, y in zip(va, vb, strict=True)) / (
                        math.hypot(*va) * math.hypot(*vb)
                    )
                    if abs(cosine) > 0.65:
                        continue
                    left = list(substring(a, 0, 10).coords)[::-1]
                    right = list(substring(b, 0, 10).coords)[1:]
                    joined = LineString([*left, *right])
                    if joined.buffer(2.7).intersects(buildings):
                        continue
                    source = [
                        r.id
                        for r, line in zip(roads, lines, strict=True)
                        if line.distance(joined.interpolate(2)) < 0.02
                        or line.distance(joined.interpolate(joined.length - 2)) < 0.02
                    ]
                    routes.append(
                        Route(
                            id=f"junction-{len(routes)}",
                            name="Inferred intersection turn",
                            source_ids=source,
                            points_m=[(x, y, 0) for x, y in joined.coords],
                            length_m=joined.length,
                            lane_offset_m=0,
                            assumption="Two acquired road arms; conservative swept disk; "
                            "instant heading change, not calibrated traffic",
                        )
                    )
                    break
                else:
                    continue
                break
            if sum(r.id.startswith("junction-") for r in routes) >= 12:
                break
    return routes, nodes, edges


@lru_cache(maxsize=4)
def dynamic_scene(identity):
    if identity in (URBAN_ID, "bengaluru-indiranagar-1200"):
        urban = load_scene(identity)
        routes, nodes, edges = road_network(urban)
        return DynamicScene(
            scene=urban.scene,
            scene_sha256=urban.scene_sha256,
            extent_m=urban.extent_m,
            objects=urban.objects,
            statistics=urban.statistics,
            routes=routes,
            route_nodes=nodes,
            route_edges=edges,
            attribution=urban.attribution,
        )
    if identity not in ("dynamic-free-space", "dynamic-obstruction", "dynamic-reflection"):
        raise ValueError("Unknown dynamic scene")
    if identity == "dynamic-reflection":
        manifest, _ = reflector_fixture()
        manifest = manifest.model_copy(
            update={"id": identity, "name": "CONTROLLED · finite planar reflection"}
        )
    else:
        manifest = SceneManifest(
            id=identity,
            name="CONTROLLED · " + identity.removeprefix("dynamic-"),
            kind="compatibility_fixture",
            origin=None,
            materials=[],
            meshes=[],
            provenance=Provenance(
                source="Analytical controlled fixture",
                license="Project authored",
                description=(
                    "No urban ground or hidden geometry; infinite free space except "
                    "explicitly configured obstacle"
                ),
                height_method="not_applicable",
            ),
        )
    return DynamicScene(
        scene=manifest,
        scene_sha256=content_hash(manifest),
        extent_m=(-80, -50, 90, 50),
        objects=[],
        statistics=SceneStatistics(
            buildings=0,
            roads=0,
            electromagnetic_triangles=sum(len(m.triangles) for m in manifest.meshes),
            visual_triangles=0,
            vertices=sum(len(m.vertices_m) for m in manifest.meshes),
            dimensions_m=(170, 100, 15),
            tagged_heights=0,
            levels_heights=0,
            default_heights=0,
        ),
        routes=[],
        route_nodes={},
        route_edges=[],
        attribution="Artificial analytical validation fixture · not Bengaluru geography",
    )


def trajectory(points, speed=None, times=None, route_id=None):
    return Trajectory(
        waypoints=[
            Waypoint(position_m=tuple(p), time_s=None if times is None else times[i])
            for i, p in enumerate(points)
        ],
        speed_m_s=speed,
        route_id=route_id,
    )


def make_scenario(
    identity, name, scene, tx, receivers, vehicles=None, duration=4, step=0.25, depth=2
):
    base = StaticConfig(
        scene_id=scene.scene.id,
        max_depth=depth,
        samples_per_src=50000,
        entities=[
            EntityState(id="tx-01", kind="transmitter", position_m=tx),
            *[
                EntityState(id=r.id, kind="receiver", position_m=(20 + i, 1, 2))
                for i, r in enumerate(receivers)
            ],
        ],
    )
    scenario = Scenario(
        id=identity,
        name=name,
        description=(
            "Short deterministic full-recomputation demonstration; not a large research study"
        ),
        scene_id=scene.scene.id,
        scene_sha256=scene.scene_sha256,
        purpose="research" if scene.scene.kind == "urban" else "compatibility_fixture",
        clock=ClockConfig(duration_s=duration, step_s=step),
        solver=base,
        receivers=receivers,
        vehicles=vehicles or [],
    )
    initial, _ = state_at(scenario, 0)
    scenario.solver = StaticConfig.model_validate({**base.model_dump(), "entities": initial})
    return validate_scenario(scene, scenario)


def route_portion(route, start, distance, height=0, reverse=False, lateral=0):
    line = LineString([p[:2] for p in route.points_m])
    part = substring(line, start, min(start + distance, line.length))
    if lateral:
        part = part.offset_curve(lateral, join_style=2)
    points = [(x, y, height) for x, y in part.coords]
    return list(reversed(points)) if reverse else points


@lru_cache(maxsize=1)
def demos():
    free, obstacle, reflection = [
        dynamic_scene(i)
        for i in ("dynamic-free-space", "dynamic-obstruction", "dynamic-reflection")
    ]
    result = []
    result.append(
        make_scenario(
            "free-space-motion",
            "Controlled · moving receivers",
            free,
            (0, 0, 2),
            [
                ReceiverMotion(
                    id="rx-01", trajectory=trajectory([(10, 0, 2), (30, 0, 2)], speed=5)
                ),
                ReceiverMotion(
                    id="rx-02", trajectory=trajectory([(0, 12, 2), (12, 12, 2)], speed=3)
                ),
            ],
            depth=0,
        )
    )
    blocker = Vehicle(
        id="vehicle-01",
        model="van",
        dimensions_m=(4.8, 2, 2.8),
        trajectory=trajectory([(0, -8, 0), (0, 8, 0)], speed=4),
    )
    result.append(
        make_scenario(
            "controlled-obstruction",
            "Controlled · LOS blocked and restored",
            obstacle,
            (-12, 0, 1.5),
            [ReceiverMotion(id="rx-01", kind="stationary", trajectory=trajectory([(12, 0, 1.5)]))],
            [blocker],
            depth=1,
        )
    )
    result.append(
        make_scenario(
            "controlled-reflection",
            "Controlled · finite reflection boundary",
            reflection,
            (-5, -5, 2),
            [
                ReceiverMotion(
                    id="rx-01", trajectory=trajectory([(5, -5, 2), (65, -5, 2)], speed=15)
                )
            ],
            depth=1,
        )
    )
    urban = dynamic_scene(URBAN_ID)
    if len(urban.routes) < 2:
        raise ValueError("Need at least two collision-free urban routes")
    primary = next(r for r in urban.routes if r.id == "road-27227507-0")
    other = next(r for r in urban.routes if r.id == "road-543470383-0")
    car = Vehicle(
        id="car-01",
        color="#30b3c4",
        trajectory=trajectory(route_portion(primary, 55, 80), speed=8, route_id=primary.id),
    )
    van = Vehicle(
        id="van-01",
        model="van",
        dimensions_m=(4.8, 1.9, 2.4),
        color="#de9958",
        trajectory=trajectory(route_portion(other, 55, 80), speed=7, route_id=other.id),
    )
    bus = Vehicle(
        id="bus-01",
        model="bus",
        dimensions_m=(8, 2.2, 3.2),
        color="#b3b8d1",
        trajectory=trajectory(route_portion(primary, 125, 70), speed=6, route_id=primary.id),
    )
    defaults = load_scene(URBAN_ID).defaults
    tx = defaults.entities[0].position_m
    stationary = ReceiverMotion(
        id="rx-01", kind="stationary", trajectory=trajectory([defaults.entities[1].position_m])
    )
    pedestrian = ReceiverMotion(
        id="rx-01",
        kind="pedestrian",
        trajectory=trajectory(route_portion(primary, 85, 18, height=1.5, lateral=-3.9), speed=1.5),
    )
    mounted = ReceiverMotion(
        id="rx-01", kind="mounted", parent_vehicle_id="car-01", local_offset_m=(0, 0, 1.8)
    )
    result.append(
        make_scenario(
            "urban-traffic", "Indiranagar · urban traffic", urban, tx, [stationary], [car, van, bus]
        )
    )
    result.append(
        make_scenario(
            "urban-moving-receiver", "Indiranagar · walking receiver", urban, tx, [pedestrian]
        )
    )
    result.append(
        make_scenario("urban-mounted", "Indiranagar · roof antenna", urban, tx, [mounted], [car])
    )
    result.append(
        make_scenario(
            "urban-multiple",
            "Indiranagar · multiple entities",
            urban,
            tx,
            [
                mounted,
                pedestrian.model_copy(update={"id": "rx-02"}),
                ReceiverMotion(
                    id="rx-03",
                    kind="mounted",
                    parent_vehicle_id="van-01",
                    local_offset_m=(0, 0, 2.7),
                ),
            ],
            [car, van, bus],
        )
    )
    # Cross-street link at the middle of a real road; blocker moves along the road.
    line = LineString([p[:2] for p in primary.points_m])
    center = line.interpolate(100)
    ahead = line.interpolate(101)
    yaw = math.atan2(ahead.y - center.y, ahead.x - center.x)
    normal = (-math.sin(yaw), math.cos(yaw))
    a = (center.x + normal[0] * 4, center.y + normal[1] * 4, 1.5)
    b = (center.x - normal[0] * 4, center.y - normal[1] * 4, 1.5)
    crossing = Vehicle(
        id="van-01",
        model="van",
        dimensions_m=(4.8, 1.9, 2.4),
        trajectory=trajectory(route_portion(primary, 92, 16), speed=4, route_id=primary.id),
    )
    result.append(
        make_scenario(
            "urban-obstruction",
            "Indiranagar · vehicle obstruction",
            urban,
            a,
            [ReceiverMotion(id="rx-01", kind="stationary", trajectory=trajectory([b]))],
            [crossing],
        )
    )
    return result
