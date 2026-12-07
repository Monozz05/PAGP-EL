"""CPU-only synthetic solver callbacks are TEST FIXTURES, never research evidence.

Separate scripts/phase3_validate.py exercises actual Sionna CUDA recordings.
"""

import subprocess
import sys
import time
from copy import deepcopy
from pathlib import Path

import numpy as np
import pytest
from pydantic import ValidationError

from wave_twin.comparison import channel, compare_frames, compatible
from wave_twin.contracts import PropagationPath, SimulationFrame
from wave_twin.dynamic_contracts import DynamicFrame, pose_hash
from wave_twin.dynamic_scenes import dynamic_scene
from wave_twin.dynamic_storage import now
from wave_twin.electromagnetics import path_coefficient
from wave_twin.incremental import RefitEngine, link_summaries
from wave_twin.motion import state_at
from wave_twin.path_tracking import correspond
from wave_twin.research_contracts import MethodConfig, ResearchFrame, ResearchRequest
from wave_twin.research_scenarios import presets
from wave_twin.research_storage import commit_frame, create_run, read_frame, read_run, save_run
from wave_twin.static_engine import geometric_details
from wave_twin.storage import content_hash


@pytest.fixture(scope="module")
def scenarios():
    return {s.id: s for s in presets()}


def test_fixture_engine(
    scenario, method, identity="test-fixture", *, empty_indices=(), duplicate=False, wrong_run=False
):
    scenario = scenario.model_copy(deep=True)
    calls = []

    def synthetic_full(index):
        calls.append(index)
        entities, vehicles = state_at(scenario, index)
        paths = []
        if index not in empty_indices:
            tx = entities[0]
            for rx in entities[1:]:
                b, _, _, delay = path_coefficient(
                    [tx.position_m, rx.position_m], scenario.solver.frequency_hz
                )
                path = PropagationPath(
                    id=f"fixture-{rx.id}-{index}",
                    transmitter_id=tx.id,
                    receiver_id=rx.id,
                    vertices_m=[tx.position_m, rx.position_m],
                    interaction_object_ids=[],
                    kind="los",
                    state="computed",
                    delay_s=delay,
                    coefficient_real=b.real,
                    coefficient_imag=b.imag,
                )
                paths.append(path)
            if duplicate:
                paths.append(paths[0].model_copy(update={"id": "duplicate-fixture"}))
        frame = SimulationFrame(
            run_id="other-record" if wrong_run else identity,
            scene_id=scenario.scene_id,
            scene_sha256=scenario.scene_sha256,
            frame_index=index,
            simulation_time_s=index * scenario.clock.step_s,
            frequency_hz=scenario.solver.frequency_hz,
            provenance="sionna_rt",
            purpose="compatibility_fixture",
            entities=entities,
            paths=paths,
        )
        details = [geometric_details(p, [], {}) for p in paths]
        return DynamicFrame(
            scenario_sha256=content_hash(scenario),
            state_sha256=pose_hash(entities, vehicles),
            frame=frame,
            vehicle_poses=vehicles,
            path_details=details,
            links=link_summaries(paths, entities, 30),
            events=correspond(None, frame, details),
            timings_s={
                "geometry_update": 0,
                "full_trace_including_lazy_acceleration_update": 0,
                "extraction_validation_tracking": 0,
            },
            geometry_maximum_error_m=0,
            recorded_at=now(),
        )

    return RefitEngine(
        dynamic_scene(scenario.scene_id), scenario, method, identity, synthetic_full
    ), calls


test_fixture_engine.__test__ = False


def test_method_bounds_and_explicit_refresh_contracts(scenarios):
    for kwargs in [
        {"refresh_interval": 0},
        {"refresh_interval": 241},
        {"max_cache_entries": 5001},
        {"explicit_refresh_frames": [1, 1]},
    ]:
        with pytest.raises(ValidationError):
            MethodConfig(**kwargs)
    with pytest.raises(ValidationError):
        ResearchRequest(
            scenario=scenarios["p3-stationary-free"],
            method=MethodConfig(explicit_refresh_frames=[17]),
        )


@pytest.mark.parametrize("method", ["REFIT", "DISTANCE"])
def test_cache_reconstructs_geometry_coefficients_and_periodic_calls(scenarios, method):
    engine, calls = test_fixture_engine(
        scenarios["p3-moving-free"], MethodConfig(id=method, refresh_interval=8)
    )
    frames = [engine.compute(i) for i in range(17)]
    assert calls == [0, 8, 16]
    assert sum(f.accounting.validated_reused_paths for f in frames) == 28
    assert frames[0].frame.paths[0].vertices_m != frames[1].frame.paths[0].vertices_m
    assert frames[1].path_audits[0].age_frames == 1 and frames[8].path_audits[0].age_frames == 0
    for frame in frames:
        for path in frame.frame.paths:
            b = path_coefficient(path.vertices_m, frame.frame.frequency_hz)[0]
            assert complex(path.coefficient_real, path.coefficient_imag) == pytest.approx(
                b, rel=1e-10
            )
    with pytest.raises(ValueError, match="contiguous"):
        engine.compute(2)


def test_invalidated_los_is_not_automatically_rediscovered(scenarios):
    scenario = scenarios["p3-los-obstruction"]
    engine, calls = test_fixture_engine(
        scenario, MethodConfig(refresh_interval=None), empty_indices=range(6, 11)
    )
    frames = [engine.compute(i) for i in range(17)]
    assert calls == [0]
    assert frames[6].accounting.invalidated_paths == 1
    assert not frames[6].frame.paths and not frames[16].frame.paths
    assert frames[16].accounting.completeness == "cached_topologies_only_births_may_be_missing"
    engine, calls = test_fixture_engine(
        scenario, MethodConfig(refresh_interval=4), empty_indices=range(6, 11)
    )
    periodic = [engine.compute(i) for i in range(17)]
    assert calls == [0, 4, 8, 12, 16]
    assert not periodic[11].frame.paths and periodic[12].frame.paths


def test_empty_initial_cache_does_not_leak_new_reference_paths(scenarios):
    engine, calls = test_fixture_engine(
        scenarios["p3-los-birth"], MethodConfig(refresh_interval=None), empty_indices=range(4)
    )
    frames = [engine.compute(i) for i in range(17)]
    assert calls == [0] and all(not f.frame.paths for f in frames)


def test_explicit_safeguard_unsupported_ambiguity_and_capacity_accounting(scenarios):
    engine, calls = test_fixture_engine(
        scenarios["p3-stationary-free"],
        MethodConfig(refresh_interval=None, explicit_refresh_frames=[2]),
    )
    for i in range(4):
        engine.compute(i)
    assert calls == [0, 2]
    engine, calls = test_fixture_engine(
        scenarios["p3-los-obstruction"],
        MethodConfig(refresh_interval=None, refresh_on_invalidation=True),
        empty_indices=range(6, 11),
    )
    frames = [engine.compute(i) for i in range(7)]
    assert calls == [0, 6] and frames[-1].accounting.validated_reused_paths == 0
    assert "configured_invalidation_safeguard" in frames[-1].accounting.refresh_reasons
    broad = scenarios["p3-stationary-free"].model_copy(deep=True)
    broad.solver.max_depth = 2
    engine, calls = test_fixture_engine(broad, MethodConfig())
    for i in range(3):
        engine.compute(i)
    assert calls == [0, 1, 2]
    engine, calls = test_fixture_engine(
        scenarios["p3-stationary-free"], MethodConfig(), duplicate=True
    )
    first, second = engine.compute(0), engine.compute(1)
    assert calls == [0, 1] and first.accounting.uncertain_paths == 1
    assert "duplicate_physical_face_topology" in second.accounting.refresh_reasons
    engine, calls = test_fixture_engine(
        scenarios["p3-moving-free"], MethodConfig(max_cache_entries=1)
    )
    assert engine.compute(0).accounting.cache_after == 1
    assert "cache_capacity_exceeded_requires_full" in engine.compute(1).accounting.refresh_reasons


def test_cache_configuration_reset_and_owned_full_callback(scenarios):
    engine, _ = test_fixture_engine(scenarios["p3-stationary-free"], MethodConfig())
    engine.compute(0)
    engine.scenario.solver.frequency_hz = 2e9
    with pytest.raises(ValueError, match="configuration changed"):
        engine.compute(1)
    assert not engine.cache
    engine, _ = test_fixture_engine(scenarios["p3-stationary-free"], MethodConfig(), wrong_run=True)
    with pytest.raises(ValueError, match="owned run"):
        engine.compute(0)


def recorded_fixture(scenario, method, root, identity):
    run = create_run(identity, ResearchRequest(scenario=scenario, method=method), root)
    engine, _ = test_fixture_engine(scenario, method, identity)
    frame = engine.compute(0)
    commit_frame(run, frame, time.perf_counter(), root)
    save_run(run, root)
    return run, frame


def test_research_integrity_partial_replay_and_timing(tmp_path, scenarios):
    run, frame = recorded_fixture(
        scenarios["p3-stationary-free"], MethodConfig(), tmp_path, "partial-fixture"
    )
    run.state = "cancelled"
    save_run(run, tmp_path)
    assert read_frame(run.id, 0, tmp_path) == frame
    timing = read_run(run.id, tmp_path).frames[0].timings_s
    assert (
        timing["frame_end_to_end"]
        >= timing["frame_compute_and_write"]
        >= timing["serialization_and_atomic_frame_write"]
        >= 0
    )
    with pytest.raises(ValueError):
        read_frame(run.id, 1, tmp_path)
    invalid = frame.model_dump()
    invalid["path_audits"][0]["coefficient_source"] = "numpy_physics"
    with pytest.raises(ValidationError):
        ResearchFrame.model_validate(invalid)
    path = tmp_path / run.id / "frames/00000.json"
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="checksum"):
        read_frame(run.id, 0, tmp_path)


def test_channel_convention_matching_order_and_compatibility(tmp_path, scenarios):
    scenario = scenarios["p3-moving-free"]
    ref, r = recorded_fixture(scenario, MethodConfig(id="FULL"), tmp_path, "ref-fixture")
    met, m = recorded_fixture(scenario, MethodConfig(id="REFIT"), tmp_path, "method-fixture")
    m.frame.paths.reverse()
    m.path_audits.reverse()
    result = compare_frames(r, m, ref, met)
    assert result.path_precision.value == 1 and result.path_recall.value == 1
    assert result.matched_coefficient_nmse.value == 0
    assert result.aggregate_channel_nmse.value == 0
    paths = r.frame.paths
    assert channel(paths, [0])[0] == sum(
        complex(p.coefficient_real, p.coefficient_imag) for p in paths
    )
    expected = sum(
        complex(p.coefficient_real, p.coefficient_imag) * np.exp(-2j * np.pi * 1e6 * p.delay_s)
        for p in paths
    )
    assert channel(paths, [1e6])[0] == pytest.approx(expected)
    other = met.model_copy(deep=True)
    other.scenario.solver.seed += 1
    with pytest.raises(ValueError, match="Incompatible"):
        compatible(ref, other)
    with pytest.raises(ValueError, match="same authoritative"):
        compare_frames(r, m.model_copy(update={"state_sha256": "0" * 64}), ref, met)


def test_missing_paths_and_zero_energy_are_not_reported_as_perfect_matches(tmp_path, scenarios):
    scenario = scenarios["p3-stationary-free"]
    ref, r = recorded_fixture(scenario, MethodConfig(id="FULL"), tmp_path, "reference-fixture")
    met, m = recorded_fixture(scenario, MethodConfig(id="REFIT"), tmp_path, "method-fixture")
    m = deepcopy(m)
    m.frame.paths = []
    m.path_audits = []
    m.path_details = []
    missing = compare_frames(r, m, ref, met)
    assert missing.path_recall.value == 0 and missing.aggregate_channel_nmse.value == 1
    assert missing.path_precision.value is None and missing.matched_coefficient_nmse.value is None
    assert missing.unmatched_reference_energy_ratio.value == 1
    assert missing.links[0].coherent_power_error_db.value is None
    r.frame.paths = []
    r.path_audits = []
    r.path_details = []
    empty = compare_frames(r, m, ref, met)
    assert empty.aggregate_channel_nmse.value is None and empty.path_recall.value is None
    assert empty.links[0].reference_coherent_power_w == 0


def test_ambiguous_correspondence_is_not_arbitrarily_assigned(tmp_path, scenarios):
    scenario = scenarios["p3-stationary-free"]
    ref, r = recorded_fixture(scenario, MethodConfig(id="FULL"), tmp_path, "reference-fixture")
    met, m = recorded_fixture(scenario, MethodConfig(id="REFIT"), tmp_path, "method-fixture")
    m.frame.paths.append(m.frame.paths[0].model_copy(update={"id": "duplicate"}))
    m.path_audits.append(m.path_audits[0].model_copy(update={"path_id": "duplicate"}))
    result = compare_frames(r, m, ref, met)
    assert len(result.ambiguous_reference_path_ids) == 1
    assert len(result.ambiguous_method_path_ids) == 2
    assert not result.matched_paths and result.matched_coefficient_nmse.value is None


def test_worker_recording_access_guard_in_isolated_process(tmp_path):
    own = tmp_path / "own"
    other = tmp_path / "reference"
    own.mkdir()
    other.mkdir()
    (own / "run.json").write_text("own")
    (other / "run.json").write_text("reference")
    code = """
import sys
from pathlib import Path
from wave_twin.research_isolation import install_recording_guard
root=Path(sys.argv[1]);install_recording_guard(root,'own')
assert (root/'own/run.json').read_text()=='own'
try: (root/'reference/run.json').read_text()
except PermissionError: print('reference access denied')
else: raise AssertionError('reference leakage')
"""
    child = subprocess.run(
        [sys.executable, "-c", code, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert child.returncode == 0, child.stderr
    assert "reference access denied" in child.stdout
