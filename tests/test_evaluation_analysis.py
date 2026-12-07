"""Synthetic analysis and HTTP fixtures, excluded from scientific outputs."""

from types import SimpleNamespace as N

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from test_evaluation import plan as fixture_plan

from wave_twin.evaluation import freeze
from wave_twin.evaluation_analysis import paired_reference, summarize_comparisons
from wave_twin.evaluation_api import router

plan = fixture_plan


def test_exact_pairing_rejects_other_repetition_or_seed(plan):
    trial = plan.trials[0].model_copy(deep=True)
    other = trial.model_copy(deep=True)
    other.repeat = 1
    with pytest.raises(ValueError, match="one exact FULL"):
        paired_reference(trial, [other])
    other.repeat = 0
    other.request.scenario.solver.seed += 1
    with pytest.raises(ValueError, match="one exact FULL"):
        paired_reference(trial, [other])
    with pytest.raises(ValueError, match="one exact FULL"):
        paired_reference(trial, [trial, trial])
    assert paired_reference(trial, [trial]) == trial


def test_nmse_pools_energies_not_frame_ratios():
    def frame(error, energy):
        link = N(
            channel_error_energy=error,
            reference_channel_energy=energy,
            reference_incoherent_power_w=energy,
            incoherent_power_error_db=N(value=None),
        )
        return N(
            links=[link],
            matched_paths=[],
            reference_paths=0,
            method_paths=0,
            matched_complex_error_energy=0,
            matched_reference_energy=0,
            missing_reference_path_ids=[],
            additional_method_path_ids=[],
            ambiguous_reference_path_ids=[],
            ambiguous_method_path_ids=[],
            geometric_mismatch_topologies=[],
            unmatched_reference_energy_ratio=N(value=error / energy),
        )

    result = summarize_comparisons([frame(1, 1), frame(1, 9)])
    assert result["channel_nmse"]["value"] == 0.2
    assert result["unmatched_reference_energy_ratio"]["value"] == 0.2
    assert result["path_recall"]["value"] is None
    assert result["matched_coefficient_nmse"]["value"] is None
    assert result["maximum_absolute_delay_error_s"] is None
    assert result["undefined_power_comparisons"] == 2


def test_backend_canonicalization_does_not_hide_scientific_changes():
    from wave_twin.evaluation_analysis import canonical

    a = {
        "source_run_id": "owned-a",
        "timings_s": {"trace": 1},
        "coefficient_real": 2,
        "selected_surface_ids": ["wall-a"],
    }
    b = {**a, "source_run_id": "owned-b", "timings_s": {"trace": 9}}
    assert canonical(a) == canonical(b)
    assert canonical(a) != canonical({**b, "coefficient_real": 3})
    assert canonical(a) != canonical({**b, "selected_surface_ids": ["wall-b"]})


def test_summary_keeps_realizations_and_repeats_as_units():
    from wave_twin.evaluation_exports import summarize

    row = dict(
        trial_id="fixture",
        realization="fixture-motion-0",
        scene_id="fixture",
        split="development",
        variant="REFIT",
        backend="CPU",
        receiver_count=1,
        scenario_sha256="fixture-hash",
        repeat=0,
        process_wall_s=2,
        reference_process_wall_s=4,
        channel_nmse={"value": 0.1},
    )
    report = {"complete": False, "trials": [row]}
    summary = summarize(report)
    assert summary["groups"][0]["metrics"]["channel_nmse"]["n"] == 1
    assert summary["groups"][0]["full_process_ratio"]["ci95"] is None
    assert summary["pareto"][0]["nondominated"] == ["fixture"]
    with pytest.raises(ValueError, match="Duplicate statistical units"):
        summarize({**report, "trials": [row, row]})


def test_figure_exports_retain_exact_source_and_data_hashes(tmp_path):
    import json

    from wave_twin.evaluation import digest
    from wave_twin.evaluation_exports import export
    from wave_twin.storage import atomic_json

    source = tmp_path / "fixture-results.json"
    row = dict(
        trial_id="fixture",
        realization="fixture-0",
        scene_id="fixture",
        split="pilot",
        variant="FULL",
        backend="CPU",
        receiver_count=1,
        scenario_sha256="fixture",
        repeat=0,
        process_wall_s=1,
        frame_total_s=0.2,
        full_calls=1,
        missing_path_frames=0,
        reference_process_wall_s=1,
        channel_nmse={"value": 0},
        matched_coefficient_nmse={"value": 0},
        path_recall={"value": 1},
    )
    atomic_json(source, dict(complete=False, plan_sha256="TEST FIXTURE", trials=[row]))
    output = tmp_path / "fixture-figures"
    assert export(source, output) == 4
    index = json.loads((output / "figure-index.json").read_text())
    assert index["source_sha256"] == digest(source)
    for figure in index["figures"]:
        data = output / (figure["name"] + "-data.json")
        assert digest(data) == figure["data_sha256"]
        assert json.loads(data.read_text())["source_sha256"] == digest(source)
        for extension, checksum in figure["files"].items():
            assert digest(output / (figure["name"] + "." + extension)) == checksum
    with pytest.raises(FileExistsError):
        export(source, output)


def test_readonly_experiment_api_bounds_hashes_and_configuration(plan, tmp_path):
    directory = freeze(plan, tmp_path)
    app = FastAPI()
    app.include_router(router(tmp_path))
    with TestClient(app) as client:
        assert client.get("/api/experiments").json()["experiments"][0]["state"] == "frozen"
        base = "/api/experiments/" + plan.id
        assert client.get(base).json()["trials"][0]["state"] == "not_started"
        assert client.get(base + "?limit=101").status_code == 422
        assert client.post(base).status_code == 405
        assert client.get(base + "/trials/missing").status_code == 404
        assert client.get(base + "/trials/fixture-r0").json()["configuration"]["split"] == "pilot"
        assert client.get(base + "/plan").status_code == 200
        (directory / "plan.json").write_bytes((directory / "plan.json").read_bytes() + b" ")
        assert client.get(base).status_code == 409


def test_published_results_require_matching_plan_and_checksum(plan, tmp_path, monkeypatch):
    import json

    from wave_twin.evaluation import digest
    from wave_twin.storage import atomic_json

    directory = freeze(plan, tmp_path / "experiments")
    monkeypatch.setattr("wave_twin.evaluation_api.PROJECT_ROOT", tmp_path)
    source = tmp_path / "docs/phase9/processed/fixture/results.json"
    atomic_json(
        source,
        dict(
            plan_id=plan.id,
            plan_sha256=digest(directory / "plan.json"),
            complete=False,
            completed_trials=0,
            frames=0,
            progress_snapshot="TEST FIXTURE",
            trials=[],
        ),
    )
    pointer = directory / "analysis-pointer.json"
    atomic_json(pointer, dict(path=source.relative_to(tmp_path).as_posix(), sha256=digest(source)))
    app = FastAPI()
    app.include_router(router(directory.parent))
    with TestClient(app) as client:
        path = "/api/experiments/" + plan.id + "/results"
        assert client.get(path).json()["available"] is True
        source.write_bytes(source.read_bytes() + b" ")
        assert client.get(path).status_code == 409
        link = json.loads(pointer.read_text())
        link["path"] = "../outside/results.json"
        atomic_json(pointer, link)
        assert client.get(path).status_code == 409


def test_recorded_trial_frame_requires_sealed_config_and_bounds(plan, tmp_path):
    import time

    from test_research import test_fixture_engine

    from wave_twin.environment import package_versions
    from wave_twin.evaluation import digest, validate_artifact
    from wave_twin.research_storage import commit_frame, create_run, save_run
    from wave_twin.storage import atomic_json, content_hash

    frozen = plan.model_copy(deep=True)
    trial = frozen.trials[0]
    trial.request.scenario.clock.duration_s = 0.25
    directory = freeze(frozen, tmp_path)
    root = directory / "runs"
    run = create_run("fixture-a001", trial.request, root)
    engine, _ = test_fixture_engine(run.scenario, run.method, run.id)
    for index in range(run.expected_frames):
        commit_frame(run, engine.compute(index), time.perf_counter(), root)
    run.state = "completed"
    run.packages = package_versions()
    save_run(run, root)
    plan_hash = digest(directory / "plan.json")
    atomic_json(
        root / run.id / "seal.json",
        dict(
            plan_sha256=plan_hash,
            request_sha256=content_hash(trial.request),
            files=validate_artifact(trial, run.id, root),
        ),
    )
    atomic_json(
        directory / "progress.json",
        dict(
            plan_sha256=plan_hash,
            state="completed",
            trials={trial.id: dict(state="completed", run_id=run.id)},
        ),
    )
    app = FastAPI()
    app.include_router(router(tmp_path))
    with TestClient(app) as client:
        url = f"/api/experiments/{frozen.id}/trials/{trial.id}/frame"
        response = client.get(url + "?index=1")
        assert response.status_code == 200
        assert response.json()["frame"]["frame"]["simulation_time_s"] == 0.25
        assert client.get(url + "?index=2").status_code == 404
        path = root / run.id / "run.json"
        path.write_bytes(path.read_bytes() + b" ")
        assert client.get(url).status_code == 409


def test_final_publication_is_bound_to_published_analysis_and_checksums(
    plan, tmp_path, monkeypatch
):
    """TEST FIXTURE: synthetic files only; verifies serving guards, not research output."""
    import json

    from wave_twin.evaluation import digest
    from wave_twin.storage import atomic_json

    directory = freeze(plan, tmp_path / "experiments")
    monkeypatch.setattr("wave_twin.evaluation_api.PROJECT_ROOT", tmp_path)
    source = tmp_path / "docs/phase9/processed/fixture/results.json"
    atomic_json(source, dict(plan_id=plan.id, complete=True))
    atomic_json(
        directory / "analysis-pointer.json",
        dict(path=source.relative_to(tmp_path).as_posix(), sha256=digest(source)),
    )
    figure = tmp_path / "docs/phase9/figures/fixture/08-fixture.png"
    figure.parent.mkdir(parents=True)
    figure.write_bytes(b"\x89PNG TEST FIXTURE")
    table = tmp_path / "docs/phase9/tables/fixture/T01-fixture.csv"
    table.parent.mkdir(parents=True)
    table.write_text("Group,Value\nE01,1\n", encoding="utf-8")
    manifest_path = tmp_path / "docs/phase9/publication" / (plan.id + ".json")
    manifest = dict(
        plan_id=plan.id, plan_sha256=digest(directory / "plan.json"),
        analysis_sha256=digest(source), status="TEST FIXTURE", created_at="fixture",
        note="fixture",
        figures=[dict(name="08-fixture", title="Fixture", category="Channel NMSE",
                      path=figure.relative_to(tmp_path).as_posix(), sha256=digest(figure))],
        tables=[dict(name="T01-fixture", title="Fixture", note="fixture",
                     path=table.relative_to(tmp_path).as_posix(), sha256=digest(table))],
    )
    app = FastAPI()
    app.include_router(router(directory.parent))
    base = "/api/experiments/" + plan.id + "/publication"
    with TestClient(app) as client:
        assert client.get(base).json()["available"] is False
        atomic_json(manifest_path, manifest)
        index = client.get(base).json()
        assert index["available"] is True and index["figures"][0]["name"] == "08-fixture"
        assert "path" not in index["figures"][0]
        assert client.get(base + "/figures/08-fixture").content == figure.read_bytes()
        assert client.get(base + "/tables/T01-fixture").json()["rows"] == [["E01", "1"]]
        assert client.get(base + "/figures/missing").status_code == 404
        assert client.post(base).status_code == 405
        table.write_text("Group,Value\nE01,2\n", encoding="utf-8")
        assert client.get(base + "/tables/T01-fixture").status_code == 409
        outside = dict(manifest)
        outside["figures"] = [dict(manifest["figures"][0], path="data/outside.png")]
        atomic_json(manifest_path, outside)
        assert client.get(base + "/figures/08-fixture").status_code == 409
        stale = dict(manifest, analysis_sha256="0" * 64)
        atomic_json(manifest_path, stale)
        assert client.get(base).status_code == 409
        json.loads(manifest_path.read_text())
