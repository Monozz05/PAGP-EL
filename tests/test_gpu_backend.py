"""CPU-only tests; GPU numerical probes run in a separately leased process."""

from copy import deepcopy
from types import SimpleNamespace

import numpy as np
import pytest

from wave_twin.gpu.backend import Backend
from wave_twin.gpu.contracts import ExecutionConfig
from wave_twin.gpu.visibility import BatchedVisibility, numpy_flags, resolve
from wave_twin.topology import Reconstruction, Visibility


def mesh(triangles):
    return SimpleNamespace(
        id="test-wall",
        role="electromagnetic",
        vertices_m=np.asarray(triangles).reshape(-1, 3),
        triangles=np.arange(len(triangles) * 3).reshape(-1, 3),
    )


@pytest.mark.parametrize("count", [0, 1, 8, 129])
def test_optimized_visibility_against_scalar(count):
    rng = np.random.default_rng(610)
    original = Visibility([mesh(rng.uniform(-5, 5, (count, 3, 3)))])
    for points in rng.uniform(-7, 7, (31, 2, 3)):
        candidate = Reconstruction("valid", "fixture", points.tolist())
        expected = original.validate(deepcopy(candidate))
        actual, _ = resolve(original, deepcopy(candidate), numpy_flags(original, points[None]))
        assert (actual.status, actual.reason, actual.blocker_object_id) == (
            expected.status,
            expected.reason,
            expected.blocker_object_id,
        )


def test_seam_coplanar_parallel_degenerate_and_endpoint():
    triangles = np.array(
        [[[0, 0, 0], [0, 2, 0], [0, 0, 2]], [[0, 2, 0], [0, 2, 2], [0, 0, 2]], [[8, 0, 0]] * 3],
        float,
    )
    reference = Visibility([mesh(triangles)])
    probes = [
        [[1, 1, 1], [-1, 1, 1]],
        [[0, 0.5, 0.5], [0, 1, 1]],
        [[1, 0, 0], [1, 1, 1]],
        [[-1, 0.5, 0.5], [0, 0.5, 0.5]],
        [[0, 0, 0], [0, 0, 0]],
    ]
    for points in probes:
        a = Reconstruction("valid", "fixture", points)
        expected = reference.validate(deepcopy(a))
        actual, _ = resolve(reference, a, numpy_flags(reference, np.array([points], float)))
        assert (actual.status, actual.reason) == (expected.status, expected.reason)
    a = Reconstruction(
        "valid",
        "fixture",
        probes[3],
        surface=SimpleNamespace(object_id="test-wall", primitives=[0, 1]),
    )
    assert (
        resolve(reference, a, numpy_flags(reference, np.array([probes[3]], float)))[0].status
        == "valid"
    )


def test_cuda_requires_lease_before_import():
    import sys

    before = set(sys.modules)
    with pytest.raises(RuntimeError, match="lease"):
        Backend(ExecutionConfig(backend="CUDA"))
    assert not any(m.startswith("cupy") for m in set(sys.modules) - before)


def test_capacity_nonfinite_and_explicit_cpu():
    backend = Backend(ExecutionConfig(max_pairs=1))
    view = BatchedVisibility([mesh(np.ones((2, 3, 3)))], backend)
    with pytest.raises(MemoryError, match="capacity"):
        backend.flags(view, np.zeros((1, 2, 3)))
    bad = Reconstruction("valid", "fixture", [[0, 0, 0], [np.nan, 0, 0]])
    assert view.validate(bad).status == "uncertain"
    assert backend.diagnostics(False).requested == "CPU"
    backend.close()


def test_telemetry_unavailable_and_throttle(monkeypatch):
    from wave_twin.gpu import telemetry

    monkeypatch.setattr(telemetry, "_sample", None)
    calls = []

    def unavailable(*args, **kwargs):
        calls.append(args)
        raise FileNotFoundError("fixture: no nvidia-smi")

    monkeypatch.setattr(telemetry.subprocess, "run", unavailable)
    a = telemetry.snapshot()
    b = telemetry.snapshot()
    assert a == b and len(calls) == 1
    assert a.memory_used_mb is None and a.unavailable


def test_gpu_api_cpu_only_and_bounded_reports(tmp_path):
    from fastapi.testclient import TestClient

    from wave_twin.api import create_app
    from wave_twin.gpu.reports import BenchmarkLibrary
    from wave_twin.gpu.telemetry import DeviceTelemetry

    with TestClient(create_app(jobs_root=tmp_path / "jobs")) as client:
        assert client.get("/api/health").status_code == 200
        DeviceTelemetry.model_validate(client.get("/api/research/gpu/telemetry").json())
        library = BenchmarkLibrary.model_validate(client.get("/api/research/gpu/benchmarks").json())
        assert all(len(r.points) <= 240 for r in library.reports)


def test_execution_separate_from_scientific_hash_and_old_recordings():
    from wave_twin.adaptive_scenarios import presets
    from wave_twin.research_contracts import ResearchRequest, SchedulerConfig
    from wave_twin.storage import content_hash

    a = ResearchRequest(
        scenario=presets()[0], method=SchedulerConfig(), execution=ExecutionConfig(backend="CPU")
    )
    b = a.model_copy(update={"execution": ExecutionConfig(backend="CUDA")})
    assert content_hash(a.method) == content_hash(b.method)
    assert content_hash(a.execution) != content_hash(b.execution)
    with pytest.raises(ValueError):
        ExecutionConfig(backend="AUTO")
    with pytest.raises(ValueError):
        ExecutionConfig(block_size=1025)
