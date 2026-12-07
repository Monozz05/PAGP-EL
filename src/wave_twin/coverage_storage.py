"""Immutable numerical artifacts and snapshots; no GPU imports."""

import hashlib
import json
import time
from pathlib import Path

from wave_twin.coverage_contracts import CoverageConfig, CoverageRun, CoverageTx
from wave_twin.dynamic_storage import now, safe_id
from wave_twin.environment import package_versions
from wave_twin.paths import PROJECT_ROOT
from wave_twin.storage import atomic_json, content_hash, read_atomic_text

RUNS = PROJECT_ROOT / "data" / "coverage-runs"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_hash(value):
    return digest(
        json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    )


def snapshot(config):
    from wave_twin.contracts import Material
    from wave_twin.dynamic_scenes import dynamic_scene
    from wave_twin.motion import vehicle_mesh

    scene = dynamic_scene(config.scene_id)
    manifest = scene.scene
    entities = []
    poses = []
    source = None
    if config.source_kind != "static":
        from wave_twin import dynamic_storage, research_storage

        store = research_storage if config.source_kind == "research" else dynamic_storage
        run = store.read_run(config.source_run)
        frame = store.read_frame(config.source_run, config.source_frame)
        if run.scenario.solver.frequency_hz != config.frequency_hz:
            raise ValueError("Snapshot frequency differs from supported coverage frequency")
        if run.scenario.scene_id != config.scene_id:
            raise ValueError("Snapshot scene differs from requested scene")
        entities = frame.frame.entities
        poses = frame.vehicle_poses
        manifest = manifest.model_copy(
            update={
                "materials": [
                    *manifest.materials,
                    Material(
                        id="vehicle-metal",
                        name="Vehicle metal",
                        radio_model="metal",
                        color="#5f93a3",
                    ),
                ],
                "meshes": [
                    *manifest.meshes,
                    *[
                        vehicle_mesh(v, p)
                        for v, p in zip(run.scenario.vehicles, poses, strict=True)
                    ],
                ],
            }
        )
        source = dict(
            kind=config.source_kind,
            run=config.source_run,
            frame=config.source_frame,
            state_sha256=frame.state_sha256,
            frame_sha256=run.frames[config.source_frame].sha256,
            vehicles=[v.model_dump(mode="json") for v in run.scenario.vehicles],
            poses=[p.model_dump(mode="json") for p in poses],
        )
        tx = [
            CoverageTx(
                id=e.id, position_m=e.position_m, power_dbm=run.scenario.solver.transmit_power_dbm
            )
            for e in entities
            if e.kind == "transmitter"
        ]
    elif scene.scene.kind == "urban":
        from wave_twin.scene_import import load_scene

        defaults = load_scene(config.scene_id).defaults
        tx = [
            CoverageTx(id=e.id, position_m=e.position_m, power_dbm=defaults.transmit_power_dbm)
            for e in defaults.entities
            if e.kind == "transmitter"
        ]
    else:
        position = (-5, -5, 6) if config.scene_id == "dynamic-reflection" else (-10, 0, 8)
        tx = [CoverageTx(id="tx-01", position_m=position)]
    if config.transmitters:
        tx = config.transmitters
    config = CoverageConfig.model_validate(
        {**config.model_dump(), "transmitters": [t.model_dump() for t in tx]}
    )
    # Reject sources on a scientific face: surface-launched SBR is degenerate.
    import numpy as np

    for mesh in manifest.meshes:
        if mesh.role != "electromagnetic":
            continue
        triangles = np.asarray(mesh.vertices_m)[np.asarray(mesh.triangles)]
        a = triangles[:, 0]
        u = triangles[:, 1] - a
        v = triangles[:, 2] - a
        normal = np.cross(u, v)
        length = np.linalg.norm(normal, axis=1)
        for transmitter in tx:
            delta = np.asarray(transmitter.position_m) - a
            close = np.abs(np.sum(delta * normal, axis=1)) <= 0.01 * length
            for i in np.flatnonzero(close & (length > 1e-12)):
                uv = np.linalg.lstsq(np.stack([u[i], v[i]], axis=1), delta[i], rcond=None)[0]
                if min(uv) >= -1e-7 and sum(uv) <= 1 + 1e-7:
                    raise ValueError("Transmitter lies on an electromagnetic face")
    versions = package_versions()
    data = dict(
        config=config.model_dump(mode="json"),
        scene=manifest.model_dump(mode="json"),
        scene_sha256=scene.scene_sha256,
        geometry_sha256=content_hash(manifest),
        source=source,
        view=scene.model_dump(mode="json"),
        solver_versions={k: versions.get(k) for k in ("sionna-rt", "mitsuba", "drjit")},
        adapter="coverage-7.0",
    )
    return data


def create_run(identity, config, root=RUNS):
    started = time.perf_counter()
    data = snapshot(config)
    directory = root / safe_id(identity)
    directory.mkdir(parents=True, exist_ok=False)
    atomic_json(directory / "snapshot.json", data)
    run = CoverageRun(
        id=identity,
        config=CoverageConfig.model_validate(data["config"]),
        cache_key=json_hash(data),
        preparation_time_s=time.perf_counter() - started,
        created_at=now(),
        updated_at=now(),
    )
    save_run(run, root)
    return run


def save_run(run, root=RUNS):
    run.updated_at = now()
    atomic_json(root / safe_id(run.id) / "run.json", run.model_dump(mode="json"))


def read_run(identity, root=RUNS):
    run = CoverageRun.model_validate_json(read_atomic_text(root / safe_id(identity) / "run.json"))
    if run.id != identity:
        raise ValueError("Coverage identity mismatch")
    return run


def read_snapshot(identity, root=RUNS):
    run = read_run(identity, root)
    data = json.loads(read_atomic_text(root / identity / "snapshot.json"))
    if json_hash(data) != run.cache_key:
        raise ValueError("Coverage snapshot checksum mismatch")
    return data


def result(identity, root=RUNS, verify=True):
    exclusion = root / safe_id(identity) / "excluded.json"
    if exclusion.is_file():
        raise ValueError(
            "Excluded exploratory coverage: " + json.loads(exclusion.read_text())["reason"]
        )
    run = read_run(identity, root)
    if run.state != "completed":
        raise ValueError("Coverage result is not complete")
    raw = (root / identity / "result.json").read_bytes()
    seal = root / identity / "result.sha256"
    if not seal.is_file() or seal.read_text().strip() != digest(raw):
        raise ValueError("Coverage metadata checksum mismatch")
    data = json.loads(raw)
    if data["cache_key"] != run.cache_key:
        raise ValueError("Result identity mismatch")
    if verify:
        for name, entry in data["files"].items():
            if Path(name).name != name:
                raise ValueError("Unsafe artifact name")
            p = root / identity / name
            if p.stat().st_size != entry["bytes"] or digest(p.read_bytes()) != entry["sha256"]:
                raise ValueError("Corrupt coverage artifact: " + name)
    return data


def arrays(identity, root=RUNS):
    import numpy as np

    result(identity, root)
    with np.load(root / identity / "arrays.npz", allow_pickle=False) as data:
        return {k: data[k] for k in data.files}
