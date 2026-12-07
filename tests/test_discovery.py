"""Independent controlled fixtures. Synthetic FULL callbacks remain test-only."""

from copy import deepcopy

import numpy as np
import pytest
from test_research import test_fixture_engine
from test_topology import fixture

from wave_twin.discovery import SplitVisibility, SurfaceCatalogue
from wave_twin.dynamic_scenes import dynamic_scene
from wave_twin.motion import state_at, vehicle_mesh
from wave_twin.research_contracts import DiscoverConfig, ResearchFrame, ResearchRequest
from wave_twin.research_scenarios import presets
from wave_twin.topology import SurfaceIndex, Visibility, reconstruct


def catalogue_fixture():
    scene, solver, index, topology = fixture()
    return (
        scene,
        solver,
        SurfaceCatalogue(index, {"concrete": "concrete"}, solver.frequency_hz),
        topology,
    )


def test_independent_los_birth_and_restoration_without_refresh():
    scenarios = {s.id: s for s in presets()}
    for key, initial_empty, restore_index in [
        ("p3-los-birth", (0,), 4),
        ("p3-los-obstruction", (), 11),
    ]:
        engine, calls = test_fixture_engine(
            scenarios[key], DiscoverConfig(refresh_interval=None), empty_indices=initial_empty
        )
        frames = [engine.compute(i) for i in range(17)]
        assert calls == [0]
        born = frames[restore_index]
        assert len(born.frame.paths) == 1 and born.frame.paths[0].state == "discovered"
        audit = born.path_audits[0]
        assert audit.coefficient_source == "numpy_physics"
        assert audit.discovery.discovery_type == ("new_los" if initial_empty else "restored")
        assert frames[restore_index + 1].frame.paths[0].state == "reused"
        assert frames[restore_index + 1].discovery.duplicate_candidates == 1
        assert sum(f.accounting.full_solver_calls for f in frames) == 1


def test_reflection_candidate_geometry_and_material_independent_of_cached_paths():
    scene, solver, catalogue, _ = catalogue_fixture()
    found, stats, _, reasons = catalogue.search(
        solver.entities,
        Visibility(scene.meshes),
        DiscoverConfig(search_mode="exhaustive"),
        solver,
        "test",
        1,
    )
    assert not reasons
    reflection = next(c for c in found if c.topology.surface_ids)
    assert np.allclose(reflection.geometry.vertices[1], [0, 0, 2])
    assert stats.accepted_candidates == 2
    assert reflection.geometry.reason == "inside_connected_planar_face"
    assert abs(reflection.coefficient) > 0


@pytest.mark.parametrize("position", [(5, -5, 7.5), (4, -5, 7.5), (6, -5, 7.5)])
def test_seam_discovery_has_one_physical_reflection(position):
    scene, solver, catalogue, _ = catalogue_fixture()
    solver.entities[0].position_m = (-5, -5, 7.5)
    solver.entities[1].position_m = position
    found, stats, _, _ = catalogue.search(
        solver.entities, Visibility(scene.meshes), DiscoverConfig(), solver, "test", 1
    )
    assert len([p for p in found if p.topology.surface_ids]) == 1
    assert stats.duplicate_candidates == 0


def test_filtered_matches_exhaustive_for_controlled_and_urban_queries():
    scene, solver, catalogue, _ = catalogue_fixture()
    setups = [(scene.meshes, solver, catalogue)]
    s = next(s for s in presets() if s.id == "p3-urban-reflections")
    city = dynamic_scene(s.scene_id)
    cat = SurfaceCatalogue(
        SurfaceIndex(city.scene.meshes, s.scene_sha256),
        {m.id: m.radio_model for m in city.scene.materials},
        s.solver.frequency_hz,
    )
    setups.append((city.scene.meshes, s.solver, cat))
    rng = np.random.default_rng(912)
    for meshes, solver, cat in setups:
        visibility = Visibility(meshes)
        for _ in range(8):
            entities = deepcopy(solver.entities)
            for entity in entities:
                entity.position_m = tuple(np.asarray(entity.position_m) + rng.uniform(-2, 2, 3))
            full, _, _, reason_full = cat.search(
                entities, visibility, DiscoverConfig(search_mode="exhaustive"), solver, "test", 1
            )
            filtered, stats, _, reason_filtered = cat.search(
                entities, visibility, DiscoverConfig(search_mode="filtered"), solver, "test", 1
            )
            assert {p.topology.id for p in full} == {p.topology.id for p in filtered}
            assert set(reason_full) == set(reason_filtered)
            assert all(
                np.isclose(a.coefficient, b.coefficient)
                for a, b in zip(
                    sorted(full, key=lambda p: p.topology.id),
                    sorted(filtered, key=lambda p: p.topology.id),
                    strict=True,
                )
            )
            assert stats.reconstruction_attempts <= stats.surfaces_considered


def test_bounded_ranking_truncation_los_independent_and_repeatability():
    scene, solver, cat, _ = catalogue_fixture()
    visibility = Visibility(scene.meshes)
    config = DiscoverConfig(search_mode="bounded", candidate_budget=0)
    a, stats, _, _ = cat.search(solver.entities, visibility, config, solver, "one", 1)
    assert len(a) == 1 and not a[0].topology.surface_ids
    assert stats.budget_truncated and stats.truncated_candidates == 1 and stats.los_attempts == 1
    config.candidate_budget = 1
    a, stats, _, _ = cat.search(solver.entities, visibility, config, solver, "one", 1)
    b, again, _, _ = cat.search(solver.entities, visibility, config, solver, "two", 1)
    assert [p.topology.id for p in a] == [p.topology.id for p in b]
    assert [p.rank for p in a] == [p.rank for p in b]
    assert not stats.budget_truncated and stats.model_dump() == again.model_dump()


def test_grazing_and_unverified_material_force_explicit_fallback_reasons():
    scene, solver, cat, _ = catalogue_fixture()
    solver.entities[0].position_m = (-10, -0.5, 2)
    solver.entities[1].position_m = (10, -0.5, 2)
    found, stats, _, reasons = cat.search(
        solver.entities, Visibility(scene.meshes), DiscoverConfig(), solver, "test", 1
    )
    assert "near_grazing_outside_verified_reuse_domain" in reasons
    assert all(not c.topology.surface_ids for c in found)
    solver.entities[0].position_m = (-5, -5, 2)
    solver.entities[1].position_m = (5, -5, 2)
    cat.materials["concrete"] = "unknown"
    _, stats, _, reasons = cat.search(
        solver.entities, Visibility(scene.meshes), DiscoverConfig(), solver, "test", 1
    )
    assert stats.unsupported_candidates == 1 and reasons


def test_split_static_visibility_matches_combined_for_dynamic_states():
    s = next(s for s in presets() if s.id == "p3-reflection-blocker")
    scene = dynamic_scene(s.scene_id)
    cat = SurfaceCatalogue(
        SurfaceIndex(scene.scene.meshes, s.scene_sha256),
        {m.id: m.radio_model for m in scene.scene.materials},
        s.solver.frequency_hz,
    )
    static = Visibility(scene.scene.meshes)
    for i in range(17):
        entities, poses = state_at(s, i)
        dynamic = [vehicle_mesh(v, p) for v, p in zip(s.vehicles, poses, strict=True)]
        split = SplitVisibility(static, Visibility(dynamic))
        combined = Visibility([*scene.scene.meshes, *dynamic])
        for surface in [None, *cat.surfaces]:
            t = cat.topology(entities[0], entities[1], surface, "test", i)
            a, b = reconstruct(t, entities, cat.index), reconstruct(t, entities, cat.index)
            assert split.validate(a).status == combined.validate(b, brute_force=True).status


def test_budget_and_method_contract_preserves_old_hashes():
    from wave_twin.research_storage import RUNS, read_frame, read_run

    for p in sorted(RUNS.glob("p3-stationary-free-*/run.json")):
        run = read_run(p.parent.name)
        read_frame(run.id, 1)
    with pytest.raises(ValueError):
        DiscoverConfig(candidate_budget=-1)
    s = next(s for s in presets() if s.id == "p3-moving-free")
    request = ResearchRequest.model_validate(
        {"scenario": s.model_dump(), "method": DiscoverConfig().model_dump()}
    )
    assert request.method.id == "DISCOVER"
    engine, calls = test_fixture_engine(s, DiscoverConfig(refresh_interval=4))
    frames = [engine.compute(i) for i in range(5)]
    assert calls == [0, 4]
    assert frames[0].discovery.search_skipped_reason.startswith("mandatory_full")
    assert frames[4].accounting.validated_reused_paths == 0
    assert frames[1].discovery.duplicate_candidates == 2
    ResearchFrame.model_validate_json(frames[1].model_dump_json())


def test_bounded_history_expiration_and_cache_reset():
    s = next(s for s in presets() if s.id == "p3-los-obstruction")
    engine, _ = test_fixture_engine(
        s, DiscoverConfig(refresh_interval=None, inactive_history_frames=1)
    )
    frames = [engine.compute(i) for i in range(17)]
    assert sum(f.discovery.history_evictions for f in frames) > 0
    assert frames[11].path_audits[0].discovery.discovery_type == "new_los"
    assert "Bounded observed history" in frames[11].path_audits[0].discovery.history_scope
    engine.method.candidate_budget = 3
    with pytest.raises(ValueError, match="configuration changed"):
        engine.compute(17)
    assert not engine.cache


def test_genuine_birth_events_and_explicit_refit_comparison():
    from wave_twin.comparison import compatible
    from wave_twin.discovery_metrics import recording_events
    from wave_twin.research_storage import RUNS, read_frame, read_run

    ref = read_run("p4-baseline-los-birth-full-20261206T175955Z")
    method = read_run(sorted(RUNS.glob("p4-smoke-p3-los-birth-*/run.json"))[-1].parent.name)
    rows = recording_events(
        [read_frame(ref.id, i) for i in range(17)],
        [read_frame(method.id, i) for i in range(17)],
        ref,
        method,
    )
    assert len(rows["events"]) == 1
    assert rows["events"][0]["reference_frame"] == 4
    assert rows["events"][0]["delay_frames"] == 0
    assert rows["birth_recall_at_event"]["value"] == 1
    assert rows["discovery_precision"]["value"] == 1
    refit = read_run("p4-baseline-los-birth-refit-off-20261206T175955Z")
    with pytest.raises(ValueError, match="must use FULL"):
        compatible(refit, method)
    compatible(refit, method, "REFIT")
    compared = recording_events(
        [read_frame(refit.id, i) for i in range(17)],
        [read_frame(method.id, i) for i in range(17)],
        refit,
        method,
        "REFIT",
    )
    assert compared["reference_kind"] == "REFIT"
    assert compared["discovery_precision"]["value"] == 0
    assert compared["birth_recall_at_event"]["value"] is None


def test_genuine_finite_reflection_birth_coefficient_and_restoration():
    from wave_twin.electromagnetics import itu_slab, path_coefficient
    from wave_twin.research_storage import RUNS, read_frame, read_run

    run = read_run(sorted(RUNS.glob("p4-smoke-p4-reflection-entry-*/run.json"))[-1].parent.name)
    frames = [read_frame(run.id, i) for i in range(17)]
    discovered = [(f, p) for f in frames for p in f.frame.paths if p.state == "discovered"]
    assert len(discovered) == 1
    f, p = discovered[0]
    assert f.frame.frame_index == 7 and p.kind == "specular"
    b = path_coefficient(
        p.vertices_m, f.frame.frequency_hz, [0, -1, 0], itu_slab("concrete", f.frame.frequency_hz)
    )[0]
    assert complex(p.coefficient_real, p.coefficient_imag) == b
    assert all(f.accounting.full_solver_calls == 0 for f in frames[1:])


def test_genuine_reflected_restoration_and_budget_miss_are_explicit():
    from wave_twin.discovery_metrics import recording_events
    from wave_twin.research_storage import read_frame, read_run

    stamp = "20261206T181430Z"
    run = read_run(f"p4-p4-reflection-restoration-discover-filtered-r0-{stamp}")
    frames = [read_frame(run.id, i) for i in range(17)]
    restored = [f for f in frames if f.discovery.restored_paths]
    assert len(restored) == 1
    assert restored[0].frame.paths[0].kind == "specular"
    assert restored[0].path_audits[0].discovery.discovery_type == "restored"
    assert restored[0].accounting.full_solver_calls == 0
    ref = read_run(f"p4-p4-reflection-entry-full-r0-{stamp}")
    bounded = read_run(f"p4-p4-reflection-entry-discover-budget-0-r0-{stamp}")
    rf = [read_frame(ref.id, i) for i in range(17)]
    bf = [read_frame(bounded.id, i) for i in range(17)]
    events = recording_events(rf, bf, ref, bounded)
    assert events["unrecovered_episodes"] == 1
    assert events["events"][0]["delay_frames"] is None
    assert events["events"][0]["unavailable_reason"]
    assert all(f.discovery.budget_truncated for f in bf[7:])
    with pytest.raises(ValueError, match="starting at frame zero"):
        recording_events(rf[1:], bf[1:], ref, bounded)


def test_candidate_finite_surface_and_opposite_side_rejections():
    scene, solver, cat, _ = catalogue_fixture()
    for rx in [(50, -5, 2), (5, 5, 2)]:
        solver.entities[1].position_m = rx
        found, stats, _, reasons = cat.search(
            solver.entities,
            Visibility(scene.meshes),
            DiscoverConfig(search_mode="exhaustive"),
            solver,
            "fixture-reject",
            1,
        )
        assert not [p for p in found if p.topology.surface_ids]
        assert stats.rejected_candidates >= 1
        assert not reasons  # Ordinary invalid geometry needs no FULL fallback.


def test_discover_cache_capacity_fallback_does_not_count_discarded_reuse():
    s = next(s for s in presets() if s.id == "p3-moving-free")
    engine, calls = test_fixture_engine(
        s, DiscoverConfig(refresh_interval=None, max_cache_entries=1)
    )
    frames = [engine.compute(i) for i in range(3)]
    assert calls == [0, 1, 2]
    assert all(f.accounting.validated_reused_paths == 0 for f in frames)
    assert all(f.accounting.independently_discovered_paths == 0 for f in frames)
    assert all(f.discovery.inactive_history_size <= 1 for f in frames)
    assert any(f.discovery.history_evictions for f in frames)


def test_recorded_search_timing_and_fallback_output_accounting():
    from wave_twin.research_storage import read_frame, read_run

    for scenario in ("p4-urban-near-reflections", "p3-urban-reflections"):
        run = read_run(f"p4-{scenario}-discover-filtered-r0-20261206T181430Z")
        for i in range(17):
            f = read_frame(run.id, i)
            stages = sum(v for k, v in f.timings_s.items() if k.startswith("candidate_"))
            assert stages <= f.timings_s["discovery_total_including_cache_insertion"]
            assert f.timings_s["engine_frame_total"] <= run.frames[i].timings_s["frame_end_to_end"]
            if f.accounting.full_solver_calls:
                assert f.accounting.independently_discovered_paths == 0
                assert f.accounting.validated_reused_paths == 0
                assert all(p.state != "discovered" for p in f.frame.paths)
            if not f.discovery.search_performed:
                assert f.discovery.search_skipped_reason
                assert not f.discovery.reconstruction_attempts
