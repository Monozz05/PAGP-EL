"""Immutable Phase 3 records, deliberately separate from accepted FULL v2 evidence."""

import hashlib
import os
import time

from wave_twin.dynamic_storage import MAX_FRAME_BYTES, now, safe_id
from wave_twin.motion import state_at
from wave_twin.paths import PROJECT_ROOT
from wave_twin.research_contracts import ResearchFrame, ResearchIndex, ResearchRun
from wave_twin.storage import atomic_json, content_hash, read_atomic_text

RUNS = PROJECT_ROOT / "data" / "research-runs"


def create_run(identity, request, root=RUNS):
    directory = root / safe_id(identity)
    directory.mkdir(parents=True, exist_ok=False)
    run = ResearchRun(
        schema_version="5.0"
        if request.method.id in ("ADAPT", "ROUND_ROBIN")
        else "4.0"
        if request.method.id == "DISCOVER"
        else "3.0",
        id=identity,
        execution=request.execution,
        scenario=request.scenario,
        scenario_sha256=content_hash(request.scenario),
        method=request.method,
        method_sha256=content_hash(request.method),
        state="pending",
        stage="Queued",
        created_at=now(),
        updated_at=now(),
        expected_frames=request.scenario.clock.frame_count,
    )
    save_run(run, root)
    return run


def save_run(run, root=RUNS):
    run.updated_at = now()
    ResearchRun.model_validate(run.model_dump())
    atomic_json(root / safe_id(run.id) / "run.json", run.model_dump(mode="json"))


def read_run(identity, root=RUNS):
    run = ResearchRun.model_validate_json(read_atomic_text(root / safe_id(identity) / "run.json"))
    if run.id != identity:
        raise ValueError("Stored research identity mismatch")
    return run


def read_frame(identity, index, root=RUNS):
    run = read_run(identity, root)
    if not 0 <= index < len(run.frames):
        raise ValueError("Research frame unavailable or not committed")
    entry = run.frames[index]
    path = root / identity / "frames" / f"{index:05d}.json"
    if path.stat().st_size > MAX_FRAME_BYTES:
        raise ValueError("Research frame exceeds size budget")
    raw = path.read_bytes()
    if len(raw) != entry.bytes or hashlib.sha256(raw).hexdigest() != entry.sha256:
        raise ValueError("Research frame checksum mismatch")
    result = ResearchFrame.model_validate_json(raw)
    if result.scheduler is not None and result.scheduler.policy_sha256 != content_hash(
        run.method.policy
    ):
        raise ValueError("Scheduler policy identity mismatch")
    if result.execution is not None and (
        run.execution is None or result.execution.config_sha256 != content_hash(run.execution)
    ):
        raise ValueError("Execution configuration identity mismatch")
    f = result.frame
    if (
        f.run_id != identity
        or f.frame_index != index
        or result.scenario_sha256 != run.scenario_sha256
        or result.method_sha256 != run.method_sha256
        or result.method != run.method.id
        or f.scene_sha256 != run.scenario.scene_sha256
        or f.purpose != run.scenario.purpose
        or f.frequency_hz != run.scenario.solver.frequency_hz
        or abs(f.simulation_time_s - index * run.scenario.clock.step_s) > 1e-9
    ):
        raise ValueError("Research frame physical/method identity mismatch")
    entities, vehicles = state_at(run.scenario, index)
    if f.entities != entities or result.vehicle_poses != vehicles:
        raise ValueError("Research frame differs from authoritative motion")
    if (
        result.accounting.full_solver_calls != entry.full_solver_calls
        or len(f.paths) != entry.path_count
    ):
        raise ValueError("Research index accounting mismatch")
    return result


def commit_frame(run, frame, frame_started, root=RUNS):
    serialized = time.perf_counter()
    raw = (frame.model_dump_json() + "\n").encode("utf-8")
    if len(raw) > MAX_FRAME_BYTES:
        raise ValueError("Research frame exceeds 4 MiB budget")
    index = frame.frame.frame_index
    if index != len(run.frames):
        raise ValueError("Noncontiguous research commit")
    path = root / run.id / "frames" / f"{index:05d}.json"
    path.parent.mkdir(exist_ok=True)
    if path.exists():
        raise FileExistsError("Scientific frames are immutable")
    temporary = path.with_suffix(".tmp")
    temporary.write_bytes(raw)
    os.replace(temporary, path)
    written = time.perf_counter()
    entry = ResearchIndex(
        index=index,
        simulation_time_s=frame.frame.simulation_time_s,
        sha256=hashlib.sha256(raw).hexdigest(),
        bytes=len(raw),
        path_count=len(frame.frame.paths),
        los_count=sum(p.kind == "los" for p in frame.frame.paths),
        full_solver_calls=frame.accounting.full_solver_calls,
        reused_paths=frame.accounting.validated_reused_paths,
        refresh_reasons=frame.accounting.refresh_reasons,
        timings_s={
            **frame.timings_s,
            "serialization_and_atomic_frame_write": written - serialized,
            "frame_compute_and_write": written - frame_started,
        },
    )
    run.frames.append(entry)
    save_run(run, root)
    committed = time.perf_counter()
    # Persist these observed measurements in the next status/terminal commit.
    # They include the first metadata-index write, not their own later telemetry write.
    entry.timings_s["metadata_index_commit"] = committed - written
    entry.timings_s["frame_end_to_end"] = committed - frame_started
    return entry
