"""Discrete map math. Zero is an estimate, never evidence of no propagation."""

import numpy as np


def centers(config):
    rows, cols = config.grid()
    d = config.cell_size_m
    east = config.center_m[0] + (np.arange(cols) + 0.5 - cols / 2) * d
    north = config.center_m[1] + (np.arange(rows) + 0.5 - rows / 2) * d
    x, y = np.meshgrid(east, north)
    return np.stack([x, y, np.full_like(x, config.height_m)], axis=-1)


def cell_at(config, east, north):
    rows, cols = config.grid()
    d = config.cell_size_m
    col = int(np.floor((east - config.center_m[0]) / d + cols / 2))
    row = int(np.floor((north - config.center_m[1]) / d + rows / 2))
    return (row, col) if 0 <= row < rows and 0 <= col < cols else None


def power(gain, dbm):
    return np.asarray(gain, dtype=np.float64) * 10 ** ((dbm - 30) / 10)


def logarithm(values, scale=1):
    values = np.asarray(values, dtype=np.float64)
    result = np.full_like(values, np.nan)
    valid = np.isfinite(values) & (values > 0)
    result[valid] = 10 * np.log10(values[valid] * scale)
    return result


def aggregate(gain, powers, mode="strongest"):
    watts = np.asarray(gain, dtype=np.float64) * 10 ** (
        (np.asarray(powers)[:, None, None] - 30) / 10
    )
    if mode == "total":
        return watts.sum(axis=0)
    if mode == "assignment":
        return np.where(
            np.all(np.isfinite(watts), axis=0) & (watts.max(axis=0) > 0),
            np.argmax(watts, axis=0),
            -1,
        )
    if mode == "strongest":
        return watts.max(axis=0)
    raise ValueError("Unknown aggregation")


def statistics(watts, eligible, cell_area, threshold_dbm=-90):
    eligible = np.asarray(eligible, dtype=bool)
    finite = np.isfinite(watts) & (watts >= 0) & eligible
    positive = finite & (watts > 0)
    values = watts[positive]
    count = int(finite.sum())
    above = finite & (watts >= 10 ** ((threshold_dbm - 30) / 10))
    db = logarithm(values, 1000)
    return dict(
        eligible_cells=int(eligible.sum()),
        valid_estimate_cells=count,
        positive_cells=int(positive.sum()),
        zero_estimate_cells=int((finite & (watts == 0)).sum()),
        unavailable_cells=int((eligible & ~finite).sum()),
        min_dbm=float(db.min()) if len(db) else None,
        max_dbm=float(db.max()) if len(db) else None,
        median_positive_dbm=float(np.median(db)) if len(db) else None,
        p10_positive_dbm=float(np.percentile(db, 10)) if len(db) else None,
        p90_positive_dbm=float(np.percentile(db, 90)) if len(db) else None,
        mean_linear_w=float(watts[finite].mean()) if count else None,
        threshold_dbm=threshold_dbm,
        above_threshold_area_m2=float(above.sum() * cell_area),
        eligible_area_m2=float(eligible.sum() * cell_area),
        percent_eligible_above=100 * float(above.sum()) / int(eligible.sum())
        if eligible.any()
        else None,
        weak_estimated_area_m2=float((finite & ~above).sum() * cell_area),
        denominator=(
            "Full cells whose centers are inside requested bounds; optional "
            "outdoor mask excludes footprint-intersecting cells. Zero estimates included; "
            "unknown values excluded from numerical mean."
        ),
    )
