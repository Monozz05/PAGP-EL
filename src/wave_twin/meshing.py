"""Constrained polygon triangulation and closed extrusions, CPU only."""

import numpy as np
from shapely import constrained_delaunay_triangles
from shapely.geometry.polygon import orient

from wave_twin.contracts import Mesh


def triangulate(polygon, bottom=0.0, top=None):
    if not polygon.is_valid or polygon.area <= 1e-6:
        raise ValueError("Triangulation requires a valid non-empty polygon")
    polygon = orient(polygon, sign=1)
    vertices, faces, indices = [], [], {}

    def index(x, y, z):
        key = (round(float(x), 6), round(float(y), 6), round(float(z), 6))
        if key not in indices:
            indices[key] = len(vertices)
            vertices.append(key)
        return indices[key]

    triangles = constrained_delaunay_triangles(polygon)
    area = sum(t.area for t in triangles.geoms)
    if abs(area - polygon.area) > max(1e-6, polygon.area * 1e-8):
        raise ValueError("Triangulation area differs from polygon area")
    for triangle in triangles.geoms:
        ring = list(orient(triangle, sign=1).exterior.coords)[:3]
        faces.append(tuple(index(x, y, bottom if top is None else top) for x, y in ring))
        if top is not None:
            faces.append(tuple(index(x, y, bottom) for x, y in reversed(ring)))
    if top is not None:
        if top <= bottom:
            raise ValueError("Extrusion top must exceed bottom")
        for ring in [polygon.exterior, *polygon.interiors]:
            coords = list(ring.coords)
            for (x1, y1), (x2, y2) in zip(coords[:-1], coords[1:], strict=True):
                a, b = index(x1, y1, bottom), index(x2, y2, bottom)
                c, d = index(x2, y2, top), index(x1, y1, top)
                faces.extend([(a, b, c), (a, c, d)])
    validate_arrays(vertices, faces, closed=top is not None)
    return vertices, faces


def validate_arrays(vertices, faces, *, closed=False):
    v, f = np.asarray(vertices, dtype=float), np.asarray(faces, dtype=int)
    if not np.isfinite(v).all() or np.any(f < 0) or np.any(f >= len(v)):
        raise ValueError("Non-finite mesh or invalid vertex index")
    if len({tuple(sorted(t)) for t in faces}) != len(faces):
        raise ValueError("Duplicate triangle")
    cross = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    if np.any(np.linalg.norm(cross, axis=1) < 1e-8):
        raise ValueError("Degenerate triangle")
    if closed:
        edges = {}
        for a, b, c in faces:
            for i, j in ((a, b), (b, c), (c, a)):
                key = tuple(sorted((i, j)))
                edges.setdefault(key, []).append(i < j)
        if any(len(e) != 2 or e[0] == e[1] for e in edges.values()):
            raise ValueError("Extrusion is not a consistently oriented closed manifold")
        volume = np.einsum("ij,ij->i", v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum() / 6
        if volume <= 0:
            raise ValueError("Extrusion orientation/volume is invalid")


def write_ply(mesh: Mesh, path):
    """Exact triangle ordering preserves primitive IDs; float64 text → GPU float32."""
    header = (
        "ply\nformat ascii 1.0\nelement vertex "
        + str(len(mesh.vertices_m))
        + "\nproperty float x\nproperty float y\nproperty float z\nelement face "
        + str(len(mesh.triangles))
        + "\nproperty list uchar int vertex_indices\nend_header\n"
    )
    # Nine significant digits round-trip float32, not arbitrary float64 values.
    # Cast first to avoid decimal rounding across a float32 midpoint.
    body = "\n".join(
        " ".join(format(float(v), ".9g") for v in row)
        for row in np.asarray(mesh.vertices_m, dtype=np.float32)
    )
    triangles = "\n".join("3 " + " ".join(map(str, row)) for row in mesh.triangles)
    path.write_text(header + body + "\n" + triangles + "\n", encoding="ascii")
