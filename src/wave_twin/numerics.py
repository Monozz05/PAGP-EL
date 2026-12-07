"""Small CPU correctness references; not an urban propagation solver."""

import numpy as np

SPEED_OF_LIGHT_M_S = 299_792_458.0


def segment_lengths(start, end):
    start, end = np.asarray(start, dtype=np.float64), np.asarray(end, dtype=np.float64)
    if start.shape != end.shape or start.ndim != 2 or start.shape[1] != 3:
        raise ValueError("Expected matching (N,3) arrays")
    if not np.isfinite(start).all() or not np.isfinite(end).all():
        raise ValueError("Coordinates must be finite")
    return np.linalg.norm(end - start, axis=1)


def free_space_coefficient(distance_m: float, frequency_hz: float) -> complex:
    if not np.isfinite([distance_m, frequency_hz]).all() or min(distance_m, frequency_hz) <= 0:
        raise ValueError("Distance and frequency must be finite and positive")
    wavelength = SPEED_OF_LIGHT_M_S / frequency_hz
    return complex(
        wavelength
        / (4 * np.pi * distance_m)
        * np.exp(-2j * np.pi * frequency_hz * distance_m / SPEED_OF_LIGHT_M_S)
    )
