"""ENU stays authoritative. Rendering is a proper rotation, not a handedness flip."""

import numpy as np


def enu_to_render(points):
    points = np.asarray(points, dtype=np.float64)
    if points.shape[-1:] != (3,) or not np.isfinite(points).all():
        raise ValueError("Expected finite ENU vectors with final dimension 3")
    return np.stack((points[..., 0], points[..., 2], -points[..., 1]), axis=-1)


def render_to_enu(points):
    points = np.asarray(points, dtype=np.float64)
    if points.shape[-1:] != (3,) or not np.isfinite(points).all():
        raise ValueError("Expected finite render vectors with final dimension 3")
    return np.stack((points[..., 0], -points[..., 2], points[..., 1]), axis=-1)
