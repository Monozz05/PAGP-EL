"""Dedicated native Sionna coverage worker. Lease precedes GPU imports."""

import argparse
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from wave_twin import coverage_storage as store
from wave_twin.contracts import EntityState, SceneManifest
from wave_twin.coverage_math import centers, power, statistics
from wave_twin.dynamic_storage import control
from wave_twin.lease import GpuBusyError, GpuLease
from wave_twin.storage import atomic_json


def compute(run, root):
    directory = root / run.id
    started = time.perf_counter()
    data = store.read_snapshot(run.id, root)
    c = run.config
    from wave_twin.static_engine import adapt_scene, gpu_snapshot

    manifest = SceneManifest.model_validate(data["scene"])
    config = SimpleNamespace(
        frequency_hz=c.frequency_hz,
        transmit_power_dbm=c.transmitters[0].power_dbm,
        entities=[
            EntityState(id=t.id, kind="transmitter", position_m=t.position_m)
            for t in c.transmitters
        ],
    )
    before = gpu_snapshot()
    import mitsuba as mi

    mi.set_variant("cuda_ad_mono_polarized")
    import drjit as dr
    import sionna.rt as rt

    dr.sync_thread()
    initialized = time.perf_counter()
    scene, _, error = adapt_scene(manifest, config, directory / "meshes")
    import drjit as dr

    for t in c.transmitters:
        scene.get(t.id).power_dbm = t.power_dbm
    if list(scene.transmitters) != [t.id for t in c.transmitters]:
        raise ValueError("Solver transmitter order differs from coverage contract")
    dr.sync_thread()
    setup = time.perf_counter()
    if control(directory).get("cancel"):
        return False
    run.state, run.stage = "running", "Native Sionna radio-map solver (indeterminate)"
    store.save_run(run, root)
    settings = dict(
        center=[*c.center_m, c.height_m],
        orientation=[0, 0, 0],
        size=list(c.size_m),
        cell_size=[c.cell_size_m] * 2,
        samples_per_tx=c.samples_per_tx,
        max_depth=c.max_depth,
        seed=c.seed,
        los=c.los,
        specular_reflection=c.specular_reflection,
        diffuse_reflection=False,
        refraction=False,
        diffraction=False,
        edge_diffraction=False,
        rr_depth=-1,
    )
    solve_started = time.perf_counter()
    rm = rt.RadioMapSolver()(scene, **settings)
    dr.eval(rm.path_gain)
    dr.sync_thread()
    solved = time.perf_counter()
    gain = np.asarray(rm.path_gain).copy().astype("<f4")
    rss = np.asarray(rm.rss).copy()
    coordinates = np.asarray(rm.cell_centers).copy()
    dr.sync_thread()
    if gain.shape != (len(c.transmitters), *c.grid()):
        raise ValueError("Unexpected solver array shape")
    np.testing.assert_allclose(coordinates, centers(c), atol=3e-5, rtol=0)
    for i, t in enumerate(c.transmitters):
        np.testing.assert_allclose(rss[i], power(gain[i], t.power_dbm), rtol=2e-6, atol=0)
    extracted = time.perf_counter()
    if control(directory).get("cancel"):
        return False
    finite = np.isfinite(gain) & (gain >= 0)
    status = np.where(~finite, 2, np.where(gain > 0, 0, 1)).astype("u1")
    from wave_twin.coverage_mask import outdoor_mask

    outdoor = outdoor_mask(coordinates, c.cell_size_m, data["view"]["objects"])
    inside = (np.abs(coordinates[:, :, 0] - c.center_m[0]) <= c.size_m[0] / 2) & (
        np.abs(coordinates[:, :, 1] - c.center_m[1]) <= c.size_m[1] / 2
    )
    stats = {}
    for i, t in enumerate(c.transmitters):
        stats[t.id] = {
            "all": statistics(power(gain[i], t.power_dbm), inside, c.cell_size_m**2),
            "outdoor": statistics(power(gain[i], t.power_dbm), inside & outdoor, c.cell_size_m**2),
        }
    prepared = time.perf_counter()
    np.savez_compressed(
        directory / "arrays.npz",
        gain=gain,
        status=status,
        centers=coordinates,
        outdoor=outdoor,
        inside=inside,
    )
    gain.tofile(directory / "gain.f32")
    status.tofile(directory / "status.u8")
    (outdoor.astype("u1") + 2 * inside.astype("u1")).tofile(directory / "mask.u8")
    files = {
        name: dict(
            bytes=(directory / name).stat().st_size,
            sha256=store.digest((directory / name).read_bytes()),
        )
        for name in ["arrays.npz", "gain.f32", "status.u8", "mask.u8"]
    }
    stored = time.perf_counter()
    metadata = dict(
        schema_version="7.0",
        id=run.id,
        cache_key=run.cache_key,
        config=c.model_dump(mode="json"),
        source=data["source"],
        scene_sha256=data["scene_sha256"],
        geometry_sha256=data["geometry_sha256"],
        solver_versions=data["solver_versions"],
        shape=list(gain.shape),
        grid=dict(
            rows=c.grid()[0],
            cols=c.grid()[1],
            effective_size_m=[c.grid()[1] * c.cell_size_m, c.grid()[0] * c.cell_size_m],
            orientation_rad=[0, 0, 0],
            row_direction="north",
            column_direction="east",
            binary="little-endian float32 transmitter,row,column C order",
        ),
        settings=settings,
        files=files,
        statistics=stats,
        geometry_adapter_max_error_m=error,
        validity={
            "0": "positive estimate",
            "1": "zero estimate; sampling coverage unknown; logarithm undefined",
            "2": "numerical failure",
            "hit_counts": "unavailable in public API",
        },
        timings_s=dict(
            worker_runtime_initialization=initialized - started,
            scene_setup=setup - initialized,
            authoritative_snapshot_preparation=run.preparation_time_s,
            scene_setup_and_initialization=setup - started,
            solver=solved - solve_started,
            extraction=extracted - solved,
            masks_statistics=prepared - extracted,
            serialization_storage=stored - prepared,
            total=stored - started,
        ),
        gpu_before=before,
        gpu_after=gpu_snapshot(),
        assumptions=[
            (
                "Native Sionna noncoherent cell-average gain; ideal "
                "polarization-matched receiver, not vertical point receiver"
            ),
            (
                "Outdoor mask excludes any building footprint intersection regardless "
                "of height; analysis choice only"
            ),
            "No hit-count confidence; zero estimate is not evidence of physical absence",
            "No SINR/noise/network model",
            "No incremental CUDA acceleration claim",
        ],
    )
    atomic_json(directory / "result.json", metadata)
    (directory / "result.sha256").write_text(store.digest((directory / "result.json").read_bytes()))
    return True


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run-id", required=True)
    p.add_argument("--root", type=Path, default=store.RUNS)
    a = p.parse_args()
    run = store.read_run(a.run_id, a.root)
    directory = a.root / run.id
    if run.state != "pending" or (directory / "result.json").exists():
        raise ValueError("Coverage workers cannot overwrite an existing execution")
    try:
        run.state, run.stage = "initializing", "Waiting for machine GPU lease"
        store.save_run(run, a.root)
        deadline = time.monotonic() + 600
        while True:
            if control(directory).get("cancel"):
                run.state, run.stage = "cancelled", "Cancelled while waiting"
                store.save_run(run, a.root)
                return
            try:
                with GpuLease():
                    run.stage = "Initializing coverage scene"
                    store.save_run(run, a.root)
                    success = compute(run, a.root)
                break
            except GpuBusyError:
                if time.monotonic() > deadline:
                    raise
                time.sleep(0.25)
        run.state = "completed" if success else "cancelled"
        run.stage = (
            "Saved immutable radio map" if success else "Cancelled after native solver boundary"
        )
        store.save_run(run, a.root)
    except Exception as exc:
        run.state, run.stage, run.error = "failed", "Coverage worker failed", str(exc)
        store.save_run(run, a.root)
        raise


if __name__ == "__main__":
    main()
