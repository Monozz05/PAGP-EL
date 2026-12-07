"""WGS84 geodetic → ECEF → local right-handed ENU (metres)."""

import numpy as np

A = 6378137.0
E2 = 6.6943799901413165e-3


def ecef(latitude, longitude, altitude=0):
    lat, lon = np.radians([latitude, longitude])
    radius = A / np.sqrt(1 - E2 * np.sin(lat) ** 2)
    return np.array(
        [
            (radius + altitude) * np.cos(lat) * np.cos(lon),
            (radius + altitude) * np.cos(lat) * np.sin(lon),
            (radius * (1 - E2) + altitude) * np.sin(lat),
        ]
    )


def rotation(latitude, longitude):
    lat, lon = np.radians([latitude, longitude])
    return np.array(
        [
            [-np.sin(lon), np.cos(lon), 0],
            [-np.sin(lat) * np.cos(lon), -np.sin(lat) * np.sin(lon), np.cos(lat)],
            [np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)],
        ]
    )


def to_enu(latitude, longitude, altitude, origin):
    values = np.array([latitude, longitude, altitude, *origin], dtype=float)
    if not np.isfinite(values).all() or abs(latitude) > 90 or abs(longitude) > 180:
        raise ValueError("Invalid geodetic coordinate")
    return rotation(*origin[:2]) @ (ecef(latitude, longitude, altitude) - ecef(*origin))


def from_enu(position, origin):
    if not np.isfinite([*position, *origin]).all():
        raise ValueError("Non-finite coordinate")
    x, y, z = ecef(*origin) + rotation(*origin[:2]).T @ np.asarray(position)
    lon = np.arctan2(y, x)
    p = np.hypot(x, y)
    lat = np.arctan2(z, p * (1 - E2))
    for _ in range(8):
        n = A / np.sqrt(1 - E2 * np.sin(lat) ** 2)
        lat = np.arctan2(z + E2 * n * np.sin(lat), p)
    altitude = p / np.cos(lat) - n
    return np.array([np.degrees(lat), np.degrees(lon), altitude])


def transform_enu(position, source_origin, target_origin):
    """Explicit local-frame conversion through ECEF; no flat-map translation guess."""
    if not np.isfinite([*position, *source_origin, *target_origin]).all():
        raise ValueError("Non-finite coordinate")
    global_position = ecef(*source_origin) + rotation(*source_origin[:2]).T @ np.asarray(position)
    return rotation(*target_origin[:2]) @ (global_position - ecef(*target_origin))
