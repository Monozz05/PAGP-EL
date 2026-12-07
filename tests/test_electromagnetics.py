import numpy as np
import pytest

from wave_twin.electromagnetics import (
    C,
    PhysicsUnsupported,
    Slab,
    antenna_field,
    distance_update,
    fresnel_interface,
    itu_slab,
    path_coefficient,
    reflection_operator,
    slab_reflection,
)


@pytest.mark.parametrize("frequency", [1e9, 3.5e9, 10e9])
def test_free_space_and_distance_phase_once(frequency):
    for length in [0.01, 1, 10, 40, 300]:
        b, a, distance, delay = path_coefficient([[0, 0, 0], [length, 0, 0]], frequency)
        assert distance == length and delay == length / C
        assert a == pytest.approx(C / (4 * np.pi * frequency * length), rel=1e-14)
        assert b == pytest.approx(a * np.exp(-2j * np.pi * frequency * delay), rel=1e-14)
    first = path_coefficient([[0, 0, 0], [10, 0, 0]], frequency)[0]
    last = path_coefficient([[0, 0, 0], [23, 0, 0]], frequency)[0]
    assert distance_update(first, 10, 23, frequency) == pytest.approx(last, rel=3e-12)


def test_fresnel_analytic_limits_and_brewster_zero():
    te, tm = fresnel_interface(1, 4)
    assert te == pytest.approx(-1 / 3) and tm == pytest.approx(1 / 3)
    assert abs(fresnel_interface(np.cos(np.arctan(2)), 4)[1]) < 1e-15
    assert fresnel_interface(0, 4) == (-1, -1)
    assert fresnel_interface(0, 1) == (0, 0)
    assert fresnel_interface(1, 1) == (0, 0)


def test_slab_quarter_wave_half_wave_and_thick_lossy_limits():
    f = 3.5e9
    quarter = Slab(4, 0, C / f / 8)
    assert slab_reflection(1, quarter, f) == pytest.approx((-0.6, 0.6), abs=1e-14)
    half = Slab(4, 0, C / f / 4)
    assert slab_reflection(1, half, f) == pytest.approx((0, 0), abs=1e-14)
    assert slab_reflection(0.7, Slab(4, 0.2, 0), f) == (0, 0)
    thick = Slab(4, 1, 100)
    assert slab_reflection(0.7, thick, f) == pytest.approx(
        fresnel_interface(0.7, thick.permittivity(f)), abs=1e-14
    )
    # Independent boundary-admittance formula for a lossless quarter-wave layer.
    for eta in [2, 4, 9]:
        expected = (1 - eta) / (1 + eta)
        layer = Slab(eta, 0, C / f / (4 * np.sqrt(eta)))
        assert slab_reflection(1, layer, f)[0] == pytest.approx(expected, abs=1e-13)


def test_polarization_te_tm_and_normal_incidence_basis_independence():
    f, layer = 3.5e9, Slab(4, 0.1)
    # Vertical plane, horizontal rays: global V isolates TE.
    b, a, length, _ = path_coefficient([[-5, -5, 2], [0, 0, 2], [5, -5, 2]], f, [0, 1, 0], layer)
    te, tm = slab_reflection(1 / np.sqrt(2), layer, f)
    assert a == pytest.approx(C / (4 * np.pi * f * length) * te, rel=1e-13)
    # Horizontal plane: global V isolates TM with the explicit outgoing basis.
    _, a, length, _ = path_coefficient([[-5, 0, 5], [0, 0, 0], [5, 0, 5]], f, [0, 0, 1], layer)
    assert a == pytest.approx(C / (4 * np.pi * f * length) * tm, rel=1e-13)
    normal = reflection_operator([0, 1, 0], [0, -1, 0], [0, 1, 0], layer, f)
    opposite = reflection_operator([0, 1, 0], [0, -1, 0], [0, -1, 0], layer, f)
    assert np.allclose(normal, opposite, atol=1e-14)
    r = slab_reflection(1, layer, f)[0]
    for field in [[1, 0, 0], [0, 0, 1], [1 / np.sqrt(2), 0, 1 / np.sqrt(2)]]:
        assert np.allclose(normal @ field, r * np.array(field), atol=1e-14)
    assert np.isfinite(b)


def test_rotation_covariance_and_antenna_transversality():
    layer, f = Slab(3, 0.05), 3.5e9
    ki, ko, n = (
        np.array([1, 1, 0]) / np.sqrt(2),
        np.array([1, -1, 0]) / np.sqrt(2),
        np.array([0, 1, 0]),
    )
    q, _ = np.linalg.qr(np.array([[1, 2, 3], [3, -1, 4], [4, 2, -1]], dtype=float))
    j = reflection_operator(ki, ko, n, layer, f)
    rotated = reflection_operator(q @ ki, q @ ko, q @ n, layer, f)
    assert np.allclose(rotated, q @ j @ q.T, atol=2e-14)
    for k in [ki, ko, q @ ki]:
        for pol in ["V", "H"]:
            field = antenna_field(k, pol)
            assert np.linalg.norm(field) == pytest.approx(1, abs=1e-14)
            assert abs(np.dot(field, k)) < 1e-14


def test_material_and_degenerate_inputs_are_explicit():
    assert itu_slab("concrete", 3.5e9).relative_permittivity == 5.24
    assert itu_slab("metal", 3.5e9).conductivity_s_m == 1e7
    assert Slab(4, 0.1).permittivity(3.5e9).imag < 0
    for args in [(0.9, 0), (2, -1), (np.nan, 0), (2, 0, -1)]:
        with pytest.raises(ValueError):
            Slab(*args)
    for args in [(np.nan, 4), (-1e-3, 4), (1.001, 4), (0.3, 4 + 1j)]:
        with pytest.raises(ValueError):
            fresnel_interface(*args)
    with pytest.raises(PhysicsUnsupported, match="pole"):
        antenna_field([0, 0, 1])
    with pytest.raises(PhysicsUnsupported, match="shorter"):
        path_coefficient([[0, 0, 0], [0.009, 0, 0]], 3.5e9)
    with pytest.raises(PhysicsUnsupported, match="Grazing"):
        reflection_operator([1, 0, 0], [1, 0, 0], [0, 1, 0], Slab(4, 0), 3.5e9)
    with pytest.raises(PhysicsUnsupported):
        itu_slab("unverified-material", 3.5e9)
