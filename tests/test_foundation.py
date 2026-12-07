import json
import subprocess
import sys

import numpy as np
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from wave_twin.api import create_app
from wave_twin.contracts import CompatibilityReport, Mesh, SceneManifest, SimulationFrame
from wave_twin.coordinates import enu_to_render, render_to_enu
from wave_twin.lease import GpuBusyError, GpuLease
from wave_twin.numerics import SPEED_OF_LIGHT_M_S, free_space_coefficient, segment_lengths
from wave_twin.storage import atomic_json, content_hash


def fixture_scene():
    return SceneManifest(
        id="unit",
        name="Explicit unit test fixture",
        kind="compatibility_fixture",
        origin=None,
        materials=[],
        meshes=[],
        provenance=dict(
            source="test", license="test", description="test", height_method="not_applicable"
        ),
    )


def test_coordinate_basis_and_handedness():
    basis = enu_to_render(np.eye(3))
    np.testing.assert_array_equal(basis, [[1, 0, 0], [0, 0, -1], [0, 1, 0]])
    assert np.linalg.det(basis) == 1


def test_coordinate_roundtrip_distance():
    points = np.random.default_rng(17).normal(size=(100, 3))
    np.testing.assert_allclose(render_to_enu(enu_to_render(points)), points)
    np.testing.assert_allclose(
        np.linalg.norm(enu_to_render(points), axis=1), np.linalg.norm(points, axis=1)
    )


@pytest.mark.parametrize("points", [[1, 2], [1, 2, float("nan")], [1, 2, float("inf")]])
def test_coordinates_reject_invalid(points):
    with pytest.raises(ValueError):
        enu_to_render(points)


def test_analytic_friis_and_phase():
    wavelength = 0.1
    coefficient = free_space_coefficient(10, SPEED_OF_LIGHT_M_S / wavelength)
    assert abs(coefficient) == pytest.approx(wavelength / (4 * np.pi * 10))
    assert coefficient.imag == pytest.approx(0, abs=1e-12)
    ratio = abs(coefficient / free_space_coefficient(20, SPEED_OF_LIGHT_M_S / wavelength)) ** 2
    assert ratio == pytest.approx(4)


@pytest.mark.parametrize("distance,frequency", [(0, 1), (-1, 1), (1, 0), (1, float("nan"))])
def test_reference_rejects_invalid(distance, frequency):
    with pytest.raises(ValueError):
        free_space_coefficient(distance, frequency)


def test_segment_reference():
    np.testing.assert_allclose(
        segment_lengths([[0, 0, 0], [1, 1, 1]], [[3, 4, 0], [1, 1, 1]]), [5, 0]
    )
    with pytest.raises(ValueError):
        segment_lengths([[1, 2, 3]], [[1, 2]])


def test_urban_origin_required():
    data = fixture_scene().model_dump()
    data["kind"] = "urban"
    with pytest.raises(ValidationError):
        SceneManifest.model_validate(data)


def test_contract_rejects_unknown_fields():
    data = fixture_scene().model_dump()
    data["invented"] = 1
    with pytest.raises(ValidationError):
        SceneManifest.model_validate(data)


@pytest.mark.parametrize("indices", [[[0, 1, 3]], [[0, 0, 1]], [[-1, 1, 2]]])
def test_mesh_indices(indices):
    with pytest.raises(ValidationError):
        Mesh(
            id="m",
            material_id="x",
            role="electromagnetic",
            vertices_m=[(0, 0, 0), (1, 0, 0), (0, 1, 0)],
            triangles=indices,
            provenance=fixture_scene().provenance,
        )


def test_canonical_hash_and_persistence(tmp_path):
    scene = fixture_scene()
    assert content_hash(scene) == content_hash(
        SceneManifest.model_validate_json(scene.model_dump_json())
    )
    changed = scene.model_copy(update={"name": "Changed"})
    assert content_hash(scene) != content_hash(changed)
    path = tmp_path / "nested" / "record.json"
    atomic_json(path, scene.model_dump(mode="json"))
    assert json.loads(path.read_text())["id"] == scene.id
    with pytest.raises(ValueError):
        atomic_json(tmp_path / "invalid.json", {"value": float("nan")})


def test_frame_rejects_missing_entities():
    with pytest.raises(ValidationError):
        SimulationFrame(
            run_id="test",
            scene_id="unit",
            scene_sha256="a" * 64,
            frame_index=0,
            simulation_time_s=0,
            frequency_hz=3.5e9,
            provenance="sionna_rt",
            purpose="compatibility_fixture",
            entities=[],
            paths=[
                dict(
                    id="p",
                    transmitter_id="tx",
                    receiver_id="rx",
                    vertices_m=[[0, 0, 0], [1, 0, 0]],
                    interaction_object_ids=[],
                    kind="los",
                    state="computed",
                    delay_s=1e-9,
                    coefficient_real=1,
                    coefficient_imag=0,
                )
            ],
        )


def test_api_missing_evidence_and_health(tmp_path):
    client = TestClient(create_app(tmp_path / "absent.json"))
    assert client.get("/api/health").json()["gpu_initialized_in_api"] is False
    response = client.get("/api/compatibility").json()
    assert response["report"] is None
    assert response["unavailable_reason"]


def test_api_rejects_corrupt_evidence(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text('{"fake": true}')
    assert TestClient(create_app(path)).get("/api/compatibility").status_code == 503


def test_imports_do_not_initialize_gpu():
    code = (
        "import sys; import wave_twin.api, wave_twin.cli; "
        "assert not any(x in sys.modules for x in ['cupy','mitsuba','drjit','sionna.rt'])"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_lease_excludes_other_process(tmp_path):
    lock = tmp_path / "gpu.lock"
    code = (
        "from pathlib import Path; from wave_twin.lease import GpuLease, GpuBusyError; "
        f"lease=GpuLease(Path({str(lock)!r})); "
        "\ntry: lease.__enter__()"
        "\nexcept GpuBusyError: raise SystemExit(23)"
        "\nraise SystemExit(0)"
    )
    with GpuLease(lock):
        result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        assert result.returncode == 23, result.stderr
    with GpuLease(lock):
        pass


def test_lease_released_on_process_death(tmp_path):
    lock = tmp_path / "gpu.lock"
    code = (
        "import os; from pathlib import Path; from wave_twin.lease import GpuLease; "
        f"lease=GpuLease(Path({str(lock)!r})); lease.__enter__(); os._exit(19)"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode == 19
    with GpuLease(lock):
        pass


def test_lease_released_on_exception(tmp_path):
    path = tmp_path / "gpu.lock"
    with pytest.raises(RuntimeError), GpuLease(path):
        raise RuntimeError("intentional test fixture")
    with GpuLease(path):
        with pytest.raises(GpuBusyError), GpuLease(path):
            pass


def test_report_binds_frame_to_exact_scene():
    scene = fixture_scene()
    frame = SimulationFrame(
        run_id="unit-test",
        scene_id=scene.id,
        scene_sha256=content_hash(scene),
        frame_index=0,
        simulation_time_s=0,
        frequency_hz=3.5e9,
        provenance="sionna_rt",
        purpose="compatibility_fixture",
        entities=[],
        paths=[],
    )
    data = dict(
        captured_at="unit-test",
        worker_pid=1,
        status="passed",
        packages={},
        checks=[dict(name="test", status="passed", detail="Explicit unit test")],
        scene=scene.model_dump(),
        frame=frame.model_dump(),
    )
    CompatibilityReport.model_validate(data)
    data["scene"]["name"] = "Different scene"
    with pytest.raises(ValidationError, match="scene hash"):
        CompatibilityReport.model_validate(data)


def test_report_cannot_hide_failed_checks():
    with pytest.raises(ValidationError, match="status"):
        CompatibilityReport(
            captured_at="test",
            worker_pid=1,
            status="passed",
            packages={},
            checks=[dict(name="test", status="failed", detail="Expected fixture")],
        )


def test_frame_rejects_stale_endpoints():
    data = dict(
        run_id="test",
        scene_id="unit",
        scene_sha256="a" * 64,
        frame_index=0,
        simulation_time_s=0,
        frequency_hz=3.5e9,
        provenance="sionna_rt",
        purpose="compatibility_fixture",
        entities=[
            dict(id="tx", kind="transmitter", position_m=[0, 0, 0]),
            dict(id="rx", kind="receiver", position_m=[2, 0, 0]),
        ],
        paths=[
            dict(
                id="p",
                transmitter_id="tx",
                receiver_id="rx",
                vertices_m=[[0, 0, 0], [1, 0, 0]],
                interaction_object_ids=[],
                kind="los",
                state="computed",
                delay_s=1e-9,
                coefficient_real=1,
                coefficient_imag=0,
            )
        ],
    )
    with pytest.raises(ValidationError, match="endpoints"):
        SimulationFrame.model_validate(data)
