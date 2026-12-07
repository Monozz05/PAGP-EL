"""CPU contracts, movement, replay and lifecycle; GPU evidence is generated separately."""

import hashlib
import math
import shutil
import sys
import time

import numpy as np
import pytest
from fastapi.testclient import TestClient

from wave_twin.api import create_app
from wave_twin.contracts import EntityState
from wave_twin.dynamic_contracts import (
    ClockConfig,
    DynamicFrame,
    DynamicRun,
    Scenario,
    Trajectory,
    Waypoint,
)
from wave_twin.dynamic_jobs import DynamicJobs
from wave_twin.dynamic_scenes import URBAN_ID, demos, dynamic_scene, trajectory
from wave_twin.dynamic_storage import (
    RUNS,
    create_run,
    read_frame,
    read_run,
    save_run,
    save_scenario,
)
from wave_twin.jobs import QueueFullError
from wave_twin.meshing import validate_arrays
from wave_twin.motion import (
    rotate,
    sample,
    segment_hits_vehicle,
    state_at,
    trajectory_times,
    validate_scenario,
    vehicle_mesh,
)
from wave_twin.path_tracking import correspond
from wave_twin.storage import atomic_json, content_hash


@pytest.fixture(scope="module")
def examples():
    return demos()


def recording(scenario_id):
    files = sorted(RUNS.glob(f"phase2-{scenario_id}-*/run.json"))
    assert files, "Generate actual Phase 2 validation evidence first"
    return read_run(files[-1].parent.name)


@pytest.mark.parametrize("duration,step,count", [(4, 0.25, 17), (0.3, 0.1, 4), (1, 1, 2)])
def test_inclusive_deterministic_clock(duration, step, count):
    clock = ClockConfig(duration_s=duration, step_s=step)
    assert clock.frame_count == count
    assert (count - 1) * clock.step_s == pytest.approx(clock.duration_s, abs=1e-12)


@pytest.mark.parametrize(
    "data",
    [
        {"duration_s": 1, "step_s": 0.3},
        {"duration_s": 120, "step_s": 0.05},
        {"duration_s": 0},
        {"step_s": float("nan")},
    ],
)
def test_invalid_clock(data):
    with pytest.raises(ValueError):
        ClockConfig(**data)


def test_speed_timed_wait_and_loop():
    path = trajectory([(0, 0, 0), (3, 4, 0), (3, 4, 10)], speed=5)
    assert trajectory_times(path) == [0, 1, 3]
    assert sample(path, 0.5)[0] == (1.5, 2, 0)
    assert sample(path, 8)[0] == (3, 4, 10)
    wait = trajectory([(0, 0, 0), (4, 0, 0), (4, 0, 0), (4, 4, 0)], times=[0, 1, 3, 4])
    assert sample(wait, 2) == ((4, 0, 0), 0)
    assert sample(wait, 3)[1] == pytest.approx(math.pi / 2)
    loop = trajectory([(0, 0, 0), (2, 0, 0), (0, 0, 0)], speed=2)
    loop.end = "loop"
    assert sample(loop, 2.5) == sample(loop, 0.5)
    stationary = trajectory([(1, 2, 3)])
    assert sample(stationary, 100)[0] == (1, 2, 3)


@pytest.mark.parametrize(
    "points,speed,times",
    [
        ([(0, 0, 0), (0, 0, 0)], 2, None),
        ([(0, 0, 0), (1, 0, 0)], 0, None),
        ([(0, 0, 0), (1, 0, 0)], None, [1, 2]),
        ([(0, 0, 0), (1, 0, 0)], None, [0, 0]),
        ([(0, 0, 0), (100, 0, 0)], None, [0, 1]),
    ],
)
def test_unsupported_trajectory_rejected(points, speed, times):
    with pytest.raises(ValueError):
        trajectory(points, speed=speed, times=times)


def test_mixed_times_open_loop_and_nonfinite_rejected():
    with pytest.raises(ValueError):
        Trajectory(
            waypoints=[Waypoint(position_m=(0, 0, 0), time_s=0), Waypoint(position_m=(1, 0, 0))]
        )
    with pytest.raises(ValueError):
        Trajectory(
            waypoints=[Waypoint(position_m=(0, 0, 0)), Waypoint(position_m=(1, 0, 0))],
            speed_m_s=1,
            end="loop",
        )
    with pytest.raises(ValueError):
        sample(trajectory([(0, 0, 0)]), -1)


def test_heading_world_transform_and_closed_vehicle(examples):
    vehicle = examples[1].vehicles[0]
    pose = EntityState(
        id=vehicle.id, kind="vehicle", position_m=(10, 20, 0), orientation_rad=(math.pi / 2, 0, 0)
    )
    mesh = vehicle_mesh(vehicle, pose)
    validate_arrays(mesh.vertices_m, mesh.triangles, closed=True)
    bounds = np.ptp(np.asarray(mesh.vertices_m), axis=0)
    assert bounds == pytest.approx((2, 4.8, 2.8))
    assert rotate((1, 0, 0), math.pi / 2) == pytest.approx((0, 1, 0), abs=1e-12)
    assert segment_hits_vehicle((0, 20, 1), (20, 20, 1), vehicle, pose)
    assert not segment_hits_vehicle((0, 24, 1), (20, 24, 1), vehicle, pose)


def test_multiple_mounted_receiver_reconstruction(examples):
    scenario = next(s for s in examples if s.id == "urban-multiple")
    for index in [0, 1, 8, 16]:
        entities, poses = state_at(scenario, index)
        assert (entities, poses) == state_at(scenario, index)
        for receiver in [r for r in scenario.receivers if r.kind == "mounted"]:
            parent = next(v for v in poses if v.id == receiver.parent_vehicle_id)
            position = next(e.position_m for e in entities if e.id == receiver.id)
            assert position == pytest.approx(
                np.asarray(parent.position_m)
                + rotate(receiver.local_offset_m, parent.orientation_rad[0]),
                abs=1e-12,
            )
    assert len({e.position_m for e in entities}) == 4
    with pytest.raises(ValueError):
        state_at(scenario, 17)


def test_road_network_and_swept_route_validation(examples):
    scene = dynamic_scene(URBAN_ID)
    assert len(scene.routes) >= 3 and len(scene.route_edges) > 35
    assert all(a in scene.route_nodes and b in scene.route_nodes for a, b in scene.route_edges)
    for s in examples:
        assert validate_scenario(dynamic_scene(s.scene_id), s) is s
    bad = next(s for s in examples if s.id == "urban-traffic").model_copy(deep=True)
    building = next(o for o in scene.objects if o.category == "building")
    bad.vehicles[0].trajectory = trajectory([(building.center_m[0], building.center_m[1], 0)])
    with pytest.raises(ValueError, match="swept route"):
        validate_scenario(scene, bad)


def test_mount_inside_solid_invalid(examples):
    data = next(s for s in examples if s.id == "urban-mounted").model_dump()
    data["receivers"][0]["local_offset_m"] = (0, 0, 1)
    with pytest.raises(ValueError, match="outside the RF solid"):
        Scenario.model_validate(data)


def test_research_fixture_identity_and_frames(examples):
    scenario = examples[0].model_copy(deep=True)
    scenario.purpose = "research"
    with pytest.raises(ValueError, match="distinction"):
        validate_scenario(dynamic_scene(scenario.scene_id), scenario)
    run = recording("urban-multiple")
    frame = read_frame(run.id, 0)
    assert DynamicFrame.model_validate_json(frame.model_dump_json()) == frame
    invalid = frame.model_dump()
    invalid["frame"]["entities"][1]["position_m"] = (0, 0, 2)
    with pytest.raises(ValueError):
        DynamicFrame.model_validate(invalid)
    invalid = run.model_dump()
    invalid["frames"] = invalid["frames"][:-1]
    with pytest.raises(ValueError, match="every requested"):
        DynamicRun.model_validate(invalid)


def test_correspondence_counts_and_ambiguity():
    run = recording("controlled-obstruction")
    before = read_frame(run.id, 0)
    after = read_frame(run.id, 1)
    result = correspond(before, after.frame, after.path_details)
    assert all(e.state == "continuing" for e in result.current)
    assert not result.disappeared_track_ids
    absent = read_frame(run.id, 8)
    events = correspond(before, absent.frame, absent.path_details)
    assert len(events.disappeared_track_ids) == len(before.frame.paths)
    restored = correspond(absent, before.frame, before.path_details)
    assert all(e.state == "appeared" for e in restored.current)
    # Synthetic duplicate topology deliberately creates ambiguity (test storage only).
    p = before.frame.paths[0].model_copy(update={"id": "duplicate"})
    d = before.path_details[0].model_copy(update={"path_id": "duplicate"})
    frame = before.frame.model_copy(update={"paths": [*before.frame.paths, p]})
    ambiguous = correspond(before, frame, [*before.path_details, d])
    assert len([e for e in ambiguous.current if e.state == "uncertain"]) == 2
    assert ambiguous.uncertain_previous_track_ids


def test_saved_frames_restart_partial_and_corruption(tmp_path):
    original = recording("controlled-obstruction")
    shutil.copytree(RUNS / original.id, tmp_path / original.id)
    for i in (0, 8, 16):
        assert read_frame(original.id, i, tmp_path) == read_frame(original.id, i)
    partial = read_run(original.id, tmp_path)
    partial.state = "failed"
    partial.error = "TEST: interrupted after committed frames"
    partial.frames = partial.frames[:4]
    save_run(partial, tmp_path)
    assert read_frame(partial.id, 3, tmp_path).frame.frame_index == 3
    with pytest.raises(ValueError, match="committed"):
        read_frame(partial.id, 4, tmp_path)
    path = tmp_path / original.id / "frames/00001.json"
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="checksum"):
        read_frame(original.id, 1, tmp_path)
    with pytest.raises(ValueError, match="identity"):
        read_run("../escape", tmp_path)


def test_scenario_save_is_immutable(tmp_path, examples):
    s = examples[0].model_copy(deep=True)
    save_scenario(s, tmp_path)
    save_scenario(s, tmp_path)
    s.name += " changed"
    with pytest.raises(ValueError, match="new ID"):
        save_scenario(s, tmp_path)


def test_windows_transient_reader_replace_retry(tmp_path, monkeypatch):
    import os

    import wave_twin.storage as storage

    if os.name != "nt":
        pytest.skip("Windows file sharing behavior")
    original = storage.os.replace
    attempts = []

    def busy_then_replace(source, target):
        attempts.append(source)
        if len(attempts) < 3:
            raise PermissionError("TEST FIXTURE: reader briefly holds destination")
        return original(source, target)

    monkeypatch.setattr(storage.os, "replace", busy_then_replace)
    atomic_json(tmp_path / "status.json", {"complete": True})
    assert len(attempts) == 3
    assert '"complete": true' in (tmp_path / "status.json").read_text("utf-8")
    assert not list(tmp_path.glob("*.tmp"))


def wait(manager, identity, states):
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        value = manager.get(identity)
        if value.state in states:
            return value
        time.sleep(0.03)
    raise AssertionError(f"Did not reach {states}: {value}")


def test_supervisor_restart_marks_pending_failed(tmp_path, examples):
    run = create_run("interrupted-fixture", examples[0], tmp_path)
    manager = DynamicJobs(tmp_path)
    manager.start()
    try:
        assert manager.get(run.id).state == "failed"
        assert "Previous" in manager.get(run.id).error
    finally:
        manager.close()


def test_supervisor_failure_and_timeout(tmp_path, examples):
    manager = DynamicJobs(
        tmp_path,
        command_factory=lambda _: [
            sys.executable,
            "-c",
            "raise RuntimeError('TEST FIXTURE failure')",
        ],
    )
    manager.start()
    try:
        run = manager.submit(examples[0])
        assert wait(manager, run.id, {"failed"}).error
    finally:
        manager.close()
    manager = DynamicJobs(
        tmp_path,
        timeout_s=0.2,
        command_factory=lambda _: [sys.executable, "-c", "import time;time.sleep(20)"],
    )
    manager.start()
    try:
        run = manager.submit(examples[0])
        assert "timeout" in wait(manager, run.id, {"failed"}).error
    finally:
        manager.close()


def test_bounded_queue_cancel_and_request_states(tmp_path, examples):
    # Synthetic slow child tests supervision only, never creates scientific frames.
    manager = DynamicJobs(
        tmp_path,
        timeout_s=0.7,
        command_factory=lambda _: [sys.executable, "-c", "import time;time.sleep(20)"],
    )
    manager.start()
    try:
        first = manager.submit(examples[0])
        time.sleep(0.1)
        queued = [manager.submit(examples[0]) for _ in range(3)]
        with pytest.raises(QueueFullError):
            manager.submit(examples[0])
        assert manager.request(first.id, "pause").request == "pause"
        assert manager.request(first.id, "resume").request is None
        for run in queued:
            assert manager.request(run.id, "cancel").request == "cancel"
        assert wait(manager, queued[-1].id, {"cancelled"}).frames == []
    finally:
        manager.close()


def test_api_replay_bounds_events_corruption_and_no_gpu(tmp_path):
    job_root = tmp_path / "static"
    dynamic_root = tmp_path / "static-dynamic"
    run = recording("urban-multiple")
    shutil.copytree(RUNS / run.id, dynamic_root / run.id)
    with TestClient(create_app(jobs_root=job_root)) as client:
        assert client.get("/api/dynamic/scenarios").status_code == 200
        assert client.get("/api/dynamic/scenes/" + URBAN_ID).status_code == 200
        url = "/api/dynamic/runs/" + run.id
        assert client.get(url).json()["state"] == "completed"
        first = client.get(url + "/frames/0")
        assert first.status_code == 200
        assert content_hash(DynamicFrame.model_validate(first.json())) == content_hash(
            read_frame(run.id, 0)
        )
        assert client.get(url + "/frames?count=3").status_code == 422
        assert len(client.get(url + "/frames?count=2").json()["frames"]) == 2
        events = client.get(url + "/events?after=-1").json()
        assert len(events["frames"]) == 16 and events["next_cursor"] == 15
        assert "paths" not in events["frames"][0]
        assert len(client.get(url + "/events?after=15").json()["frames"]) == 1
        assert client.get(url + "/frames/100").status_code == 409
        assert client.post(url + "/pause").status_code == 409
        assert client.post("/api/dynamic/runs", json={}).status_code == 422
        path = dynamic_root / run.id / "frames/00000.json"
        path.write_text("{}", encoding="utf-8")
        assert client.get(url + "/frames/0").status_code == 409
        assert client.get("/api/health").json()["gpu_initialized_in_api"] is False
    assert not any(m in sys.modules for m in ("mitsuba", "drjit", "sionna.rt", "cupy"))


def test_actual_recording_hashes_pose_reconstruction_and_analytical_evidence():
    # Read existing real outputs in a fresh CPU-only test process; no simulator agreement claim.
    import json
    from pathlib import Path

    from wave_twin.paths import PROJECT_ROOT

    report = json.loads(
        sorted((PROJECT_ROOT / "docs/phase2").glob("validation-*/validation.json"))[-1].read_text(
            "utf-8"
        )
    )
    assert report["status"] == "passed" and len(report["runs"]) == 8
    for recorded in report["runs"]:
        run = read_run(recorded["id"])
        for entry in run.frames:
            file = RUNS / run.id / "frames" / f"{entry.index:05d}.json"
            assert hashlib.sha256(Path(file).read_bytes()).hexdigest() == entry.sha256
            read_frame(run.id, entry.index)
        assert recorded["checks"]["status"] == "passed"


def test_api_recording_library_pages_are_bounded_and_reach_older_runs(tmp_path):
    # Bounded pages of 30 (no unbounded listing); offsets keep older recordings reachable.
    job_root = tmp_path / "static"
    dynamic_root = tmp_path / "static-dynamic"
    for scenario in ("urban-multiple", "free-space-motion"):
        run = recording(scenario)
        shutil.copytree(RUNS / run.id, dynamic_root / run.id)
    with TestClient(create_app(jobs_root=job_root)) as client:
        first = client.get("/api/dynamic/runs").json()["runs"]
        assert len(first) == 2
        assert [r["id"] for r in client.get("/api/dynamic/runs?offset=1").json()["runs"]] == [
            first[1]["id"]
        ]
        assert client.get("/api/dynamic/runs?offset=2").json()["runs"] == []
        assert client.get("/api/dynamic/runs?offset=-1").status_code == 422
