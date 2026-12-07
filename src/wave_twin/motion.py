"""Deterministic CPU motion; no browser clocks and no GPU imports."""

import math

import numpy as np
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon, box

from wave_twin.contracts import EntityState, Mesh, Provenance
from wave_twin.meshing import triangulate


def trajectory_times(trajectory):
    points = trajectory.waypoints
    if len(points) == 1:
        return [0.0]
    if points[0].time_s is not None:
        return [p.time_s for p in points]
    times = [0.0]
    for a, b in zip(points[:-1], points[1:], strict=True):
        times.append(times[-1] + math.dist(a.position_m, b.position_m) / trajectory.speed_m_s)
    return times


def sample(trajectory, time_s):
    if not math.isfinite(time_s) or time_s < 0:
        raise ValueError("Simulation time must be finite and nonnegative")
    times = trajectory_times(trajectory)
    points = [np.asarray(w.position_m, dtype=float) for w in trajectory.waypoints]
    if len(points) == 1:
        return tuple(points[0]), trajectory.stationary_heading_rad
    t = time_s % times[-1] if trajectory.end == "loop" else min(time_s, times[-1])
    i = min(int(np.searchsorted(times, t, side="right")) - 1, len(points) - 2)
    fraction = (t - times[i]) / (times[i + 1] - times[i])
    position = points[i] + fraction * (points[i + 1] - points[i])
    # Heading uses outgoing segment; waits hold preceding heading, or next at start.
    direction = points[i + 1] - points[i]
    if np.linalg.norm(direction[:2]) < 1e-10:
        for j in [*range(i - 1, -1, -1), *range(i + 1, len(points) - 1)]:
            direction = points[j + 1] - points[j]
            if np.linalg.norm(direction[:2]) >= 1e-10:
                break
    yaw = (
        math.atan2(direction[1], direction[0])
        if np.linalg.norm(direction[:2]) >= 1e-10
        else trajectory.stationary_heading_rad
    )
    return tuple(float(x) for x in position), yaw


def rotate(offset, yaw):
    x, y, z = offset
    c, s = math.cos(yaw), math.sin(yaw)
    return np.array([c * x - s * y, s * x + c * y, z])


def state_at(scenario, index):
    if not 0 <= index < scenario.clock.frame_count:
        raise ValueError("Frame index outside configured clock")
    t = index * scenario.clock.step_s
    vehicles = []
    for v in scenario.vehicles:
        p, yaw = sample(v.trajectory, t)
        vehicles.append(
            EntityState(id=v.id, kind="vehicle", position_m=p, orientation_rad=(yaw, 0, 0))
        )
    entities = [e for e in scenario.solver.entities if e.kind == "transmitter"]
    for r in scenario.receivers:
        if r.kind == "mounted":
            parent = next(v for v in vehicles if v.id == r.parent_vehicle_id)
            p = np.asarray(parent.position_m) + rotate(r.local_offset_m, parent.orientation_rad[0])
        else:
            p, _ = sample(r.trajectory, t)
        # Antenna orientation remains global V, yaw-invariant isotropic, no Doppler.
        entities.append(EntityState(id=r.id, kind="receiver", position_m=tuple(p)))
    return entities, vehicles


def vehicle_mesh(vehicle, pose=None):
    length, w, h = vehicle.dimensions_m
    vertices, triangles = triangulate(box(-length / 2, -w / 2, length / 2, w / 2), 0, h)
    if pose is not None:
        vertices = [tuple(rotate(v, pose.orientation_rad[0]) + pose.position_m) for v in vertices]
    return Mesh(
        id=vehicle.id,
        material_id="vehicle-metal",
        role="electromagnetic",
        vertices_m=vertices,
        triangles=triangles,
        provenance=Provenance(
            source="WAVE TWIN procedural RF cuboid",
            license="Project authored",
            description=(
                "Closed homogeneous ITU metal cuboid; wheels, glazing, cabin detail are visual only"
            ),
            height_method="estimated",
        ),
    )


def point_in_vehicle(point, vehicle, pose, margin=0.02):
    p = rotate(np.asarray(point) - pose.position_m, -pose.orientation_rad[0])
    length, w, h = vehicle.dimensions_m
    return (
        abs(p[0]) <= length / 2 + margin
        and abs(p[1]) <= w / 2 + margin
        and -margin <= p[2] <= h + margin
    )


def segment_hits_vehicle(a, b, vehicle, pose):
    a = rotate(np.asarray(a) - pose.position_m, -pose.orientation_rad[0])
    b = rotate(np.asarray(b) - pose.position_m, -pose.orientation_rad[0])
    length, w, h = vehicle.dimensions_m
    lower, upper = np.array([-length / 2, -w / 2, 0]), np.array([length / 2, w / 2, h])
    t0, t1 = 0.0, 1.0
    for j in range(3):
        d = b[j] - a[j]
        if abs(d) < 1e-12:
            if not lower[j] <= a[j] <= upper[j]:
                return False
        else:
            lo, hi = sorted([(lower[j] - a[j]) / d, (upper[j] - a[j]) / d])
            t0, t1 = max(t0, lo), min(t1, hi)
            if t0 > t1:
                return False
    return t1 > 1e-8 and t0 < 1 - 1e-8


def building_polygons(scene):
    return [
        (
            Polygon([p[:2] for p in o.rings_m[0]], [[p[:2] for p in r] for r in o.rings_m[1:]]),
            o.height_m or 0,
        )
        for o in scene.objects
        if o.category == "building"
    ]


def validate_scenario(scene, scenario):
    if scenario.scene_id != scene.scene.id or scenario.scene_sha256 != scene.scene_sha256:
        raise ValueError("Scenario references changed or foreign geometry")
    expected = "research" if scene.scene.kind == "urban" else "compatibility_fixture"
    if scenario.purpose != expected:
        raise ValueError("Scenario must preserve test fixture/research distinction")
    from wave_twin.urban_contracts import StaticConfig

    initial, _ = state_at(scenario, 0)
    scenario.solver = StaticConfig.model_validate(
        {**scenario.solver.model_dump(), "entities": initial}
    )
    domain = box(*scene.extent_m)
    buildings = building_polygons(scene)
    buffered = [p.buffer(0.02) for p, _ in buildings]
    spatial = STRtree(buffered)
    road_area = None
    if scene.scene.kind == "urban" and scenario.vehicles:
        from shapely.ops import unary_union

        road_area = unary_union(
            [
                LineString([p[:2] for p in o.rings_m[0]]).buffer((o.width_m or 3) / 2)
                for o in scene.objects
                if o.category == "road"
                and o.tags.get("highway") not in ("footway", "path", "steps", "pedestrian")
            ]
        ).buffer(0.15)
    # Whole-route swept disks conservatively bound every yaw, including instantaneous turns.
    for v in scenario.vehicles:
        points = [w.position_m[:2] for w in v.trajectory.waypoints]
        centerline = LineString(points) if len(points) > 1 else Point(points[0])
        envelope = centerline.buffer(math.hypot(*v.dimensions_m[:2]) / 2 + 0.05)
        if not domain.covers(envelope) or any(envelope.intersects(p) for p, _ in buildings):
            raise ValueError(f"Vehicle {v.id} swept route intersects buildings or scene boundary")
        if road_area is not None:
            if not road_area.covers(centerline.buffer(v.dimensions_m[1] / 2)):
                raise ValueError(f"Vehicle {v.id} route leaves inferred drivable road surfaces")
    for r in scenario.receivers:
        if r.trajectory:
            for a, b in zip(r.trajectory.waypoints[:-1], r.trajectory.waypoints[1:], strict=True):
                segment = LineString([a.position_m[:2], b.position_m[:2]])
                if any(
                    min(a.position_m[2], b.position_m[2]) <= h + 0.05 and segment.intersects(p)
                    for p, h in buildings
                ):
                    raise ValueError(f"Receiver {r.id} route intersects a building")
    for i in range(scenario.clock.frame_count):
        entities, poses = state_at(scenario, i)
        for e in entities:
            x, y, z = e.position_m
            if not domain.covers(Point(x, y)) or not 0.2 <= z <= 100:
                raise ValueError(f"{e.id} leaves supported scene bounds at frame {i}")
            point = Point(x, y)
            if any(
                z <= buildings[j][1] + 0.05 and buffered[j].covers(point)
                for j in spatial.query(point)
            ):
                raise ValueError(f"{e.id} is inside building at frame {i}")
            for v, pose in zip(scenario.vehicles, poses, strict=True):
                if point_in_vehicle(e.position_m, v, pose):
                    raise ValueError(f"{e.id} is inside RF vehicle {v.id} at frame {i}")
        if len({e.position_m for e in entities}) != len(entities):
            raise ValueError("Radio endpoints coincide")
        # No unmodeled interpenetrating traffic at authoritative states.
        polys = []
        for v, pose in zip(scenario.vehicles, poses, strict=True):
            length, width, _ = v.dimensions_m
            poly = Polygon(
                [
                    (rotate((x, y, 0), pose.orientation_rad[0]) + pose.position_m)[:2]
                    for x, y in [
                        (-length / 2, -width / 2),
                        (length / 2, -width / 2),
                        (length / 2, width / 2),
                        (-length / 2, width / 2),
                    ]
                ]
            )
            if any(poly.intersection(other).area > 0.01 for other in polys):
                raise ValueError(f"Vehicle collision at frame {i}")
            polys.append(poly)
    return scenario
