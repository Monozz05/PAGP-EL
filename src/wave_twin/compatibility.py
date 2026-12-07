"""Explicit test fixtures only. Called exclusively by the leased worker."""

import os
from pathlib import Path

import numpy as np

from wave_twin.contracts import (
    EntityState,
    PropagationPath,
    Provenance,
    SceneManifest,
    SimulationFrame,
)
from wave_twin.numerics import SPEED_OF_LIGHT_M_S, free_space_coefficient, segment_lengths
from wave_twin.storage import content_hash


def check_cuda():
    # GPU import deliberately inside the worker-executed function.
    import cupy as cp

    rng = np.random.default_rng(91)
    start = rng.uniform(-1000, 1000, (8192, 3)).astype(np.float64)
    end = rng.uniform(-1000, 1000, (8192, 3)).astype(np.float64)
    end[0] = start[0]  # Include a zero-length segment.
    expected = segment_lengths(start, end)
    kernel = cp.RawKernel(
        (Path(__file__).parent / "kernels" / "segment_lengths.cu").read_text("utf-8"),
        "segment_lengths",
        options=("--std=c++17",),
        backend="nvrtc",
    )
    x, y = cp.asarray(start), cp.asarray(end)
    result = cp.empty(len(start), dtype=cp.float64)
    kernel(((len(start) + 255) // 256,), (256,), (x, y, result, np.int32(len(start))))
    cp.cuda.get_current_stream().synchronize()
    actual = cp.asnumpy(result)
    np.testing.assert_allclose(actual, expected, rtol=1e-12, atol=1e-10)
    return {
        "samples": len(start),
        "seed": 91,
        "max_absolute_error_m": float(np.max(np.abs(actual - expected))),
        "rtol": 1e-12,
        "atol_m": 1e-10,
        "runtime_version": cp.cuda.runtime.runtimeGetVersion(),
        "driver_version": cp.cuda.runtime.driverGetVersion(),
        "device": cp.cuda.runtime.getDeviceProperties(0)["name"].decode(),
        "kernel_backend": "NVRTC",
        "precision": "float64",
    }


def check_sionna():
    import drjit as dr
    import mitsuba as mi

    variant = "cuda_ad_mono_polarized"
    if variant not in mi.variants():
        raise RuntimeError(f"Required Mitsuba variant unavailable: {variant}")
    mi.set_variant(variant)
    import sionna.rt as rt

    if mi.variant() != variant:
        raise RuntimeError("Sionna did not retain the required CUDA variant")
    scene = rt.load_scene()
    scene.frequency = 3.5e9
    array_settings = dict(
        num_rows=1,
        num_cols=1,
        vertical_spacing=0.5,
        horizontal_spacing=0.5,
        pattern="iso",
        polarization="V",
    )
    scene.tx_array = rt.PlanarArray(**array_settings)
    scene.rx_array = rt.PlanarArray(**array_settings)
    tx = rt.Transmitter(name="tx", position=[0, 0, 1.5])
    rx = rt.Receiver(name="rx", position=[20, 0, 1.5])
    scene.add(tx)
    scene.add(rx)
    solver = rt.PathSolver(deterministic=True)
    errors = []
    saved = None
    for distance in (10.0, 40.0, 20.0):
        rx.position = [distance, 0, 1.5]
        paths = solver(
            scene,
            max_depth=0,
            los=True,
            specular_reflection=False,
            diffuse_reflection=False,
            refraction=False,
            samples_per_src=1000,
            max_num_paths_per_src=64,
            seed=91,
        )
        dr.sync_thread()
        coefficients, delays = paths.cir(normalize_delays=False, out_type="numpy")
        coefficients, delays = np.asarray(coefficients).reshape(-1), np.asarray(delays).reshape(-1)
        if coefficients.size != 1 or delays.size != 1 or abs(coefficients[0]) == 0:
            raise AssertionError("Expected exactly one nonzero free-space LOS path")
        coefficient, delay = complex(coefficients[0]), float(delays[0])
        expected = free_space_coefficient(distance, 3.5e9)
        np.testing.assert_allclose(delay, distance / SPEED_OF_LIGHT_M_S, rtol=1e-5, atol=1e-12)
        np.testing.assert_allclose(abs(coefficient), abs(expected), rtol=5e-4, atol=1e-10)
        # Float32 solver delays/carrier phase introduce small phase rounding error.
        np.testing.assert_allclose(coefficient, expected, rtol=2e-3, atol=1e-8)
        errors.append(abs(abs(coefficient) - abs(expected)) / abs(expected))
        saved = (coefficient, delay)

    manifest = SceneManifest(
        id="free-space-compatibility",
        name="Free-space compatibility fixture",
        kind="compatibility_fixture",
        origin=None,
        materials=[],
        meshes=[],
        provenance=Provenance(
            source="WAVE TWIN analytic test fixture",
            license="Project-authored test data",
            description="Empty space, isotropic aligned antennas, no geographic claim",
            height_method="not_applicable",
        ),
    )
    coefficient, delay = saved
    # Source/target coordinates are read back from the actual solver state.
    tx_position = tuple(float(x) for x in np.asarray(tx.position).reshape(3))
    rx_position = tuple(float(x) for x in np.asarray(rx.position).reshape(3))
    frame = SimulationFrame(
        run_id=f"compatibility-{os.getpid()}",
        scene_id=manifest.id,
        scene_sha256=content_hash(manifest),
        frame_index=0,
        simulation_time_s=0,
        frequency_hz=float(np.asarray(scene.frequency).reshape(-1)[0]),
        provenance="sionna_rt",
        purpose="compatibility_fixture",
        entities=[
            EntityState(id="tx", kind="transmitter", position_m=tx_position),
            EntityState(id="rx", kind="receiver", position_m=rx_position),
        ],
        paths=[
            PropagationPath(
                id="los-tx-rx",
                transmitter_id="tx",
                receiver_id="rx",
                vertices_m=[tx_position, rx_position],
                interaction_object_ids=[],
                kind="los",
                state="computed",
                delay_s=delay,
                coefficient_real=coefficient.real,
                coefficient_imag=coefficient.imag,
            )
        ],
    )
    return (
        {
            "variant": mi.variant(),
            "frequency_hz": float(np.asarray(scene.frequency).reshape(-1)[0]),
            "seed": 91,
            "deterministic": True,
            "distances_m": "10, 40, 20",
            "max_relative_amplitude_error": float(max(errors)),
            "delay_s_at_20m": delay,
            "path_gain_db_at_20m": float(20 * np.log10(abs(coefficient))),
            "amplitude_rtol": 5e-4,
            "complex_rtol": 2e-3,
            "scope": "LOS only; reflections, obstruction, coverage and urban geometry untested",
        },
        manifest,
        frame,
    )


def cleanup_gpu():
    """Synchronize before releasing ownership; process exit destroys CUDA contexts."""
    import sys

    failures = []
    cp = sys.modules.get("cupy")
    if cp is not None:
        try:
            cp.cuda.get_current_stream().synchronize()
            cp.get_default_memory_pool().free_all_blocks()
            cp.get_default_pinned_memory_pool().free_all_blocks()
        except Exception as exc:
            failures.append(f"CuPy cleanup: {exc}")
    dr = sys.modules.get("drjit")
    if dr is not None:
        try:
            dr.sync_thread()
            dr.flush_malloc_cache()
        except Exception as exc:
            failures.append(f"Dr.Jit cleanup: {exc}")
    if failures:
        raise RuntimeError("; ".join(failures))
