"""Phase 10 application API: synthetic fixtures under tmp_path, excluded from scientific outputs.

The only real evidence read here is the published claims register (read-only parse check).
"""

import json
import subprocess
import sys

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from test_evaluation import plan as fixture_plan

from wave_twin import app_api
from wave_twin.evaluation import freeze
from wave_twin.evaluation_api import router as experiment_router

plan = fixture_plan
SCRIPTS = app_api.PROJECT_ROOT / "scripts"


def write_run(root, folder, identity, **fields):
    path = root / folder / identity
    path.mkdir(parents=True)
    name = "job.json" if folder == "runs" else "run.json"
    (path / name).write_text(json.dumps(dict(id=identity, **fields)), encoding="utf-8")
    return path / name


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(app_api, "DATA", tmp_path / "data")
    monkeypatch.setattr(app_api, "CLAIMS", tmp_path / "claims.md")
    monkeypatch.setattr(app_api, "KERNELS", tmp_path / "kernels.json")
    monkeypatch.setattr(app_api, "KERNEL_ATTEMPTS", {"a001": tmp_path / "a001.json"})
    monkeypatch.setattr(app_api, "PUBLICATION", tmp_path / "publication.json")
    app_api._cache.clear()
    app = FastAPI()
    app.include_router(app_api.router({}))
    with TestClient(app) as c:
        yield c, tmp_path / "data", app


def test_status_reports_mode_limits_and_never_initializes_gpu(client):
    c, _, app = client
    status = c.get("/api/app/status").json()
    assert status["mode"] == "simulation"
    assert status["gpu_initialized_in_api"] is False
    assert status["limits"]["point_link_receivers_max"] == 64
    assert "Unavailable" in status["limits"]["auto_backend"]
    app.state.read_only = True
    assert c.get("/api/app/status").json()["mode"] == "read-only"
    assert c.post("/api/app/status").status_code == 405


def test_library_is_bounded_filtered_and_labels_unreadable_manifests(client):
    c, data, _ = client
    for i in range(7):
        write_run(data, "research-runs", f"r{i}", state="completed" if i else "failed",
                  scenario=dict(scene_id="bengaluru-indiranagar-1200", receivers=[1, 2]),
                  method=dict(id="REFIT"), frames=[{}, {}], expected_frames=2)
    broken = data / "research-runs" / "broken"
    broken.mkdir()
    (broken / "run.json").write_text("{not json", encoding="utf-8")
    page = c.get("/api/app/library?kind=research&limit=3").json()
    assert page["total"] == 8 and len(page["items"]) == 3
    assert c.get("/api/app/library?kind=research&limit=51").status_code == 422
    assert c.get("/api/app/library?kind=../etc").status_code == 422
    b2 = c.get("/api/app/library?kind=research&q=b2&limit=50").json()
    assert b2["total"] == 7 and all(i["scene_label"] == "B2" for i in b2["items"])
    assert b2["items"][0]["receivers"] == 2 and b2["items"][0]["frames"] == 2
    assert c.get("/api/app/library?kind=research&state=failed").json()["total"] == 1
    unreadable = c.get("/api/app/library?kind=research&state=unreadable").json()["items"]
    assert [i["id"] for i in unreadable] == ["broken"]
    assert c.get("/api/app/library?kind=coverage").json()["total"] == 0


def test_comparison_groups_require_identical_scenario_hash(client):
    c, data, _ = client
    write_run(data, "research-runs", "a-refit", state="completed", scenario_sha256="s1",
              method=dict(id="REFIT"), created_at="2026-01-02")
    write_run(data, "research-runs", "a-full", state="completed", scenario_sha256="s1",
              method=dict(id="FULL"), created_at="2026-01-03")
    write_run(data, "research-runs", "b-only", state="completed", scenario_sha256="s2",
              method=dict(id="FULL"))
    result = c.get("/api/app/comparison-groups").json()
    assert result["total"] == 1 and result["singletons"] == 1
    group = result["groups"][0]
    assert [r["id"] for r in group["runs"]] == ["a-full", "a-refit"]
    assert group["has_full"] and group["methods"] == ["FULL", "REFIT"]
    assert c.get("/api/app/comparison-groups?q=nomatch").json()["total"] == 0
    assert c.get("/api/app/comparison-groups?limit=51").status_code == 422


def test_claims_are_parsed_verbatim_and_missing_register_is_reported(client):
    c, _, _ = client
    path = app_api.CLAIMS
    assert c.get("/api/app/claims").status_code == 404
    path.write_text("| Status | Meaning |\n|---|---|\n| Supported | x |\n", encoding="utf-8")
    assert c.get("/api/app/claims").status_code == 409
    path.write_text("| # | Claim | Status | Scope |\n|---|---|---|---|\n"
                    "| C1 | A claim | Not supported | T10: 0.83–1.03 |\n", encoding="utf-8")
    claims = c.get("/api/app/claims").json()["claims"]
    assert claims == [dict(id="C1", claim="A claim", status="Not supported",
                           evidence="T10: 0.83–1.03")]


def test_real_claims_register_parses_all_twenty_claims():
    text = (app_api.PROJECT_ROOT / "docs/phase9/CLAIMS_REGISTER.md").read_text(encoding="utf-8")
    rows = app_api.parse_claims(text)
    assert [r["id"] for r in rows] == [f"C{i}" for i in range(1, 21)]
    assert next(r for r in rows if r["id"] == "C11")["status"] == "Not supported"


def test_kernel_rows_never_report_a_ratio_without_custom_work(client):
    c, _, _ = client
    assert c.get("/api/app/kernels").json()["available"] is False
    sample = lambda cuda, cpu: dict(cuda_wall_s=cuda, optimized_cpu_s=cpu)  # noqa: E731
    row = dict(scene="fixture", triangles=4, block=128, grid=1, dtype="float64", warmups=1,
               categorical_mismatches=0, geometry_bytes=1, pool_bytes=1)
    app_api.KERNELS.write_text(json.dumps(dict(
        status="passed", device="FIXTURE", runtime=1, driver=2, initialization_s={"ctx": 1.0},
        source="TEST FIXTURE", rows=[
            dict(row, segments=0, pairs=0, samples=[sample(1e-6, 1e-6)] * 3),
            dict(row, segments=1, pairs=4, samples=[sample(1.0, 2.0), sample(2.0, 6.0),
                                                     sample(3.0, 4.0)]),
        ])), encoding="utf-8")
    rows = c.get("/api/app/kernels").json()["rows"]
    assert rows[0]["ratio"] is None and "No custom work" in rows[0]["ratio_unavailable_reason"]
    assert rows[1]["cuda_call_median_s"] == 2.0 and rows[1]["optimized_cpu_median_s"] == 4.0
    assert rows[1]["ratio"] == 2.0


def test_experiment_filters_apply_before_pagination(plan, tmp_path):
    second = plan.trials[0].model_copy(deep=True)
    second.id, second.repeat = "fixture-r1", 1
    two = plan.model_copy(update=dict(trials=[plan.trials[0], second]))
    freeze(two, tmp_path)
    app = FastAPI()
    app.include_router(experiment_router(tmp_path))
    with TestClient(app) as c:
        base = f"/api/experiments/{two.id}"
        full = c.get(base).json()
        assert full["filtered_total"] == 2 and full["facets"]["repeats"] == [0, 1]
        assert full["facets"]["backends"] == ["REFERENCE"] and full["role"] == "unclassified"
        assert c.get(base + "?repeat=1").json()["filtered_total"] == 1
        assert c.get(base + "?q=r1").json()["trials"][0]["id"] == "fixture-r1"
        assert c.get(base + "?backend=CUDA").json()["filtered_total"] == 0
        assert c.get(base + "?receivers=0").status_code == 422
        page = c.get(base + "?limit=1&offset=1").json()
        assert page["filtered_total"] == 2 and [t["id"] for t in page["trials"]] == ["fixture-r1"]


def test_preflight_blocks_nonterminal_and_unknown_states(tmp_path):
    sys.path.insert(0, str(SCRIPTS))
    try:
        from phase10_preflight import check
    finally:
        sys.path.remove(str(SCRIPTS))
    data = tmp_path / "data"
    write_run(data, "dynamic-runs", "done", state="completed")
    write_run(data, "runs", "job", state="cancelled")
    assert check(data)["safe"] is True
    write_run(data, "research-runs", "live", state="running")
    write_run(data, "coverage-runs", "odd", state="mystery")
    exp = data / "experiments" / "e"
    exp.mkdir(parents=True)
    (exp / "progress.json").write_text(json.dumps(dict(
        state="completed", trials={"t1": dict(state="queued")})), encoding="utf-8")
    result = check(data)
    assert result["safe"] is False
    assert {(b["kind"], b["state"]) for b in result["blocking"]} == {
        ("research", "running"), ("coverage", "mystery"), ("trial", "queued")}


def test_application_api_import_does_not_initialize_gpu():
    code = (
        "import sys; import wave_twin.app_api, wave_twin.api; "
        "assert not any(x in sys.modules for x in ['cupy','mitsuba','drjit','sionna.rt'])"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
