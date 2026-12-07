import shutil

from fastapi.testclient import TestClient

from wave_twin.api import create_app
from wave_twin.research_storage import RUNS, read_run


def test_research_api_immutable_replay_comparison_and_bounds(tmp_path):
    root = tmp_path / "jobs-research"
    selected = []
    for method in ("full", "refit-k4", "distance-k4"):
        source = sorted(RUNS.glob(f"p3-stationary-free-{method}-*/run.json"))[-1].parent
        shutil.copytree(source, root / source.name)
        selected.append(source.name)
    with TestClient(create_app(jobs_root=tmp_path / "jobs")) as client:
        assert len(client.get("/api/research/scenarios").json()["scenarios"]) == 10
        assert len(client.get("/api/research/runs").json()["runs"]) == 3
        ref, inc, approximate = selected
        frame = client.get(f"/api/research/runs/{inc}/frames/1")
        assert frame.status_code == 200
        assert frame.json()["path_audits"][0]["coefficient_source"] == "numpy_physics"
        assert client.get(f"/api/research/runs/{inc}/frames?count=3").status_code == 422
        assert len(client.get(f"/api/research/runs/{inc}/frames?count=2").json()["frames"]) == 2
        paired = client.post(
            "/api/research/compare",
            json={"reference_run_id": ref, "method_run_id": inc, "frame_index": 1},
        )
        assert paired.status_code == 200
        assert paired.json()["path_recall"]["value"] == 1
        assert paired.json()["method_full_solver_calls"] == 0
        assert (
            client.post(
                "/api/research/compare",
                json={"reference_run_id": approximate, "method_run_id": inc, "frame_index": 1},
            ).status_code
            == 409
        )
        assert client.post(f"/api/research/runs/{inc}/pause").status_code == 409
        assert client.get(f"/api/research/runs/{inc}/frames/100").status_code == 409
        assert len(client.get(f"/api/research/runs/{inc}/events?after=0").json()["frames"]) == 16
        assert read_run(inc, root).state == "completed"


def test_discovery_replay_catalogue_pagination_and_reference_contract(tmp_path):
    root = tmp_path / "jobs-research"
    ids = [
        f"p4-p3-los-birth-{m}-r0-20261206T181430Z"
        for m in ("full", "refit-off", "discover-filtered")
    ]
    for identity in ids:
        shutil.copytree(RUNS / identity, root / identity)
    with TestClient(create_app(jobs_root=tmp_path / "jobs")) as client:
        scenarios = client.get("/api/research/scenarios?include_discovery=true").json()["scenarios"]
        assert any(s["id"] == "p4-reflection-entry" for s in scenarios)
        assert len(client.get("/api/research/runs?offset=2").json()["runs"]) == 1
        assert client.get("/api/research/runs?offset=-1").status_code == 422
        scene_id = next(s["scene_id"] for s in scenarios if s["id"] == "p4-reflection-entry")
        catalogue = client.get("/api/research/surface-catalogue/" + scene_id)
        assert catalogue.status_code == 200 and catalogue.json()["surfaces"]
        frame = client.get(f"/api/research/runs/{ids[2]}/frames/4").json()
        assert frame["schema_version"] == "4.0"
        assert frame["accounting"]["independently_discovered_paths"] == 1
        args = {"reference_run_id": ids[0], "method_run_id": ids[2], "frame_index": 4}
        paired = client.post("/api/research/compare", json=args)
        assert paired.status_code == 200
        assert paired.json()["discovery_recall"]["value"] == 1
        args["reference_run_id"] = ids[1]
        assert client.post("/api/research/compare", json=args).status_code == 409
        args["reference_kind"] = "REFIT"
        paired = client.post("/api/research/compare", json=args)
        assert paired.status_code == 200 and paired.json()["reference_method"] == "REFIT"
        assert paired.json()["discovery_recall"]["value"] is None


def test_adaptive_replay_policy_charts_and_fixed_pairing(tmp_path):
    root = tmp_path / "jobs-research"
    ids = [
        f"p5-p5-urban-multi-{m}-r0-20261206T190810Z"
        for m in ("full", "refit-k4", "discover-b6", "round-b6", "adapt-b6")
    ]
    for identity in ids:
        shutil.copytree(RUNS / identity, root / identity)
    with TestClient(create_app(jobs_root=tmp_path / "jobs")) as client:
        assert client.get("/api/research/policies/frozen").json()["name"] == "p5-interpretable-v1"
        scenarios = client.get("/api/research/scenarios?include_adaptive=true").json()["scenarios"]
        assert any(s["id"] == "p5-heldout-urban" for s in scenarios)
        frame = client.get(f"/api/research/runs/{ids[-1]}/frames/1").json()
        assert frame["schema_version"] == "5.0" and frame["scheduler"]["used_budget"] == 6
        for identity, kind in zip(
            ids[:-1], ("FULL", "REFIT", "DISCOVER", "ROUND_ROBIN"), strict=True
        ):
            paired = client.post(
                "/api/research/compare",
                json={
                    "reference_run_id": identity,
                    "method_run_id": ids[-1],
                    "frame_index": 1,
                    "reference_kind": kind,
                },
            )
            assert paired.status_code == 200 and paired.json()["reference_method"] == kind
        history = client.get(f"/api/research/runs/{ids[-1]}/scheduler-history?reference={ids[0]}")
        assert history.status_code == 200
        assert len(history.json()["points"]) == 17
        assert history.json()["points"][0]["receivers"][0]["risk"] is None
        assert history.json()["points"][1]["frame_time_s"]["value"] > 0
        unmatched = client.get(f"/api/research/runs/{ids[-1]}/scheduler-history").json()
        assert unmatched["points"][1]["path_recall"]["value"] is None
        assert unmatched["points"][1]["path_recall"]["unavailable_reason"]
