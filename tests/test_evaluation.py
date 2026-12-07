"""CPU-only experiment-control fixtures; never scientific evidence."""

import json

import pytest
from pydantic import ValidationError

from wave_twin.evaluation import ExperimentPlan, Trial, fingerprint, freeze, load_plan
from wave_twin.evaluation_statistics import describe, energy_ratio, paired_ratios, pareto
from wave_twin.research_contracts import MethodConfig, ResearchRequest
from wave_twin.research_scenarios import presets


@pytest.fixture(scope="module")
def plan():
    scenario = next(s for s in presets() if s.id == "p3-stationary-free")
    trial = Trial(
        id="fixture-r0",
        groups=["E01"],
        split="pilot",
        realization="fixture",
        repeat=0,
        variant="FULL",
        request=ResearchRequest(
            scenario=scenario, method=MethodConfig(id="FULL", refresh_interval=None)
        ),
    )
    return ExperimentPlan(
        id="fixture-plan",
        description="TEST FIXTURE",
        ordering_seed=9,
        implementation=fingerprint(),
        trials=[trial],
    )


def test_frozen_manifest_integrity_and_no_overwrite(plan, tmp_path):
    directory = freeze(plan, tmp_path)
    assert load_plan(directory) == plan
    with pytest.raises(FileExistsError):
        freeze(plan, tmp_path)
    raw = json.loads((directory / "plan.json").read_text())
    raw["trials"][0]["request"]["method"]["refresh_interval"] = 1
    (directory / "plan.json").write_text(json.dumps(raw))
    with pytest.raises(ValueError, match="checksum"):
        load_plan(directory)


def test_source_freeze_rejects_changed_policy_source(plan, tmp_path, monkeypatch):
    directory = freeze(plan, tmp_path)
    monkeypatch.setattr("wave_twin.evaluation.fingerprint", lambda: {})
    with pytest.raises(ValueError, match="source"):
        load_plan(directory)


def test_trial_replicate_identity_must_be_unique(plan):
    raw = plan.model_dump()
    raw["trials"] *= 2
    with pytest.raises(ValidationError, match="Duplicate"):
        ExperimentPlan.model_validate(raw)


def test_statistics_do_not_turn_missing_or_zero_energy_into_accuracy():
    assert describe([None])["n"] == 0
    assert describe([0, None, 2])["mean"] == 1
    assert energy_ratio(0, 0)["value"] is None
    assert energy_ratio(0, 2)["value"] == 0
    with pytest.raises(ValueError):
        energy_ratio(-1, 2)


def test_paired_run_bootstrap_and_slowdown():
    result = paired_ratios([2] * 5, [4] * 5)
    assert result["geometric_mean"] == 0.5
    assert result["ci95"] == [0.5, 0.5]
    assert paired_ratios([2], [1])["ci95"] is None
    assert paired_ratios([2], [0])["n"] == 0
    with pytest.raises(ValueError, match="Unmatched"):
        paired_ratios([1], [])
    assert paired_ratios([1, 2, 3, 4, 5], [2] * 5) == paired_ratios([1, 2, 3, 4, 5], [2] * 5)


def test_pareto_preserves_ties_and_excludes_undefined():
    assert pareto([(1, 3), (2, 2), (3, 1), (3, 3), (1, 3), (None, 0)]) == [0, 1, 2, 4]


def test_process_clock_is_independent_of_monitoring(monkeypatch):
    from wave_twin.evaluation_runner import ProcessClock

    class Child:
        def wait(self):
            return 0

    monkeypatch.setattr("wave_twin.evaluation_runner.time.perf_counter", lambda: 12.5)
    clock = ProcessClock(Child(), 10)
    clock.thread.join(timeout=5)
    assert clock.finished.is_set()
    assert clock.elapsed_s == 2.5
    monkeypatch.setattr("wave_twin.evaluation_runner.time.perf_counter", lambda: 100)
    assert clock.elapsed_s == 2.5  # Subsequent blocking monitoring cannot inflate exit time.


def test_runner_checkpoint_and_cancel_do_not_launch_workers(plan, tmp_path, monkeypatch):
    from wave_twin.evaluation_runner import execute

    def forbidden(*args, **kwargs):
        raise AssertionError("No worker should start")

    directory = freeze(plan, tmp_path)
    monkeypatch.setattr("wave_twin.evaluation_runner.subprocess.Popen", forbidden)
    assert execute(directory, limit=0)["state"] == "checkpointed"
    (directory / "cancel.request").write_text("TEST FIXTURE")
    result = execute(directory)
    assert result["state"] == "cancelled"
    assert result["trials"] == {}
    with pytest.raises(ValueError, match="nonnegative"):
        execute(directory, limit=-1)


def test_completed_artifact_requires_matching_config_and_intact_frames(plan, tmp_path):
    import time

    from test_research import test_fixture_engine

    from wave_twin.environment import package_versions
    from wave_twin.evaluation import validate_artifact
    from wave_twin.research_storage import commit_frame, create_run, save_run

    trial = plan.trials[0].model_copy(deep=True)
    trial.request.scenario.clock.duration_s = 0.25
    run = create_run("fixture-artifact", trial.request, tmp_path)
    with pytest.raises(ValueError, match="Incomplete"):
        validate_artifact(trial, run.id, tmp_path)
    engine, _ = test_fixture_engine(run.scenario, run.method, run.id)
    for i in range(run.expected_frames):
        commit_frame(run, engine.compute(i), time.perf_counter(), tmp_path)
    run.state = "completed"
    run.packages = package_versions()
    save_run(run, tmp_path)
    assert len(validate_artifact(trial, run.id, tmp_path)) == 3
    changed = trial.model_copy(deep=True)
    changed.request.method.refresh_interval = 1
    with pytest.raises(ValueError, match="incompatible"):
        validate_artifact(changed, run.id, tmp_path)
    frame = tmp_path / run.id / "frames/00000.json"
    frame.write_bytes(frame.read_bytes() + b" ")
    with pytest.raises(ValueError, match="checksum"):
        validate_artifact(trial, run.id, tmp_path)
