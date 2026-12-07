"""Scheduler correctness fixtures; not scientific simulation evidence."""

import math

import pytest
from pydantic import ValidationError
from test_research import test_fixture_engine

from wave_twin.adaptive_contracts import RiskPolicy
from wave_twin.adaptive_scenarios import presets as adaptive_presets
from wave_twin.adaptive_scenarios import split
from wave_twin.research_contracts import ResearchFrame, ResearchRequest, SchedulerConfig
from wave_twin.research_scenarios import presets
from wave_twin.scheduling import allocate, normalized, risk_score
from wave_twin.storage import content_hash


def test_features_missing_nonfinite_and_score():
    assert normalized(None) == 1 and normalized(-2) == 0 and normalized(20, 2) == 1
    for value in (math.nan, math.inf):
        with pytest.raises(ValueError):
            normalized(value)
    with pytest.raises(ValueError):
        normalized(1, 0)
    assert risk_score({"a": 0.5, "b": 1}, {"a": 3, "b": 1}) == (0.625, {"a": 0.375, "b": 0.25})
    assert risk_score({"a": None}, {"a": 1})[0] == 1
    with pytest.raises(ValueError):
        risk_score({"a": 1}, {"a": -1})
    with pytest.raises(ValueError):
        risk_score({"a": 1}, {"b": 1})


def test_allocation_redistribution_caps_and_risk():
    args = (
        {"a": 20, "b": 20, "empty": 0},
        {"a": 1, "b": 0.1, "empty": 0},
        {"a": 0, "b": 0, "empty": 0},
        8,
        1,
        6,
    )
    a = allocate(*args, "ADAPT", 0)[0]
    fixed = allocate(*args, "ROUND_ROBIN", 0)[0]
    assert a == {"a": 6, "b": 2, "empty": 0} and fixed == {"a": 4, "b": 4, "empty": 0}
    assert allocate({"a": 1, "b": 10}, {"a": 1, "b": 0}, {"a": 0, "b": 0}, 8, 1, 6, "ADAPT", 0)[
        0
    ] == {"a": 1, "b": 6}
    assert allocate(*args, "ADAPT", 0) == allocate(*args, "ADAPT", 0)


@pytest.mark.parametrize("mode", ["ADAPT", "ROUND_ROBIN"])
def test_insufficient_budget_never_starves_low_risk(mode):
    last = {k: 0 for k in "abc"}
    seen = []
    for frame in range(1, 31):
        allocation, insufficient, _ = allocate(
            dict.fromkeys(last, 20),
            {"a": 1, "b": 0, "c": 0},
            {k: frame - v for k, v in last.items()},
            1,
            1,
            16,
            mode,
            frame,
        )
        assert insufficient and sum(allocation.values()) == 1
        chosen = next(k for k, v in allocation.items() if v)
        assert frame - last[chosen] <= 3
        last[chosen] = frame
        seen.append(chosen)
    assert {k: seen.count(k) for k in last} == dict.fromkeys(last, 10)


def fixture(method, scenario="p3-moving-free"):
    return test_fixture_engine(next(s for s in presets() if s.id == scenario), method)


def test_adapt_refresh_provenance_no_id_rename_churn_and_policy_identity():
    config = SchedulerConfig(policy=RiskPolicy(max_refresh_age=4, discretionary_refresh=False))
    engine, calls = fixture(config)
    frames = [engine.compute(i) for i in range(10)]
    assert calls == [0, 4, 8]
    for f in frames:
        ResearchFrame.model_validate_json(f.model_dump_json())
        assert f.scheduler.policy_sha256 == content_hash(config.policy)
        assert f.scheduler.used_budget <= config.candidate_budget
        assert f.scheduler.full_calls_outside_candidate_budget == f.accounting.full_solver_calls
    assert frames[1].scheduler.receivers[0].features["churn"] == 0
    assert frames[1].path_audits[0].coefficient_source == "numpy_physics"
    assert frames[4].scheduler.refresh_kind == "quality"
    assert frames[4].scheduler.receivers[0].score is None
    assert frames[4].scheduler.budget_overrun_reasons
    assert (
        ResearchRequest.model_validate(
            {"scenario": engine.scenario.model_dump(), "method": config.model_dump()}
        ).method
        == config
    )


def test_discretionary_cooldown_and_mandatory_override():
    config = SchedulerConfig(
        candidate_budget=0,
        explicit_refresh_frames=[3],
        policy=RiskPolicy(
            high_risk_threshold=0, high_risk_frames=1, refresh_cooldown=4, max_refresh_age=100
        ),
    )
    engine, calls = fixture(config)
    frames = [engine.compute(i) for i in range(12)]
    assert calls == [0, 3, 7, 11]
    assert frames[3].scheduler.refresh_kind == "mandatory"
    assert frames[7].scheduler.refresh_kind == "quality"
    assert all(f.scheduler.used_budget == 0 for f in frames)


def test_obstruction_validation_ignores_zero_risk_and_zero_budget():
    config = SchedulerConfig(candidate_budget=0, policy=RiskPolicy(discretionary_refresh=False))
    engine, _ = fixture(config, "p3-los-obstruction")
    frames = [engine.compute(i) for i in range(10)]
    assert frames[6].accounting.invalidated_paths == 1 and not frames[6].frame.paths


def test_configuration_bounds_and_development_heldout_separation():
    with pytest.raises(ValidationError):
        RiskPolicy(minimum_service=3, maximum_allocation=2)
    with pytest.raises(ValidationError):
        RiskPolicy(weights={"motion": math.nan})
    scenarios = adaptive_presets()
    assert len({s.id for s in scenarios}) == len(scenarios)
    assert sum(split(s.id) == "held_out" for s in scenarios) == 2


def test_continuation_fairness_and_current_geometry_are_reproducible():
    scenario = next(s for s in adaptive_presets() if s.id == "p5-urban-multi")
    config = SchedulerConfig(
        candidate_budget=1, policy=RiskPolicy(discretionary_refresh=False, max_refresh_age=100)
    )
    outputs = []
    for identity in ("test-scheduler-a", "test-scheduler-b"):
        engine, calls = test_fixture_engine(scenario, config, identity)
        frames = [engine.compute(i) for i in range(10)]
        assert calls == [0]
        last = {r.receiver_id: 0 for r in frames[0].scheduler.receivers}
        chosen = {k: set() for k in last}
        for frame in frames[1:]:
            assert frame.scheduler.insufficient_minimum_budget
            for row in frame.scheduler.receivers:
                if row.executed:
                    assert frame.frame.frame_index - last[row.receiver_id] <= 3
                    last[row.receiver_id] = frame.frame.frame_index
                    assert not chosen[row.receiver_id].intersection(row.selected_surface_ids)
                    chosen[row.receiver_id].update(row.selected_surface_ids)
            positions = {e.id: e.position_m for e in frame.frame.entities}
            for p in frame.frame.paths:
                assert p.vertices_m[-1] == positions[p.receiver_id]
            for d in frame.discovery.diagnostics:
                if d.vertices_m:
                    assert d.vertices_m[-1] == positions[d.receiver_id]
        outputs.append([f.scheduler.model_dump() for f in frames])
        engine.scenario.solver.seed += 1
        with pytest.raises(ValueError, match="configuration changed"):
            engine.compute(10)
        assert not engine.catalogue.pending
    assert outputs[0] == outputs[1]


def test_late_unsupported_fallback_discards_attempts_and_overrides_cooldown():
    scenario = next(s for s in adaptive_presets() if s.id == "p5-controlled-stable")
    scenario.solver.max_depth = 2
    engine, calls = test_fixture_engine(
        scenario,
        SchedulerConfig(
            candidate_budget=0, policy=RiskPolicy(refresh_cooldown=200, uniform_risk=True)
        ),
    )
    frames = [engine.compute(i) for i in range(4)]
    assert calls == [0, 1, 2, 3]
    assert all(f.scheduler.refresh_kind == "mandatory" for f in frames)
    assert all(not f.scheduler.discretionary_search_performed for f in frames)
    assert all(f.accounting.validated_reused_paths == 0 for f in frames)


def test_frozen_experiment_source_policy_and_heldout_order():
    import hashlib
    import json

    from wave_twin.paths import PROJECT_ROOT

    plan = json.loads(
        (PROJECT_ROOT / "docs/phase5/validation-20261206T190810Z/frozen-plan.json").read_text(
            encoding="utf-8"
        )
    )
    assert plan["policy_sha256"] == content_hash(RiskPolicy.model_validate(plan["policy"]))
    entered_heldout = False
    for item in plan["plan"]:
        if item["split"] == "held_out":
            entered_heldout = True
        elif entered_heldout:
            pytest.fail("Development scheduled after held-out evaluation")
    for name in (
        "scheduling.py",
        "incremental.py",
        "discovery.py",
        "electromagnetics.py",
        "adaptive_contracts.py",
    ):
        assert (
            hashlib.sha256(
                __import__("zipfile")
                .ZipFile(PROJECT_ROOT / "backups/before-phase6-20261206T195048Z/source.zip")
                .read("src/wave_twin/" + name)
            ).hexdigest()
            == plan["source_sha256"][name]
        )

    # Phase 6 changes only the engine injection seam; frozen method policy and
    # physics remain protected in the current source as well as the archive.
    for name in (
        "scheduling.py",
        "discovery.py",
        "electromagnetics.py",
        "adaptive_contracts.py",
        "topology.py",
    ):
        assert (
            hashlib.sha256((PROJECT_ROOT / "src/wave_twin" / name).read_bytes()).hexdigest()
            == plan["source_sha256"][name]
        )


def test_genuine_selective_batch_identity_and_hold_channel_evidence():
    import json

    from wave_twin.paths import PROJECT_ROOT

    root = PROJECT_ROOT / "docs/phase5/auxiliary-20261206T191626Z"
    analysis = json.loads((root / "analysis.json").read_text(encoding="utf-8"))
    for run in analysis["selective"]:
        assert len(run["comparisons"]) == 28
        assert {len(r["batch"]) for r in run["comparisons"]} == {1, 2, 3}
        assert all(r["missing"] == r["additional"] == 0 for r in run["comparisons"])
        assert all(r["matched_nmse"] == 0 for r in run["comparisons"])
    for run in analysis["hold"]:
        raw = json.loads(
            (root / ("hold-" + run["scenario"]) / "results.json").read_text(encoding="utf-8")
        )
        assert raw["full_calls"] == 5
        assert all(r["active_geometry"] is None for r in raw["rows"])
        for row in raw["rows"]:
            assert (
                row["held_channel_components"]
                == raw["rows"][row["source_frame"]]["held_channel_components"]
            )
            assert row["source_frame"] == row["frame_index"] // 4 * 4


def test_new_grazing_candidate_forces_late_full_and_records_discarded_work():
    from wave_twin.dynamic_contracts import ReceiverMotion
    from wave_twin.dynamic_scenes import dynamic_scene, make_scenario
    from wave_twin.research_scenarios import trajectory

    scenario = make_scenario(
        "test-late-grazing",
        "TEST FIXTURE | late uncertainty",
        dynamic_scene("dynamic-reflection"),
        (-10, -0.5, 2),
        [
            ReceiverMotion(
                id="rx-01", trajectory=trajectory([((10, -0.5, 2), 0), ((10, -0.5, 2), 4)])
            )
        ],
        depth=1,
    )
    engine, calls = test_fixture_engine(
        scenario,
        SchedulerConfig(
            candidate_budget=1, policy=RiskPolicy(refresh_cooldown=200, discretionary_refresh=False)
        ),
    )
    engine.compute(0)
    frame = engine.compute(1)
    assert calls == [0, 1]
    assert frame.scheduler.used_budget == 1
    assert frame.scheduler.refresh_kind == "mandatory"
    assert frame.discovery.output_discarded_for_full
    assert (
        frame.accounting.validated_reused_paths
        == frame.accounting.independently_discovered_paths
        == 0
    )
    assert frame.timings_s["discarded_incremental_work_before_full"] > 0
    assert "near_grazing_outside_verified_reuse_domain" in frame.accounting.refresh_reasons
