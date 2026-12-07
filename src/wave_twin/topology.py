"""Canonical connected planar faces, independent reconstruction and visibility.

Static reflecting surfaces only. Current transformed vehicles participate in
visibility. No reference recording or solver is imported by this module.
"""

import hashlib
import json
from dataclasses import dataclass, field

import numpy as np
from shapely.geometry import LineString, Polygon

from wave_twin.electromagnetics import MIN_SEGMENT_M, unit
from wave_twin.storage import content_hash

PLANE_TOL_M = 1e-7
ENDPOINT_TOL_M = 1e-6
BOUNDARY_GUARD_M = 1e-5
MIN_INCIDENCE_COS = 0.2


@dataclass
class Surface:
    id: str
    object_id: str
    material_id: str
    geometry_version: str
    primitives: tuple[int, ...]
    triangles: np.ndarray
    normal: np.ndarray
    origin: np.ndarray
    boundary_edges: np.ndarray
    moving: bool = False

    def locate(self, point):
        """Physical face union: internal triangulation seams are not boundaries."""
        point = np.asarray(point, dtype=float)
        if abs(float(np.dot(point - self.origin, self.normal))) > PLANE_TOL_M:
            return "invalid", "off_reflecting_plane", None
        found = []
        for primitive, triangle in zip(self.primitives, self.triangles, strict=True):
            a, b, c = triangle
            uv = np.linalg.lstsq(np.stack([b - a, c - a], axis=1), point - a, rcond=None)[0]
            if min(uv) >= -1e-10 and sum(uv) <= 1 + 1e-10:
                found.append(primitive)
        if not found:
            return "invalid", "reflection_outside_finite_surface", None
        if len(self.boundary_edges):
            a, b = self.boundary_edges[:, 0], self.boundary_edges[:, 1]
            d = b - a
            t = np.clip(np.einsum("ij,ij->i", point - a, d) / np.sum(d * d, axis=1), 0, 1)
            distance = np.linalg.norm(point - (a + t[:, None] * d), axis=1).min()
            if distance < BOUNDARY_GUARD_M:
                return "uncertain", "reflection_near_physical_face_boundary", min(found)
        return "valid", "inside_connected_planar_face", min(found)


class SurfaceIndex:
    def __init__(self, meshes, scene_sha256, moving_ids=()):
        self.scene_sha256 = scene_sha256
        self.surfaces = {}
        self.primitive_map = {}
        self.mesh_versions = {}
        for mesh in meshes:
            if mesh.role != "electromagnetic":
                continue
            version = content_hash(mesh)
            self.mesh_versions[mesh.id] = version
            vertices = np.asarray(mesh.vertices_m, dtype=float)
            faces = np.asarray(mesh.triangles, dtype=int)
            triangles = vertices[faces]
            cross = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
            areas = np.linalg.norm(cross, axis=1)
            if np.any(areas < 1e-10):
                raise ValueError("Degenerate authoritative triangle")
            normals = cross / areas[:, None]
            parent = list(range(len(faces)))

            def find(i, parent=parent):
                while parent[i] != i:
                    parent[i] = parent[parent[i]]
                    i = parent[i]
                return i

            edges = {}
            for i, face in enumerate(faces):
                for a, b in zip(face, np.roll(face, -1), strict=True):
                    edges.setdefault(tuple(sorted((int(a), int(b)))), []).append(i)
            for neighbors in edges.values():
                if len(neighbors) != 2:
                    continue
                a, b = neighbors
                if (
                    np.dot(normals[a], normals[b]) >= 1 - 1e-10
                    and np.max(np.abs((triangles[b] - triangles[a, 0]) @ normals[a])) <= PLANE_TOL_M
                ):
                    parent[find(b)] = find(a)
            groups = {}
            for i in range(len(faces)):
                groups.setdefault(find(i), []).append(i)
            for primitives in groups.values():
                first = primitives[0]
                members = set(primitives)
                boundary = [
                    vertices[list(edge)]
                    for edge, neighbors in edges.items()
                    if sum(i in members for i in neighbors) == 1
                ]
                identity = f"{mesh.id}:face:{first:06d}"
                surface = Surface(
                    identity,
                    mesh.id,
                    mesh.material_id,
                    version,
                    tuple(primitives),
                    triangles[primitives],
                    normals[first],
                    triangles[first, 0],
                    np.asarray(boundary),
                    mesh.id in moving_ids,
                )
                # Connected pairwise coplanarity cannot silently accumulate plane drift.
                if (
                    np.max(np.abs((surface.triangles - surface.origin) @ surface.normal))
                    > PLANE_TOL_M
                ):
                    raise ValueError("Connected face exceeds plane consistency tolerance")
                self.surfaces[identity] = surface
                for primitive in primitives:
                    self.primitive_map[(mesh.id, primitive)] = identity

    def from_interaction(self, object_id, primitive):
        identity = self.primitive_map.get((object_id, primitive))
        return self.surfaces.get(identity)


@dataclass(frozen=True)
class Topology:
    id: str
    transmitter_id: str
    receiver_id: str
    surface_ids: tuple[str, ...]
    object_ids: tuple[str, ...]
    material_ids: tuple[str, ...]
    geometry_versions: tuple[str, ...]
    scene_sha256: str
    source_run_id: str
    source_frame: int
    source_path_id: str
    status: str = "supported"
    reason: str = "canonical_solver_object_and_primitive_mapping"


def extract_topology(path, detail, index: SurfaceIndex, source_run, source_frame):
    surfaces = []
    status, reason = "supported", "canonical_solver_object_and_primitive_mapping"
    if len(detail.primitive_indices) != len(path.interaction_object_ids):
        status, reason = "ambiguous", "interaction_primitive_count_mismatch"
    else:
        for object_id, primitive in zip(
            path.interaction_object_ids, detail.primitive_indices, strict=True
        ):
            surface = index.from_interaction(object_id, primitive)
            if surface is None:
                status, reason = "ambiguous", "unknown_primitive_mapping"
                break
            surfaces.append(surface)
    if status == "supported" and len(surfaces) > 1:
        status, reason = "unsupported", "multiple_reflections_outside_verified_model"
    if status == "supported" and any(s.moving for s in surfaces):
        status, reason = "unsupported", "moving_reflecting_surface_requires_full"
    identity = json.dumps(
        [
            index.scene_sha256,
            path.transmitter_id,
            path.receiver_id,
            list(path.interaction_object_ids),
            [s.id for s in surfaces],
            [s.geometry_version for s in surfaces],
        ],
        separators=(",", ":"),
    )
    return Topology(
        "topo-" + hashlib.sha256(identity.encode()).hexdigest()[:24],
        path.transmitter_id,
        path.receiver_id,
        tuple(s.id for s in surfaces),
        tuple(path.interaction_object_ids),
        tuple(s.material_id for s in surfaces),
        tuple(s.geometry_version for s in surfaces),
        index.scene_sha256,
        source_run,
        source_frame,
        path.id,
        status,
        reason,
    )


@dataclass
class Reconstruction:
    status: str
    reason: str
    vertices: list = field(default_factory=list)
    primitive_indices: list = field(default_factory=list)
    surface: Surface | None = None
    blocker_object_id: str | None = None


def reconstruct(topology: Topology, entities, surfaces: SurfaceIndex):
    if topology.status != "supported":
        return Reconstruction(topology.status, topology.reason)
    if topology.scene_sha256 != surfaces.scene_sha256:
        return Reconstruction("unsupported", "scene_identity_changed")
    endpoints = {e.id: e for e in entities}
    tx, rx = endpoints.get(topology.transmitter_id), endpoints.get(topology.receiver_id)
    if tx is None or rx is None or tx.kind != "transmitter" or rx.kind != "receiver":
        return Reconstruction("invalid", "endpoint_identity_unavailable")
    a, b = np.asarray(tx.position_m, dtype=float), np.asarray(rx.position_m, dtype=float)
    if not np.isfinite([a, b]).all():
        return Reconstruction("uncertain", "nonfinite_endpoint")
    if not topology.surface_ids:
        if np.linalg.norm(b - a) < MIN_SEGMENT_M:
            return Reconstruction("uncertain", "segment_below_minimum")
        return Reconstruction("valid", "los_reconstructed", [tuple(a), tuple(b)])
    if len(topology.surface_ids) != 1:
        return Reconstruction("unsupported", "reflection_order_outside_verified_model")
    surface = surfaces.surfaces.get(topology.surface_ids[0])
    if surface is None or surface.geometry_version != topology.geometry_versions[0]:
        return Reconstruction("unsupported", "surface_geometry_version_changed")
    if surface.moving:
        return Reconstruction("unsupported", "moving_reflecting_surface_requires_full")
    n, p = surface.normal, surface.origin
    d_tx, d_rx = np.dot(a - p, n), np.dot(b - p, n)
    if abs(d_tx) < ENDPOINT_TOL_M or abs(d_rx) < ENDPOINT_TOL_M:
        return Reconstruction("uncertain", "endpoint_on_reflecting_plane")
    if d_tx * d_rx < 0:
        return Reconstruction("invalid", "endpoints_on_opposite_surface_sides")
    image = a - 2 * d_tx * n
    denominator = np.dot(b - image, n)
    if abs(denominator) < 1e-10:
        return Reconstruction("uncertain", "parallel_image_line")
    t = np.dot(p - image, n) / denominator
    if not 0 < t < 1:
        return Reconstruction("invalid", "reflection_not_between_image_and_receiver")
    point = image + t * (b - image)
    vertices = [tuple(a), tuple(point), tuple(b)]
    if min(np.linalg.norm(point - a), np.linalg.norm(b - point)) < MIN_SEGMENT_M:
        return Reconstruction("uncertain", "segment_below_minimum", vertices)
    incoming, outgoing = unit(point - a), unit(b - point)
    status, reason, primitive = surface.locate(point)
    if status != "valid":
        return Reconstruction(
            status, reason, vertices, [] if primitive is None else [primitive], surface
        )
    if abs(np.dot(incoming, n)) < MIN_INCIDENCE_COS:
        return Reconstruction("uncertain", "near_grazing_outside_verified_reuse_domain", vertices)
    if np.linalg.norm(outgoing - (incoming - 2 * np.dot(incoming, n) * n)) > 1e-9:
        return Reconstruction("uncertain", "reflection_law_residual", vertices)
    return Reconstruction(
        status, reason, vertices, [] if primitive is None else [primitive], surface
    )


def triangle_hit(a, b, triangle):
    """Readable scalar double-sided segment/triangle reference, including coplanarity.

    Returns kind, segment parameter, edge proximity. No global endpoint trimming.
    """
    a, b, triangle = np.asarray(a, float), np.asarray(b, float), np.asarray(triangle, float)
    d = b - a
    v0, v1, v2 = triangle
    edge1, edge2 = v1 - v0, v2 - v0
    normal = np.cross(edge1, edge2)
    norm = np.linalg.norm(normal)
    if norm < 1e-12:
        return "uncertain", None, False
    determinant = np.dot(edge1, np.cross(d, edge2))
    if abs(determinant) < 1e-12 * norm * max(np.linalg.norm(d), 1):
        if max(abs(np.dot(a - v0, normal)), abs(np.dot(b - v0, normal))) / norm <= PLANE_TOL_M:
            keep = [i for i in range(3) if i != int(np.argmax(abs(normal)))]
            if Polygon(triangle[:, keep]).distance(LineString([a[keep], b[keep]])) <= PLANE_TOL_M:
                return "coplanar", None, False
        return None, None, False
    q = a - v0
    u = np.dot(q, np.cross(d, edge2)) / determinant
    v = np.dot(d, np.cross(q, edge1)) / determinant
    t = np.dot(edge2, np.cross(q, edge1)) / determinant
    if min(u, v) < -1e-10 or u + v > 1 + 1e-10 or not -1e-10 <= t <= 1 + 1e-10:
        return None, None, False
    return "hit", float(t), min(u, v, 1 - u - v) < 1e-9


class Visibility:
    def __init__(self, meshes):
        triangles, objects, primitives = [], [], []
        for mesh in meshes:
            if mesh.role != "electromagnetic":
                continue
            tris = np.asarray(mesh.vertices_m, float)[np.asarray(mesh.triangles, int)]
            triangles.extend(tris)
            objects.extend([mesh.id] * len(tris))
            primitives.extend(range(len(tris)))
        self.triangles = np.asarray(triangles).reshape(-1, 3, 3)
        self.objects, self.primitives = objects, primitives
        self.lower = self.triangles.min(axis=1) if triangles else np.empty((0, 3))
        self.upper = self.triangles.max(axis=1) if triangles else np.empty((0, 3))

    def candidates(self, a, b):
        """Vectorized conservative segment/AABB broad phase; no approximate ray test."""
        a, b = np.asarray(a), np.asarray(b)
        lower = np.zeros(len(self.triangles))
        upper = np.ones(len(self.triangles))
        for axis in range(3):
            delta = b[axis] - a[axis]
            if abs(delta) < 1e-14:
                outside = (a[axis] < self.lower[:, axis] - PLANE_TOL_M) | (
                    a[axis] > self.upper[:, axis] + PLANE_TOL_M
                )
                upper[outside] = -1
            else:
                first = (self.lower[:, axis] - PLANE_TOL_M - a[axis]) / delta
                last = (self.upper[:, axis] + PLANE_TOL_M - a[axis]) / delta
                lower = np.maximum(lower, np.minimum(first, last))
                upper = np.minimum(upper, np.maximum(first, last))
        return np.flatnonzero(lower <= upper)

    def validate(self, reconstruction: Reconstruction, *, brute_force=False):
        if reconstruction.status != "valid":
            return reconstruction
        surface = reconstruction.surface
        for segment, (a, b) in enumerate(
            zip(reconstruction.vertices[:-1], reconstruction.vertices[1:], strict=True)
        ):
            length = np.linalg.norm(np.asarray(b) - a)
            candidates = range(len(self.triangles)) if brute_force else self.candidates(a, b)
            for i in candidates:
                kind, t, edge = triangle_hit(a, b, self.triangles[i])
                if kind is None:
                    continue
                intended = (
                    surface is not None
                    and self.objects[i] == surface.object_id
                    and self.primitives[i] in surface.primitives
                )
                reflection_endpoint = (
                    segment == 0 and t is not None and abs(t - 1) * length <= ENDPOINT_TOL_M
                ) or (segment == 1 and t is not None and abs(t) * length <= ENDPOINT_TOL_M)
                if intended and reflection_endpoint and kind == "hit":
                    continue
                # Edge hits are ambiguous only on external physical face edges.
                # Internal triangulation seams still constitute opaque intersections.
                reconstruction.status = (
                    "uncertain" if kind in ("coplanar", "uncertain") else "invalid"
                )
                reconstruction.reason = (
                    "coplanar_visibility_uncertain"
                    if kind == "coplanar"
                    else "segment_obstructed_by_rf_geometry"
                )
                reconstruction.blocker_object_id = self.objects[i]
                return reconstruction
        reconstruction.reason = "finite_geometry_and_all_segments_visible"
        return reconstruction
