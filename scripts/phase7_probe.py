"""Small genuine radio-map compatibility probe; isolated leased process only."""

import json
from datetime import datetime, timezone
import time
from pathlib import Path

import numpy as np

from wave_twin.lease import GpuLease


def main():
    output = Path("docs/phase7") / ("api-probe-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    output.mkdir(parents=True, exist_ok=False)
    with GpuLease():
        import mitsuba as mi

        mi.set_variant("cuda_ad_mono_polarized")
        import drjit as dr
        import sionna.rt as rt

        scene = rt.load_scene()
        scene.frequency = 3.5e9
        scene.tx_array = rt.PlanarArray(
            num_rows=1,
            num_cols=1,
            vertical_spacing=0.5,
            horizontal_spacing=0.5,
            pattern="iso",
            polarization="V",
        )
        scene.add(rt.Transmitter(name="probe-tx", position=[-3, 2, 8], power_dbm=30))
        start = time.perf_counter()
        result = rt.RadioMapSolver()(
            scene,
            center=[0, 0, 1.5],
            orientation=[0, 0, 0],
            size=[21, 13],
            cell_size=[2, 2],
            samples_per_tx=100000,
            max_depth=0,
            seed=42,
        )
        gain = np.asarray(result.path_gain)
        rss = np.asarray(result.rss)
        centers = np.asarray(result.cell_centers)
        dr.sync_thread()
        elapsed = time.perf_counter() - start
        assert gain.shape == (1, 7, 11), gain.shape
        assert np.all(np.isfinite(gain)) and np.all(gain >= 0)
        np.testing.assert_allclose(rss, gain, rtol=1e-6, atol=0)
        np.savez_compressed(output / "arrays.npz", path_gain=gain, rss_w=rss, centers=centers)
        report = dict(
            shape=list(gain.shape),
            centers_shape=list(centers.shape),
            positive_cells=int(np.count_nonzero(gain)),
            zero_cells=int(np.sum(gain == 0)),
            elapsed_solver_extraction_s=elapsed,
            requested_size_m=[21, 13],
            effective_size_m=[22, 14],
            seed=42,
            samples_per_tx=100000,
            power_w=1,
            rss_scaling_verified=True,
            validation_scope="API compatibility, not accuracy validation",
        )
        (output / "result.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report))


if __name__ == "__main__":
    main()
