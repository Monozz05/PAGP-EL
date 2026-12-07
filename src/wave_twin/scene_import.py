"""Deterministic offline OSM → canonical urban geometry. No renderer or GPU imports."""

import hashlib
import json
import re

import numpy as np
from shapely import make_valid, union_all
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polygonize

from wave_twin.contracts import EntityState, Material, Mesh, Origin, Provenance, SceneManifest
from wave_twin.geodesy import to_enu
from wave_twin.meshing import triangulate
from wave_twin.paths import PROJECT_ROOT
from wave_twin.storage import atomic_json, content_hash
from wave_twin.urban_contracts import ObjectInfo, SceneStatistics, StaticConfig, UrbanScene

DATA = PROJECT_ROOT / "data"
SCENE_ID = "bengaluru-indiranagar-300"


def number(value):
    """OSM metres or feet; reject ambiguous ranges/multiple values rather than guess."""
    match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(m|metres|meters|ft|')?\s*", value or "")
    if match is None:
        return None
    return float(match[1]) * (0.3048 if match[2] in ("ft", "'") else 1)


def building_height(tags):
    height = number(tags.get("height"))
    if height is not None and 2 <= height <= 100:
        return height, "OSM height tag; contributor value, not independently surveyed"
    levels = number(tags.get("building:levels"))
    if levels is not None and 1 <= levels <= 30:
        return levels * 3.2, "estimated: OSM building:levels × 3.2 m per storey"
    floors = {
        "apartments": 4,
        "commercial": 4,
        "retail": 3,
        "office": 4,
        "house": 2,
        "detached": 2,
        "garage": 1,
        "garages": 1,
        "industrial": 2,
        "warehouse": 2,
    }.get(tags.get("building"), 3)
    return floors * 3.2, f"estimated: building class default {floors} storeys × 3.2 m"


def road_width(tags):
    width = number(tags.get("width"))
    if width is not None and 1 <= width <= 50:
        return width, "OSM width tag; contributor value"
    lanes = number(tags.get("lanes"))
    if lanes is not None and 1 <= lanes <= 8:
        return lanes * 3.2, "estimated: lanes × 3.2 m"
    width = {
        "primary": 15,
        "secondary": 11,
        "tertiary": 8,
        "residential": 6,
        "living_street": 5,
        "service": 4,
        "footway": 1.8,
        "path": 1.5,
        "pedestrian": 4,
        "steps": 1.5,
    }.get(tags.get("highway"), 6)
    return width, "estimated: highway class default"


def polygon_parts(geometry):
    if isinstance(geometry, Polygon):
        return [geometry]
    return [p for part in getattr(geometry, "geoms", []) for p in polygon_parts(part)]


def projected(geometry, origin):
    if not geometry or any(p is None for p in geometry):
        raise ValueError("missing referenced node geometry")
    return [tuple(np.round(to_enu(p["lat"], p["lon"], 0, origin)[:2], 6)) for p in geometry]


def footprint(element, origin):
    if element["type"] == "way":
        coords = projected(element.get("geometry"), origin)
        if len(coords) < 4 or coords[0] != coords[-1]:
            raise ValueError("building way is not a closed polygon")
        return Polygon(coords)
    if element["type"] != "relation" or element["tags"].get("type") != "multipolygon":
        raise ValueError("unsupported building representation")
    outer, inner = [], []
    for member in element["members"]:
        if member["type"] != "way" or member["role"] not in ("outer", "inner", ""):
            raise ValueError("unsupported multipolygon member")
        target = inner if member["role"] == "inner" else outer
        target.append(LineString(projected(member.get("geometry"), origin)))
    shells, holes = list(polygonize(outer)), list(polygonize(inner))
    if not shells or sum(p.length for p in shells) + 1e-5 < sum(line.length for line in outer):
        raise ValueError("incomplete outer rings")
    if inner and (
        not holes or sum(p.length for p in holes) + 1e-5 < sum(line.length for line in inner)
    ):
        raise ValueError("incomplete inner rings")
    return union_all(shells).difference(union_all(holes))


def build_scene(region="indiranagar", data_root=DATA):
    raw = data_root / "raw" / region
    source = raw / "osm.json"
    metadata = json.loads((raw / "acquisition.json").read_text("utf-8"))
    if hashlib.sha256(source.read_bytes()).hexdigest() != metadata["sha256"]:
        raise ValueError("Cached OSM checksum does not match acquisition manifest")
    if "raw_file" in metadata:
        raw_hash = hashlib.sha256((raw / metadata["raw_file"]).read_bytes()).hexdigest()
        if raw_hash != metadata["raw_sha256"]:
            raise ValueError("Original OSM download checksum mismatch")
    elements = json.loads(source.read_text("utf-8"))["elements"]
    origin = metadata["origin"]
    expanded = region == "indiranagar-b2"
    half = 600 if expanded else 150
    domain = box(-half, -half, half, half)
    diagnostics, meshes, objects, polygons = [], [], [], []
    materials = [
        Material(id="concrete", name="Concrete · ITU", radio_model="concrete", color="#b7c4c5"),
        Material(id="brick", name="Brick · ITU", radio_model="brick", color="#bba395"),
        Material(
            id="ground",
            name="Ground · ITU very dry ground",
            radio_model="very_dry_ground",
            color="#465657",
        ),
        Material(
            id="asphalt-visual", name="Asphalt · visual only", radio_model=None, color="#29373e"
        ),
        Material(
            id="pavement-visual", name="Paving · visual only", radio_model=None, color="#7b8988"
        ),
    ]
    provenance = Provenance(
        source="OpenStreetMap contributors",
        license="ODbL-1.0",
        description=(
            "Cached OSM footprints in local ENU; flat terrain and estimated extrusion heights"
        ),
        height_method="estimated",
    )
    relation_members = {
        m["ref"]
        for e in elements
        if "building" in e.get("tags", {}) and e["type"] == "relation"
        for m in e.get("members", [])
        if m["type"] == "way"
    }
    seen_polygons = set()
    for element in sorted(elements, key=lambda e: (e["type"], e["id"])):
        tags = element.get("tags", {})
        if "building" not in tags or tags["building"] == "no":
            continue
        source_id = f"{element['type']}/{element['id']}"
        if element["type"] == "way" and element["id"] in relation_members:
            diagnostics.append(source_id + ": represented through its building relation")
            continue
        try:
            poly = footprint(element, origin)
            if not poly.is_valid:
                poly = make_valid(poly)
                diagnostics.append(source_id + ": invalid polygon repaired with GEOS make_valid")
            parts = polygon_parts(poly)
            if not parts:
                raise ValueError("no polygon after repair")
            height, height_method = building_height(tags)
            bottom = number(tags.get("min_height")) or 0
            if bottom >= height:
                raise ValueError("min_height is not below top height")
            for index, part in enumerate(sorted(parts, key=lambda p: p.bounds)):
                if part.intersection(domain).area < 1 or part.area < 1:
                    diagnostics.append(source_id + f" part {index}: outside domain or area < 1 m²")
                    continue
                if not box(
                    -half - 200 if expanded else -220,
                    -half - 200 if expanded else -220,
                    half + 200 if expanded else 220,
                    half + 200 if expanded else 220,
                ).covers(part):
                    raise ValueError(
                        "oversize boundary building; unsupported in this bounded scene"
                    )
                key = part.normalize().wkb
                if key in seen_polygons:
                    diagnostics.append(source_id + ": duplicate footprint skipped")
                    continue
                seen_polygons.add(key)
                object_id = f"osm-{element['type']}-{element['id']}-{index}"
                material_id = "brick" if tags.get("building:material") == "brick" else "concrete"
                vertices, triangles = triangulate(part, bottom, height)
                mesh_provenance = provenance.model_copy(
                    update={"description": source_id + "; " + height_method}
                )
                meshes.append(
                    Mesh(
                        id=object_id,
                        material_id=material_id,
                        role="electromagnetic",
                        vertices_m=vertices,
                        triangles=triangles,
                        provenance=mesh_provenance,
                    )
                )
                objects.append(
                    ObjectInfo(
                        id=object_id,
                        name=tags.get("name", f"Building {element['id']}"),
                        category="building",
                        mesh_ids=[object_id],
                        osm_id=source_id,
                        tags=tags,
                        center_m=(part.centroid.x, part.centroid.y, (height + bottom) / 2),
                        height_m=height,
                        height_method=height_method,
                        width_m=None,
                        width_method=None,
                        rings_m=[
                            [(x, y, bottom) for x, y in ring.coords]
                            for ring in [part.exterior, *part.interiors]
                        ],
                        material_assumption="ITU "
                        + material_id
                        + "; homogeneous facade and roof; no measured RF properties",
                    )
                )
                polygons.append(part)
        except (ValueError, KeyError) as exc:
            diagnostics.append(source_id + ": skipped: " + str(exc))
    if not polygons:
        raise ValueError("No usable buildings in acquired region")
    bounds = union_all([domain, *polygons]).bounds
    extent = tuple(
        float(np.floor(v) - 2 if i < 2 else np.ceil(v) + 2) for i, v in enumerate(bounds)
    )
    ground = box(*extent)
    road_surfaces, road_lines = [], []
    for element in sorted(elements, key=lambda e: (e["type"], e["id"])):
        tags = element.get("tags", {})
        if "highway" not in tags or element["type"] != "way":
            continue
        source_id = f"way/{element['id']}"
        if (
            tags["highway"] in ("proposed", "construction")
            or tags.get("area") == "yes"
            or tags.get("bridge") == "yes"
            or tags.get("tunnel") == "yes"
        ):
            diagnostics.append(source_id + ": non-ground, proposed or area highway excluded")
            continue
        try:
            line = LineString(projected(element.get("geometry"), origin)).intersection(ground)
            if line.is_empty or line.length < 1:
                continue
            if line.geom_type == "LineString":
                lines = [line]
            else:
                lines = [p for p in line.geoms if p.geom_type == "LineString" and p.length >= 1]
            width, method = road_width(tags)
            for index, line in enumerate(lines):
                object_id = f"road-{element['id']}-{index}"
                surface = line.buffer(width / 2, cap_style="flat", join_style="mitre").intersection(
                    ground
                )
                road_surfaces.append(surface)
                road_lines.append(line)
                objects.append(
                    ObjectInfo(
                        id=object_id,
                        name=tags.get("name", tags["highway"].title()),
                        category="road",
                        mesh_ids=[],
                        osm_id=source_id,
                        tags=tags,
                        center_m=(*line.interpolate(0.5, normalized=True).coords[0], 0.03),
                        height_m=None,
                        height_method=None,
                        width_m=width,
                        width_method=method,
                        rings_m=[[(x, y, 0.035) for x, y in line.coords]],
                        material_assumption=(
                            "Visual asphalt surface over "
                            "authoritative ground; width estimated unless tagged"
                        ),
                    )
                )
        except (ValueError, KeyError) as exc:
            diagnostics.append(source_id + ": skipped road: " + str(exc))
    occupied = union_all(polygons)
    roads = union_all(road_surfaces).difference(occupied).intersection(ground)
    pavements = (
        roads.buffer(1.5, join_style="mitre")
        .difference(roads)
        .difference(occupied)
        .intersection(ground)
    )

    def surface_meshes(geometry, prefix, material_id, z, role):
        ids = []
        for i, polygon in enumerate(sorted(polygon_parts(geometry), key=lambda p: p.bounds)):
            if polygon.area < 0.05:
                continue
            # Snap numerical slivers at buffered intersections to 1 mm, documented visual only.
            if role == "visual_only":
                from shapely import set_precision

                polygon = set_precision(polygon, 0.001)
            for j, part in enumerate(polygon_parts(polygon)):
                if part.area < 0.05:
                    continue
                vertices, triangles = triangulate(part, z)
                identity = f"{prefix}-{i}-{j}"
                meshes.append(
                    Mesh(
                        id=identity,
                        material_id=material_id,
                        role=role,
                        vertices_m=vertices,
                        triangles=triangles,
                        provenance=provenance.model_copy(
                            update={
                                "description": "Flat ground model"
                                if role == "electromagnetic"
                                else "Estimated visual surface; not an independent RF interface",
                                "height_method": "estimated",
                            }
                        ),
                    )
                )
                ids.append(identity)
        return ids

    ground_ids = surface_meshes(ground, "ground", "ground", 0, "electromagnetic")
    road_ids = surface_meshes(roads, "roads", "asphalt-visual", 0.02, "visual_only")
    pavement_ids = surface_meshes(pavements, "pavements", "pavement-visual", 0.08, "visual_only")
    for o in objects:
        if o.category == "road":
            o.mesh_ids = road_ids  # Unioned junction geometry avoids coplanar overdraw.
    for category, ids, z in [("ground", ground_ids, 0), ("pavement", pavement_ids, 0.08)]:
        objects.append(
            ObjectInfo(
                id=category,
                name=category.title(),
                category=category,
                mesh_ids=ids,
                osm_id=None,
                tags={},
                center_m=(0, 0, z),
                height_m=None,
                height_method="estimated flat terrain" if category == "ground" else None,
                width_m=None,
                width_method="1.5 m inferred sidewalk" if category == "pavement" else None,
                rings_m=[],
                material_assumption="Flat terrain approximation"
                if category == "ground"
                else "Visual-only inferred pavement; not surveyed",
            )
        )
    scene = SceneManifest(
        id="bengaluru-indiranagar-1200" if expanded else SCENE_ID,
        name="B2 Indiranagar / Bengaluru" if expanded else "Indiranagar · Bengaluru",
        kind="urban",
        origin=Origin(latitude_deg=origin[0], longitude_deg=origin[1], altitude_m=origin[2]),
        materials=materials,
        meshes=meshes,
        provenance=provenance,
    )
    # Deterministic points on acquired streets, screened against building footprints.
    candidates = [
        line.interpolate(f, normalized=True)
        for line in sorted(road_lines, key=lambda line: -line.length)
        for f in (0.4, 0.7, 0.15, 0.9)
        if line.length > 35
    ]
    candidates = [
        p for p in candidates if domain.buffer(-10).contains(p) and occupied.distance(p) > 1
    ]
    if len(candidates) < 3:
        raise ValueError("Insufficient unobstructed street positions for default links")
    tx = candidates[0]
    visible = next(
        p
        for p in candidates
        if p.distance(tx) > 20 and not LineString([tx, p]).intersects(occupied)
    )
    hidden = next(
        p for p in candidates if p.distance(tx) > 35 and LineString([tx, p]).intersects(occupied)
    )
    entities = [
        EntityState(id="tx-01", kind="transmitter", position_m=(round(tx.x, 4), round(tx.y, 4), 6)),
        EntityState(
            id="rx-01", kind="receiver", position_m=(round(visible.x, 4), round(visible.y, 4), 1.5)
        ),
        EntityState(
            id="rx-02", kind="receiver", position_m=(round(hidden.x, 4), round(hidden.y, 4), 1.5)
        ),
    ]
    buildings = [o for o in objects if o.category == "building"]
    stats = SceneStatistics(
        buildings=len(buildings),
        roads=sum(o.category == "road" for o in objects),
        electromagnetic_triangles=sum(
            len(m.triangles) for m in meshes if m.role == "electromagnetic"
        ),
        visual_triangles=sum(len(m.triangles) for m in meshes if m.role == "visual_only"),
        vertices=sum(len(m.vertices_m) for m in meshes),
        dimensions_m=(
            extent[2] - extent[0],
            extent[3] - extent[1],
            max(o.height_m for o in buildings),
        ),
        tagged_heights=sum(o.height_method.startswith("OSM height") for o in buildings),
        levels_heights=sum("building:levels" in o.height_method for o in buildings),
        default_heights=sum("class default" in o.height_method for o in buildings),
    )
    return UrbanScene(
        scene=scene,
        scene_sha256=content_hash(scene),
        source_sha256=metadata["sha256"],
        acquired_at=metadata["acquired_at"],
        source_url=metadata["endpoint"],
        attribution="© OpenStreetMap contributors · ODbL 1.0",
        bbox_south_west_north_east=metadata["bbox_south_west_north_east"],
        extent_m=extent,
        objects=objects,
        statistics=stats,
        diagnostics=diagnostics,
        assumptions=[
            (
                "WGS84 ECEF-to-ENU, horizontal coordinates rounded to 1 µm; terrain "
                "flattened to U=0. Origin altitude is a reference, not surveyed elevation."
            ),
            (
                (
                    "1000 x 1000 m analysis; 1200 x 1200 m RF selection; "
                    if expanded
                    else "300 × 300 m selection; "
                )
                + "intersecting buildings retained whole. Ground "
                "expanded to enclose their footprints. Outside geometry is absent."
            ),
            (
                "Flat closed extrusions, including courtyard walls. Height tags "
                "unverified; floor counts × 3.2 m; otherwise deterministic class defaults."
            ),
            (
                "Homogeneous ITU concrete except explicitly tagged brick; RF material "
                "properties and terrain moisture are assumptions."
            ),
            (
                "Road widths inferred where absent; roads unioned at junctions; 1.5 m "
                "pavements inferred. These are visual-only, snapped to 1 mm."
            ),
            (
                "No vegetation, interiors, roof details, terrain relief, measured facades "
                "or elevated transport. Finite scene boundaries can omit real paths."
            ),
        ],
        defaults=StaticConfig(scene_id=scene.id, entities=entities),
    )


def save_scene(region="indiranagar", data_root=DATA):
    scene = build_scene(region, data_root)
    destination = data_root / "scenes" / scene.scene.id / "scene.json"
    if destination.exists():
        old = UrbanScene.model_validate_json(destination.read_text("utf-8"))
        if old.scene_sha256 != scene.scene_sha256:
            raise FileExistsError(
                "Scene changed; preserve/version existing scene before replacing it"
            )
    atomic_json(destination, scene.model_dump(mode="json"))
    return scene, destination


def load_scene(scene_id, data_root=DATA):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,95}", scene_id):
        raise ValueError("Invalid scene ID")
    directory = data_root / "scenes" / scene_id
    scene = UrbanScene.model_validate_json((directory / "scene.json").read_text("utf-8"))
    boundary = directory / "boundary.json"
    if boundary.is_file():
        declaration = json.loads(boundary.read_text("utf-8"))
        # New B2 metadata sidecar corrects an inherited B1 description while
        # preserving the first raw asset and every physical input/hash.
        scene.assumptions[1] = declaration["description"]
    return scene


def validate_placement(scene, config):
    if config.scene_id != scene.scene.id:
        raise ValueError("Configuration references another scene")
    domain = box(*scene.extent_m).buffer(-0.1)
    for entity in config.entities:
        point = Point(entity.position_m[:2])
        if not domain.contains(point):
            raise ValueError(f"{entity.id} is outside scene bounds")
        for obj in scene.objects:
            if obj.category != "building":
                continue
            rings = [[p[:2] for p in ring] for ring in obj.rings_m]
            polygon = Polygon(rings[0], rings[1:])
            if obj.rings_m[0][0][2] <= entity.position_m[2] <= obj.height_m and polygon.buffer(
                0.05
            ).covers(point):
                raise ValueError(f"{entity.id} is inside/on building {obj.id}")
