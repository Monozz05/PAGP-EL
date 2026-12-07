"""Dedicated leased CUDA convention/physics probes, without modifying Sionna.

Raw coefficients, declared tolerances and failures are preserved. NumPy physics
is independent; Sionna is used only on this validation side of the boundary.
"""

import argparse
import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from wave_twin.contracts import EntityState
from wave_twin.electromagnetics import C, Slab, itu_slab, path_coefficient, slab_reflection
from wave_twin.environment import package_versions
from wave_twin.lease import GpuLease
from wave_twin.static_engine import adapt_scene
from wave_twin.static_validation import reflector_fixture

ROOT = Path(__file__).resolve().parents[1]


def pair(z):
    return [float(z.real), float(z.imag)]


def rotation(angle):
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    out = ROOT / "docs/phase3" / ("physics-" + stamp)
    out.mkdir(parents=True, exist_ok=False)
    report = {
        "purpose": "independent controlled numerical validation, not physical measurements",
        "packages": package_versions(),
        "cases": [],
        "status": "running",
        "command": [
            ".venv/Scripts/python.exe",
            "scripts/phase3_physics.py",
            *(["--smoke"] if args.smoke else []),
        ],
        "tolerances": {
            "geometry_m": 0.001,
            "carrier_free_error_divided_by_free_space_amplitude": 2e-5,
            "carrier_baseband_error_budget": "carrier arithmetic budget + 2*pi*f*abs(tau_sionna-tau_cpu); delay itself must pass 1 mm length tolerance",
            "carrier_convention_error_budget": "2e-5 + 4*float32_epsilon*2*pi*f*tau_sionna, evaluated at the actual exported delay",
            "slab_absolute_complex_error": 2e-5,
        },
    }
    try:
        with GpuLease():
            import mitsuba as mi

            mi.set_variant("cuda_ad_mono_polarized")
            import drjit as dr
            import sionna.rt as rt
            from scipy.constants import epsilon_0
            from sionna.rt.utils import itu_coefficients_single_layer_slab

            report["scipy_epsilon_0"] = epsilon_0
            package_root = Path(rt.__file__).parent
            report["installed_source_sha256"] = {
                name: hashlib.sha256((package_root / name).read_bytes()).hexdigest()
                for name in [
                    "path_solvers/paths.py",
                    "path_solvers/field_calculator.py",
                    "radio_materials/radio_material.py",
                    "radio_materials/itu.py",
                    "utils/electromagnetics.py",
                    "utils/jones.py",
                    "antenna_pattern.py",
                ]
            }
            # Direct material-coefficient comparison isolates slab implementation
            # from stochastic discovery, float32 geometry and propagation phase.
            slab_cases = []
            materials = ["lossless", "lossy", "concrete", "glass", "metal"]
            for name in materials:
                for angle in [0, 1e-5, 20, 45, 70, 85, 89.9]:
                    f = 3.5e9
                    layer = (
                        Slab(4, 0 if name == "lossless" else 0.2)
                        if name in ("lossless", "lossy")
                        else itu_slab(name, f)
                    )
                    cos = float(np.cos(np.deg2rad(angle)))
                    expected = slab_reflection(cos, layer, f)
                    eta = layer.permittivity(f)
                    actual = itu_coefficients_single_layer_slab(
                        mi.Float(cos),
                        mi.Complex2f(eta.real, eta.imag),
                        mi.Float(layer.thickness_m),
                        mi.Float(C / f),
                    )[:2]
                    actual = [
                        complex(float(np.asarray(r.real)[0]), float(np.asarray(r.imag)[0]))
                        for r in actual
                    ]
                    error = max(abs(a - b) for a, b in zip(actual, expected))
                    slab_cases.append(
                        {
                            "material": name,
                            "angle_deg": angle,
                            "actual": [pair(a) for a in actual],
                            "numpy": [pair(a) for a in expected],
                            "absolute_error": error,
                        }
                    )
                    assert error < 2e-5, slab_cases[-1]
            report["slab_cases"] = slab_cases
            solver = rt.PathSolver(deterministic=True)
            report["free_space_cases"] = []
            for f in [1e9, 3.5e9, 10e9]:
                scene, config = reflector_fixture()
                scene.meshes = []
                config.frequency_hz = f
                config.entities[0].position_m = (0, 0, 2)
                config.entities[1].position_m = (10, 0, 2)
                loaded, _, _ = adapt_scene(scene, config, ROOT / ".runtime/phase3-physics")
                for length in [0.02, 10, 40, 300]:
                    loaded.get("rx").position = [length, 0, 2]
                    results = []
                    for power in [-10, 30]:
                        loaded.get("tx").power_dbm = power
                        paths = solver(
                            loaded,
                            max_depth=0,
                            los=True,
                            specular_reflection=False,
                            samples_per_src=100,
                            max_num_paths_per_src=100,
                            seed=91,
                        )
                        b, tau = paths.cir(normalize_delays=False, out_type="numpy")
                        dr.sync_thread()
                        actual = complex(b.ravel()[0])
                        expected = path_coefficient([[0, 0, 2], [length, 0, 2]], f)[0]
                        error = abs(actual - expected) / abs(expected)
                        budget = 2e-5 + 4 * np.finfo(np.float32).eps * 2 * np.pi * f * length / C
                        report["free_space_cases"].append(
                            {
                                "frequency_hz": f,
                                "length_m": length,
                                "power_dbm": power,
                                "b_sionna": pair(actual),
                                "b_numpy": pair(expected),
                                "relative_complex_error": error,
                                "tolerance": float(budget),
                                "delay_error_s": abs(float(tau.ravel()[0]) - length / C),
                            }
                        )
                        assert error < budget
                        results.append(actual)
                    assert results[0] == results[1], "Path coefficients must exclude TX power"
            angles = [30, 60] if args.smoke else [0, 1e-4, 20, 45, 70, 85]
            orientations = [0, 90] if args.smoke else [0, 37, 90]
            for material_name in ["concrete", "glass"] if args.smoke else materials:
                for angle in angles:
                    for orientation in orientations:
                        if orientation == 90 and angle < 1e-3:
                            continue  # Explicit antenna pole outside supported domain.
                        f = 3.5e9
                        layer = (
                            Slab(4, 0 if material_name == "lossless" else 0.2)
                            if material_name in ("lossless", "lossy")
                            else itu_slab(material_name, f)
                        )
                        scene, config = reflector_fixture()
                        rot = rotation(np.deg2rad(orientation))
                        shift = np.array([0, 0, 20.0])
                        coords = (
                            np.array(
                                [[-200, 0, -200], [200, 0, -200], [200, 0, 200], [-200, 0, 200]]
                            )
                            @ rot.T
                            + shift
                        )
                        scene.meshes[0].vertices_m = [tuple(p) for p in coords]
                        tangent = np.tan(np.deg2rad(angle))
                        tx = rot @ np.array([-5 * tangent, -5, 0]) + shift
                        rx = rot @ np.array([7 * tangent, -7, 0]) + shift
                        config.entities = [
                            EntityState(id="tx", kind="transmitter", position_m=tuple(tx)),
                            EntityState(id="rx", kind="receiver", position_m=tuple(rx)),
                        ]
                        loaded, _, _ = adapt_scene(scene, config, ROOT / ".runtime/phase3-physics")
                        material = rt.RadioMaterial(
                            name="probe-slab",
                            relative_permittivity=layer.relative_permittivity,
                            conductivity=layer.conductivity_s_m,
                            thickness=layer.thickness_m,
                        )
                        loaded.add(material)
                        loaded.get("wall").radio_material = material
                        polarizations = (
                            ["V"]
                            if args.smoke
                            else (
                                ["V", "H", "VH", "HV"]
                                if orientation == 37 and angle >= 1e-3
                                else ["V", "H"]
                            )
                        )
                        for polarization in polarizations:
                            loaded.tx_array = rt.PlanarArray(
                                num_rows=1,
                                num_cols=1,
                                vertical_spacing=0.5,
                                horizontal_spacing=0.5,
                                pattern="iso",
                                polarization=polarization[0],
                            )
                            loaded.rx_array = rt.PlanarArray(
                                num_rows=1,
                                num_cols=1,
                                vertical_spacing=0.5,
                                horizontal_spacing=0.5,
                                pattern="iso",
                                polarization=polarization[-1],
                            )
                            began = time.perf_counter()
                            paths = solver(
                                loaded,
                                max_depth=1,
                                samples_per_src=50000,
                                max_num_paths_per_src=100000,
                                los=False,
                                specular_reflection=True,
                                diffuse_reflection=False,
                                refraction=False,
                                diffraction=False,
                                edge_diffraction=False,
                                seed=91,
                                synthetic_array=True,
                            )
                            b, tau = paths.cir(normalize_delays=False, out_type="numpy")
                            dr.sync_thread()
                            valid = np.flatnonzero(np.asarray(paths.valid).ravel())
                            assert len(valid) == 1, (
                                material_name,
                                angle,
                                orientation,
                                polarization,
                                len(valid),
                            )
                            index = valid[0]
                            actual_b = complex(b.ravel()[index])
                            actual_a = complex(
                                np.asarray(paths.a[0]).ravel()[index],
                                np.asarray(paths.a[1]).ravel()[index],
                            )
                            actual_delay = float(tau.ravel()[index])
                            point = np.asarray(paths.vertices).reshape(-1, 3)[index]
                            expected_b, expected_a, length, delay = path_coefficient(
                                [tx, shift, rx],
                                f,
                                rot @ [0, 1, 0],
                                layer,
                                polarization[0],
                                polarization[-1],
                            )
                            spreading = C / (4 * np.pi * f * length)
                            error_a = abs(actual_a - expected_a) / spreading
                            error_b = abs(actual_b - expected_b) / spreading
                            phase_budget = (
                                2e-5 + 4 * np.finfo(np.float32).eps * 2 * np.pi * f * actual_delay
                            )
                            phase_error = (
                                abs(actual_b - expected_a * np.exp(-2j * np.pi * f * actual_delay))
                                / spreading
                            )
                            budget = phase_budget + 2 * np.pi * f * abs(actual_delay - delay)
                            item = {
                                "material": material_name,
                                "angle_deg": angle,
                                "plane_rotation_deg": orientation,
                                "polarization": polarization,
                                "frequency_hz": f,
                                "tx_m": list(tx),
                                "rx_m": list(rx),
                                "reflection_point_m": point.tolist(),
                                "point_error_m": float(np.linalg.norm(point - shift)),
                                "length_m": length,
                                "actual_delay_s": actual_delay,
                                "expected_delay_s": delay,
                                "a_sionna": pair(actual_a),
                                "a_numpy": pair(expected_a),
                                "b_sionna": pair(actual_b),
                                "b_numpy": pair(expected_b),
                                "carrier_free_normalized_error": error_a,
                                "baseband_normalized_error": error_b,
                                "baseband_tolerance": float(budget),
                                "carrier_convention_normalized_error": phase_error,
                                "carrier_convention_tolerance": float(phase_budget),
                                "trace_extract_wall_s": time.perf_counter() - began,
                            }
                            report["cases"].append(item)
                            (out / "physics.json").write_text(
                                json.dumps(report, indent=2), encoding="utf-8"
                            )
                            item["strict_geometry_pass"] = bool(
                                item["point_error_m"] < 0.001
                                and abs(actual_delay - delay) * C < 0.001
                            )
                            item["strict_coefficient_pass"] = bool(
                                error_a < 2e-5 and error_b < budget and phase_error < phase_budget
                            )
                            item["scope"] = (
                                "grazing_diagnostic_excluded_from_reuse_domain"
                                if angle > 70
                                else "verified_domain_gate"
                            )
                            if angle <= 70:
                                assert item["strict_geometry_pass"], item
                                assert item["strict_coefficient_pass"], item
            report["status"] = "passed"
            report["reuse_incidence_guard"] = (
                "cos(theta) >= 0.2; >=~78.46 degrees is numerically uncertain and forces FULL. 85-degree cases remain diagnostics, not a passed geometry claim."
            )
    except Exception as exc:
        report["status"] = "failed"
        report["error"] = repr(exc)
        raise
    finally:
        (out / "physics.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(out, report["status"], len(report["cases"]), flush=True)


if __name__ == "__main__":
    main()
