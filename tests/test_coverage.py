"""CPU contract/math/persistence validation. Fixtures are not scientific outputs."""

import subprocess
import sys
import time

import numpy as np
import pytest
from pydantic import ValidationError

from wave_twin import coverage_storage as store
from wave_twin.coverage_contracts import CoverageConfig, CoverageTx
from wave_twin.coverage_math import aggregate, cell_at, centers, logarithm, power, statistics
from wave_twin.dynamic_jobs import DynamicJobs
from wave_twin.storage import atomic_json


def fixture_config(**kwargs):
    return CoverageConfig(scene_id="dynamic-free-space", size_m=(21, 13), cell_size_m=2, **kwargs)


@pytest.mark.parametrize(
    "change",
    [
        {"size_m": (0, 2)},
        {"size_m": (1301, 2)},
        {"height_m": float("nan")},
        {"samples_per_tx": 5000000},
        {"max_depth": 2},
        {"source_kind": "research"},
        {"transmitters": [CoverageTx(id="t", position_m=(0, 0, 8))] * 2},
        {"source_run": "../escape"},
    ],
)
def test_limits(change):
    with pytest.raises(ValidationError):
        CoverageConfig(**change)


def test_asymmetric_coordinate_roundtrip():
    c = fixture_config(center_m=(7, -3))
    grid = centers(c)
    assert grid.shape == (7, 11, 3)
    np.testing.assert_equal(grid[0, 0], [-3, -9, 1.5])
    np.testing.assert_equal(grid[-1, -1], [17, 3, 1.5])
    for r, k in np.ndindex(grid.shape[:2]):
        assert cell_at(c, *grid[r, k, :2]) == (r, k)
    assert cell_at(c, 18, 4) is None


def test_units_aggregation_missing():
    g = np.array([[[1e-6, 0]], [[2e-6, 0]]])
    np.testing.assert_allclose(power(g[0], 30), g[0])
    np.testing.assert_allclose(power(g[0], 40), 10 * g[0])
    np.testing.assert_allclose(aggregate(g, [30, 30], "total"), [[3e-6, 0]])
    np.testing.assert_equal(aggregate(g, [30, 30], "assignment"), [[1, -1]])
    assert np.isnan(logarithm([0, -1, np.nan])).all()
    assert logarithm([1e-6], 1000)[0] == pytest.approx(-30)


def test_statistics_denominator():
    s = statistics(np.array([[1e-6, 0, np.nan, 9]]), np.array([[1, 1, 1, 0]], bool), 4, -40)
    assert s["eligible_cells"] == 3 and s["unavailable_cells"] == 1
    assert s["mean_linear_w"] == pytest.approx(0.5e-6)
    assert s["above_threshold_area_m2"] == 4
    assert s["percent_eligible_above"] == pytest.approx(100 / 3)


def test_snapshot_hash_immutable(tmp_path):
    c = fixture_config()
    r = store.create_run("fixture", c, tmp_path)
    original = store.read_snapshot(r.id, tmp_path)
    assert store.json_hash(original) == r.cache_key
    assert store.json_hash(store.snapshot(c.model_copy(update={"seed": 43}))) != r.cache_key
    with pytest.raises(FileExistsError):
        store.create_run("fixture", c, tmp_path)
    original["config"]["height_m"] = 10
    atomic_json(tmp_path / r.id / "snapshot.json", original)
    with pytest.raises(ValueError, match="checksum"):
        store.read_snapshot(r.id, tmp_path)


def test_result_checksum_rejects_corruption(tmp_path):
    run = store.create_run("fixture", fixture_config(), tmp_path)
    run.state = "completed"
    store.save_run(run, tmp_path)
    p = tmp_path / run.id / "gain.f32"
    p.write_bytes(b"fixture")
    atomic_json(
        tmp_path / run.id / "result.json",
        dict(
            cache_key=run.cache_key,
            files={"gain.f32": dict(bytes=7, sha256=store.digest(b"fixture"))},
        ),
    )
    (tmp_path / run.id / "result.sha256").write_text(
        store.digest((tmp_path / run.id / "result.json").read_bytes())
    )
    store.result(run.id, tmp_path)
    p.write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="Corrupt"):
        store.result(run.id, tmp_path)


def test_no_gpu_on_api_import():
    code = (
        "import sys; import wave_twin.api; "
        "assert not any(m in sys.modules for m in ['sionna.rt','mitsuba','drjit','cupy'])"
    )
    subprocess.run([sys.executable, "-c", code], check=True)


def test_interrupted_coverage_recovery(tmp_path):
    run = store.create_run("fixture", fixture_config(), tmp_path)
    run.state = "running"
    store.save_run(run, tmp_path)
    manager = DynamicJobs(tmp_path, storage=store, worker_module="wave_twin.coverage_worker")
    manager.start()
    try:
        assert manager.get(run.id).state == "failed"
    finally:
        manager.close()


def test_worker_exit_is_failure_and_queue_survives(tmp_path):
    manager = DynamicJobs(
        tmp_path, storage=store, command_factory=lambda _: [sys.executable, "-c", "exit(7)"]
    )
    manager.start()
    try:
        run = manager.submit(fixture_config())
        deadline = time.monotonic() + 10
        while (
            manager.get(run.id).state not in ("failed", "completed") and time.monotonic() < deadline
        ):
            time.sleep(0.05)
        assert manager.get(run.id).state == "failed"
    finally:
        manager.close()


def test_finished_worker_cannot_overwrite(tmp_path):
    run = store.create_run("fixture", fixture_config(), tmp_path)
    run.state = "completed"
    store.save_run(run, tmp_path)
    before = (tmp_path / run.id / "run.json").read_bytes()
    p = subprocess.run(
        [
            sys.executable,
            "-m",
            "wave_twin.coverage_worker",
            "--run-id",
            run.id,
            "--root",
            str(tmp_path),
        ],
        capture_output=True,
    )
    assert p.returncode != 0
    assert (tmp_path / run.id / "run.json").read_bytes() == before


def test_coplanar_source_and_surface_source_rejected():
    with pytest.raises(ValidationError, match="Measurement plane"):
        fixture_config(transmitters=[CoverageTx(id="tx", position_m=(0, 0, 1.5))])
    with pytest.raises(ValueError, match="electromagnetic face"):
        store.snapshot(
            CoverageConfig(
                scene_id="dynamic-reflection",
                transmitters=[CoverageTx(id="tx", position_m=(0, 0, 8))],
            )
        )
