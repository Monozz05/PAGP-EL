"""Independent float64 SISO LOS / one planar slab reflection reference.

No Sionna, Mitsuba, Dr.Jit, CUDA or solver imports. Equations and conventions:
docs/phase3/ELECTROMAGNETICS.md. This is model agreement, not field calibration.
"""

from dataclasses import dataclass

import numpy as np

from wave_twin.numerics import SPEED_OF_LIGHT_M_S as C

# CODATA 2022 value, also used by installed scipy.constants in the target solver.
EPSILON_0 = 8.8541878188e-12
MIN_SEGMENT_M = 0.01  # Matches the declared geometrical-optics segment domain.


class PhysicsUnsupported(ValueError):
    """An explicit unsupported/ill-conditioned model, never a zero channel substitute."""


@dataclass(frozen=True)
class Slab:
    relative_permittivity: float
    conductivity_s_m: float
    thickness_m: float = 0.1

    def __post_init__(self):
        if not np.isfinite(
            [self.relative_permittivity, self.conductivity_s_m, self.thickness_m]
        ).all():
            raise ValueError("Material parameters must be finite")
        if self.relative_permittivity < 1 or min(self.conductivity_s_m, self.thickness_m) < 0:
            raise ValueError("Require epsilon_r >= 1, sigma >= 0 and thickness >= 0")

    def permittivity(self, frequency_hz):
        check_frequency(frequency_hz)
        return complex(
            self.relative_permittivity,
            -self.conductivity_s_m / (2 * np.pi * frequency_hz * EPSILON_0),
        )


# ITU-R P.2040-4 table parameters for the supported 1--10 GHz application band.
# Numeric model data, independently evaluated in NumPy; no installed solver import.
ITU = {
    "concrete": (5.24, 0.0, 0.0462, 0.7822),
    "glass": (6.31, 0.0, 0.0036, 1.3394),
    "metal": (1.0, 0.0, 1e7, 0.0),
    "brick": (3.91, 0.0, 0.0238, 0.16),
    "wood": (1.99, 0.0, 0.0047, 1.0718),
    "very_dry_ground": (3.0, 0.0, 0.00015, 2.52),
    "medium_dry_ground": (15.0, -0.1, 0.035, 1.63),
    "wet_ground": (30.0, -0.4, 0.15, 1.30),
    "asphalt_concrete": (4.83, 0.0, 0.0108, 1.3969),
}


def check_frequency(frequency_hz):
    if not np.isfinite(frequency_hz) or frequency_hz <= 0:
        raise ValueError("Frequency must be finite and positive")


def itu_slab(name, frequency_hz):
    check_frequency(frequency_hz)
    if name not in ITU or not 1e9 <= frequency_hz <= 10e9:
        raise PhysicsUnsupported("ITU material/frequency outside verified implementation domain")
    a, b, c, d = ITU[name]
    f = frequency_hz / 1e9
    return Slab(a * f**b, c * f**d)


def unit(vector):
    vector = np.asarray(vector, dtype=np.float64)
    if vector.shape != (3,) or not np.isfinite(vector).all():
        raise ValueError("Expected finite three-vector")
    length = np.linalg.norm(vector)
    if length < 1e-14:
        raise PhysicsUnsupported("Degenerate direction")
    return vector / length


def fresnel_interface(cos_incidence, permittivity):
    """Air-to-passive-nonmagnetic-half-space TE/TM amplitudes."""
    c = float(cos_incidence)
    eta = complex(permittivity)
    if not np.isfinite([c, eta.real, eta.imag]).all() or not 0 <= c <= 1:
        raise ValueError("Finite incidence cosine in [0,1] required")
    if eta.real < 1 or eta.imag > 0:
        raise PhysicsUnsupported("Only passive nonmagnetic dielectrics/conductors supported")
    if eta == 1:
        return 0j, 0j
    root = np.sqrt(eta - (1 - c * c))
    return complex((c - root) / (c + root)), complex((eta * c - root) / (eta * c + root))


def slab_reflection(cos_incidence, material: Slab, frequency_hz):
    """Sum internal reflections of an air/slab/air layer; not a half-space shortcut."""
    eta = material.permittivity(frequency_hz)
    coefficients = fresnel_interface(cos_incidence, eta)
    if material.thickness_m == 0 or eta == 1:
        return 0j, 0j
    phase = (2 * np.pi * frequency_hz * material.thickness_m / C) * np.sqrt(
        eta - (1 - cos_incidence**2)
    )
    # expm1 avoids cancellation in thin/lossless nearly-transparent slabs.
    roundtrip_minus_one = np.expm1(-2j * phase)
    result = []
    for r in coefficients:
        denominator = 1 - r * r * (1 + roundtrip_minus_one)
        if abs(denominator) < 1e-14:
            raise PhysicsUnsupported("Degenerate slab resonance/grazing limit")
        result.append(complex(-r * roundtrip_minus_one / denominator))
    return tuple(result)


def antenna_field(direction, polarization="V"):
    """Unit isotropic pattern in spherical theta (V) / phi (H), global axes.

    Receiver direction points from receiver toward the arriving ray. V is the
    production setting; H exists for isolated polarization validation probes.
    Polar antenna singularities are explicit unsupported states, not hidden signs.
    """
    k = unit(direction)
    horizontal = np.hypot(k[0], k[1])
    if horizontal < 1e-7:
        raise PhysicsUnsupported("Isotropic spherical antenna basis is singular at a pole")
    if polarization == "V":
        return np.array([k[2] * k[0] / horizontal, k[2] * k[1] / horizontal, -horizontal])
    if polarization == "H":
        return np.array([-k[1] / horizontal, k[0] / horizontal, 0.0])
    raise PhysicsUnsupported("Only explicit V/H probe polarization supported")


def reflection_operator(incoming, outgoing, normal, material: Slab, frequency_hz):
    ki, ko, n = unit(incoming), unit(outgoing), unit(normal)
    if np.linalg.norm(ko - (ki - 2 * np.dot(ki, n) * n)) > 1e-7:
        raise PhysicsUnsupported("Directions violate specular reflection law")
    cosine = abs(float(np.dot(ki, n)))
    if cosine < 1e-8:
        raise PhysicsUnsupported("Grazing ray has no well-conditioned reflection intersection")
    r_te, r_tm = slab_reflection(min(1.0, cosine), material, frequency_hz)
    s = np.cross(ki, n)
    if np.linalg.norm(s) < 1e-10:
        # At exact normal incidence r_tm=-r_te and reflected p flips sign.
        # The transverse operator is basis-independent; no arbitrary TE sign.
        return r_te * (np.eye(3) - np.outer(ki, ki))
    s = unit(s)
    pi, po = np.cross(ki, s), np.cross(ko, s)
    return r_te * np.outer(s, s) + r_tm * np.outer(po, pi)


def path_coefficient(vertices, frequency_hz, normal=None, material=None, tx_pol="V", rx_pol="V"):
    """Return (carrier-baseband b, carrier-free a, length, absolute delay)."""
    check_frequency(frequency_hz)
    vertices = np.asarray(vertices, dtype=np.float64)
    if vertices.shape not in ((2, 3), (3, 3)) or not np.isfinite(vertices).all():
        raise ValueError("Supported path is finite LOS or one specular interaction")
    vectors = np.diff(vertices, axis=0)
    lengths = np.linalg.norm(vectors, axis=1)
    if np.min(lengths) < MIN_SEGMENT_M:
        raise PhysicsUnsupported("Segment shorter than 0.01 m geometrical-optics domain")
    directions = vectors / lengths[:, None]
    field = antenna_field(directions[0], tx_pol).astype(complex)
    if len(vertices) == 3:
        if normal is None or material is None:
            raise PhysicsUnsupported("Reflection requires a declared material and plane normal")
        field = (
            reflection_operator(directions[0], directions[1], normal, material, frequency_hz)
            @ field
        )
    projection = np.vdot(antenna_field(-directions[-1], rx_pol), field)
    length = float(lengths.sum())
    delay = length / C
    a = complex(C / (4 * np.pi * frequency_hz * length) * projection)
    b = complex(a * np.exp(-2j * np.pi * frequency_hz * delay))
    return b, a, length, delay


def distance_update(source_b, source_length, current_length, frequency_hz):
    """Freeze source antenna/material response; update 1/L and carrier phase once."""
    check_frequency(frequency_hz)
    if not np.isfinite([source_b.real, source_b.imag, source_length, current_length]).all():
        raise ValueError("Nonfinite approximate coefficient inputs")
    if min(source_length, current_length) < MIN_SEGMENT_M:
        raise PhysicsUnsupported("Distance-only update outside segment domain")
    return complex(
        source_b
        * source_length
        / current_length
        * np.exp(-2j * np.pi * frequency_hz * (current_length - source_length) / C)
    )
