"""Independent ideal-receiver reflected cell-average reference, not coherent SISO."""

import json, subprocess, sys
from pathlib import Path
from datetime import datetime, timezone
import numpy as np
from filelock import FileLock
from wave_twin import coverage_storage as store
from wave_twin.coverage_contracts import CoverageConfig, CoverageTx
from wave_twin.coverage_math import centers
from wave_twin.electromagnetics import itu_slab, reflection_operator, antenna_field, unit


def main():
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = Path("docs/phase7") / ("reflection-" + stamp)
    out.mkdir()
    c = CoverageConfig(
        scene_id="dynamic-reflection",
        center_m=(0, -10),
        size_m=(16, 12),
        cell_size_m=2,
        height_m=1.5,
        samples_per_tx=1000000,
        max_depth=1,
        transmitters=[CoverageTx(id="tx", position_m=(-5, -5, 6))],
    )
    identity = "p7-reflection-validated-" + stamp
    with FileLock(store.RUNS / ".supervisor.lock", timeout=0):
        store.create_run(identity, c)
        command = [sys.executable, "-m", "wave_twin.coverage_worker", "--run-id", identity]
        r = subprocess.run(command, capture_output=True, text=True, timeout=120)
        (out / "worker.log").write_text(r.stdout + r.stderr)
        assert r.returncode == 0
    grid = centers(c)
    reference = np.zeros(grid.shape[:2])
    direct = np.zeros_like(reference)
    tx = np.array(c.transmitters[0].position_m)
    image = tx * np.array([1, -1, 1])
    scale = (299792458 / 3.5e9 / (4 * np.pi)) ** 2
    material = itu_slab("concrete", 3.5e9)
    for row, col in np.ndindex(reference.shape):
        for ox in (np.arange(16) + 0.5) / 16 - 0.5:
            for oy in (np.arange(16) + 0.5) / 16 - 0.5:
                rx = grid[row, col] + [ox * 2, oy * 2, 0]
                point = image + (rx - image) * (-image[1] / (rx[1] - image[1]))
                ki = unit(point - tx)
                ko = unit(rx - point)
                gain = scale / np.sum((rx - tx) ** 2)
                direct[row, col] += gain / 256
                if -20 <= point[0] <= 20 and 0 <= point[2] <= 15:
                    field = reflection_operator(ki, ko, [0, 1, 0], material, 3.5e9) @ antenna_field(
                        ki
                    )
                    gain += (
                        scale
                        * np.sum(np.abs(field) ** 2)
                        / (np.linalg.norm(point - tx) + np.linalg.norm(rx - point)) ** 2
                    )
                reference[row, col] += gain / 256
    actual = store.arrays(identity)["gain"][0]
    result = dict(
        id=identity,
        command=command,
        exit_code=r.returncode,
        relative_rmse=float(np.sqrt(np.mean((actual - reference) ** 2)) / reference.mean()),
        relative_bias=float((actual - reference).mean() / reference.mean()),
        expected_reflected_gain_fraction=float((reference - direct).sum() / reference.sum()),
        model="Independent float64 air/concrete/air 0.1m slab, field norm ideal receiver, 16x16 cell quadrature; finite single plane",
    )
    np.savez_compressed(out / "reference.npz", total=reference, direct=direct, actual=actual)
    (out / "result.json").write_text(json.dumps(result, indent=2))
    print(result)
    assert result["relative_rmse"] < 0.05


if __name__ == "__main__":
    main()
