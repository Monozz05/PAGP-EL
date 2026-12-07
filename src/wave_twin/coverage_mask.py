"""Bound transient GEOS cell geometry, preserving Phase 7 footprint semantics."""

import numpy as np
import shapely


def outdoor_mask(coordinates, cell_size_m, objects, batch_cells=16384):
    if batch_cells < 1:
        raise ValueError("Mask batch must be positive")
    polygons = [
        shapely.Polygon(
            [p[:2] for p in o["rings_m"][0]], [[p[:2] for p in r] for r in o["rings_m"][1:]]
        )
        for o in objects
        if o["category"] == "building"
    ]
    flat = coordinates.reshape(-1, 3)
    result = np.ones(len(flat), dtype=bool)
    if polygons:
        union = shapely.union_all(polygons)
        shapely.prepare(union)
        d = cell_size_m / 2
        for start in range(0, len(flat), batch_cells):
            points = flat[start : start + batch_cells]
            x, y = points[:, 0], points[:, 1]
            result[start : start + batch_cells] = ~shapely.intersects(
                union, shapely.box(x - d, y - d, x + d, y + d)
            )
    return result.reshape(coordinates.shape[:2])
