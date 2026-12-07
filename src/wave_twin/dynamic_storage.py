"""Immutable, checksummed individual frames and atomic bounded run manifests."""

import hashlib
import json
import re
from datetime import UTC, datetime

from wave_twin.dynamic_contracts import DynamicFrame, DynamicRun, Scenario
from wave_twin.paths import PROJECT_ROOT
from wave_twin.storage import atomic_json, content_hash, read_atomic_text

RUNS = PROJECT_ROOT / "data" / "dynamic-runs"
SCENARIOS = PROJECT_ROOT / "data" / "scenarios"
MAX_FRAME_BYTES = 4 * 1024 * 1024


def now():
    return datetime.now(UTC).isoformat()


def safe_id(identity):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,95}", identity):
        raise ValueError("Invalid local identity")
    return identity


def create_run(identity, scenario, root=RUNS):
    directory = root / safe_id(identity)
    directory.mkdir(parents=True, exist_ok=False)
    run = DynamicRun(
        id=identity,
        scenario=scenario,
        scenario_sha256=content_hash(scenario),
        state="pending",
        stage="Queued",
        created_at=now(),
        updated_at=now(),
        expected_frames=scenario.clock.frame_count,
    )
    save_run(run, root)
    return run


def save_run(run, root=RUNS):
    run.updated_at = now()
    # Validate before writing; do not persist a model_copy that bypassed invariants.
    DynamicRun.model_validate(run.model_dump())
    atomic_json(root / safe_id(run.id) / "run.json", run.model_dump(mode="json"))


def read_run(identity, root=RUNS):
    run = DynamicRun.model_validate_json(read_atomic_text(root / safe_id(identity) / "run.json"))
    if run.id != identity:
        raise ValueError("Stored run identity mismatch")
    return run


def read_frame(identity, index, root=RUNS):
    run = read_run(identity, root)
    if not 0 <= index < len(run.frames):
        raise ValueError("Frame is not yet committed or is outside this recording")
    entry = run.frames[index]
    path = root / identity / "frames" / f"{index:05d}.json"
    if path.stat().st_size > MAX_FRAME_BYTES:
        raise ValueError("Stored frame exceeds transport budget")
    raw = path.read_bytes()
    if len(raw) != entry.bytes or hashlib.sha256(raw).hexdigest() != entry.sha256:
        raise ValueError("Recorded frame checksum mismatch; data is corrupt")
    frame = DynamicFrame.model_validate_json(raw)
    if (
        frame.frame.run_id != identity
        or frame.frame.frame_index != index
        or frame.scenario_sha256 != run.scenario_sha256
        or frame.frame.scene_sha256 != run.scenario.scene_sha256
        or frame.frame.purpose != run.scenario.purpose
    ):
        raise ValueError("Recorded frame belongs to another run/scenario/scene")
    from wave_twin.motion import state_at

    entities, vehicles = state_at(run.scenario, index)
    if frame.frame.entities != entities or frame.vehicle_poses != vehicles:
        raise ValueError("Recorded poses disagree with deterministic scenario")
    return frame


def save_scenario(scenario, root=SCENARIOS):
    path = root / f"{safe_id(scenario.id)}.json"
    if path.exists():
        old = Scenario.model_validate_json(path.read_text("utf-8"))
        if content_hash(old) != content_hash(scenario):
            raise ValueError("Scenario ID already exists; save changed inputs with a new ID")
    else:
        atomic_json(path, scenario.model_dump(mode="json"))
    return scenario


def scenarios(root=SCENARIOS):
    from wave_twin.dynamic_scenes import demos

    result = {s.id: s for s in demos()}
    for p in sorted(root.glob("*.json")):
        item = Scenario.model_validate_json(p.read_text("utf-8"))
        result[item.id] = item
    return list(result.values())


def control(directory):
    path = directory / "control.json"
    return (
        json.loads(read_atomic_text(path)) if path.exists() else {"pause": False, "cancel": False}
    )
