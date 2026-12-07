"""Full recomputation reference. Call only from a dedicated, GPU-leased process."""

import os
import subprocess
import time
from datetime import UTC, datetime

import numpy as np

from wave_twin.contracts import PropagationPath, SimulationFrame
from wave_twin.environment import package_versions
from wave_twin.meshing import write_ply
from wave_twin.numerics import SPEED_OF_LIGHT_M_S as C_M_S
from wave_twin.paths import RUNTIME_ROOT
from wave_twin.storage import content_hash
from wave_twin.urban_contracts import LinkSummary, PathDetail, StaticResult


def gpu_snapshot():
    try:
        result = subprocess.run(
            [
                "nvidia-smi",
                "--id=0",
                "--query-gpu=name,memory.used,memory.total,driver_version",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        name, used, total, driver = [s.strip() for s in result.stdout.strip().split(",")]
        return {
            "name": name,
            "device_used_mib": float(used),
            "device_total_mib": float(total),
            "driver": driver,
            "scope": "device-wide instantaneous sample, not worker allocation or peak",
            "unavailable_reason": None,
        }
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return {
            "name": None,
            "device_used_mib": None,
            "device_total_mib": None,
            "unavailable_reason": str(exc),
        }


def adapt_scene(manifest, config, directory):
    import drjit as dr
    import mitsuba as mi

    mi.set_variant("cuda_ad_mono_polarized")
    import sionna.rt as rt

    scene = rt.load_scene()
    scene.frequency = config.frequency_hz
    scene.tx_array = rt.PlanarArray(
        num_rows=1,
        num_cols=1,
        vertical_spacing=0.5,
        horizontal_spacing=0.5,
        pattern="iso",
        polarization="V",
    )
    scene.rx_array = rt.PlanarArray(
        num_rows=1,
        num_cols=1,
        vertical_spacing=0.5,
        horizontal_spacing=0.5,
        pattern="iso",
        polarization="V",
    )
    materials = {
        m.id: rt.ITURadioMaterial(name="rf-" + m.id, itu_type=m.radio_model, thickness=0.1)
        for m in manifest.materials
        if m.radio_model is not None
    }
    objects, identity, maximum_error = [], {}, 0.0
    directory.mkdir(parents=True, exist_ok=True)
    for mesh in manifest.meshes:
        if mesh.role != "electromagnetic":
            continue
        if mesh.material_id not in materials:
            raise ValueError("Electromagnetic mesh has no radio material")
        filename = directory / f"{mesh.id}.ply"
        write_ply(mesh, filename)
        obj = rt.SceneObject(
            fname=str(filename), name=mesh.id, radio_material=materials[mesh.material_id]
        )
        params = mi.traverse(obj.mi_mesh)
        loaded_vertices = np.asarray(params["vertex_positions"]).reshape(-1, 3)
        loaded_faces = np.asarray(params["faces"]).reshape(-1, 3)
        if not np.array_equal(loaded_faces, mesh.triangles):
            raise ValueError("Solver adapter changed primitive order")
        error = float(np.max(np.abs(loaded_vertices - mesh.vertices_m)))
        # Require the exact expected float32 representation, not a scene-size
        # dependent absolute comparison. At 512-1024 m half an ULP is 30.52 um.
        # This detects even a one-ULP loading error; the 1 mm path gate is unchanged.
        expected_vertices = np.asarray(mesh.vertices_m, dtype=np.float32)
        if not np.array_equal(loaded_vertices, expected_vertices) or error > 0.001:
            raise ValueError(f"Solver geometry changed coordinates by {error} m")
        maximum_error = max(maximum_error, error)
        identity[int(obj.object_id)] = mesh
        objects.append(obj)
    if objects:
        scene.add(objects)
    for entity in config.entities:
        if entity.kind == "transmitter":
            scene.add(
                rt.Transmitter(
                    name=entity.id,
                    position=list(entity.position_m),
                    power_dbm=config.transmit_power_dbm,
                )
            )
        else:
            scene.add(rt.Receiver(name=entity.id, position=list(entity.position_m)))
    dr.sync_thread()
    return scene, identity, maximum_error


def geometric_details(path, primitive_ids, meshes):
    vertices = np.asarray(path.vertices_m, dtype=float)
    length = float(np.linalg.norm(np.diff(vertices, axis=0), axis=1).sum())
    surface_error, specular_error = 0.0, 0.0
    materials = []
    for i, (object_id, primitive) in enumerate(
        zip(path.interaction_object_ids, primitive_ids, strict=True)
    ):
        mesh = meshes[object_id]
        if primitive < 0 or primitive >= len(mesh.triangles):
            raise ValueError("Invalid primitive identity in solver output")
        triangle = np.asarray(mesh.vertices_m)[list(mesh.triangles[primitive])]
        a, b, c = triangle
        normal = np.cross(b - a, c - a)
        normal /= np.linalg.norm(normal)
        point = vertices[i + 1]
        distance = abs(float(np.dot(point - a, normal)))
        uv, _, _, _ = np.linalg.lstsq(np.stack([b - a, c - a], axis=1), point - a, rcond=None)
        if min(uv) < -1e-3 or sum(uv) > 1 + 1e-3 or distance > 0.005:
            raise ValueError(
                f"Interaction does not lie on its authoritative triangle: {object_id}/{primitive}"
            )
        incoming = point - vertices[i]
        outgoing = vertices[i + 2] - point
        incoming /= np.linalg.norm(incoming)
        outgoing /= np.linalg.norm(outgoing)
        reflection = incoming - 2 * np.dot(incoming, normal) * normal
        error = float(np.linalg.norm(outgoing - reflection))
        if error > 0.002:
            raise ValueError("Path fails specular geometry check")
        surface_error = max(surface_error, distance)
        specular_error = max(specular_error, error)
        materials.append(mesh.material_id)
    delay_error = abs(length - path.delay_s * C_M_S)
    if delay_error > 0.005:
        raise ValueError("Path delay disagrees with geometric length")
    coefficient = complex(path.coefficient_real, path.coefficient_imag)
    return PathDetail(
        path_id=path.id,
        length_m=length,
        gain_db=float(20 * np.log10(abs(coefficient))) if abs(coefficient) > 0 else None,
        primitive_indices=primitive_ids,
        material_ids=materials,
        maximum_surface_error_m=surface_error,
        maximum_specular_error=specular_error,
        delay_length_error_m=delay_error,
    )


def extract(paths, identity, manifest, config, run_id):
    receivers = [e for e in config.entities if e.kind == "receiver"]
    transmitter = next(e for e in config.entities if e.kind == "transmitter")
    valid = np.asarray(paths.valid).reshape(len(receivers), -1)
    if np.count_nonzero(valid) > 5000:
        raise ValueError(
            "Result exceeds 5000-path export budget; reduce receivers or reflection depth"
        )
    count = valid.shape[1]
    coefficients, delays = paths.cir(normalize_delays=False, out_type="numpy")
    coefficients = coefficients.reshape(len(receivers), count)
    delays = delays.reshape(len(receivers), count)
    interactions = np.asarray(paths.interactions)
    depth = interactions.shape[0]
    interactions = interactions.reshape(depth, len(receivers), count)
    objects = np.asarray(paths.objects).reshape(depth, len(receivers), count)
    primitives = np.asarray(paths.primitives).reshape(depth, len(receivers), count)
    vertices = np.asarray(paths.vertices).reshape(depth, len(receivers), count, 3)
    extracted, details, links = [], [], []
    meshes = {m.id: m for m in manifest.meshes}
    for r, receiver in enumerate(receivers):
        link_paths = []
        for p in np.flatnonzero(valid[r]):
            active = np.flatnonzero(interactions[:, r, p])
            if any(interactions[d, r, p] != 1 for d in active):
                raise ValueError("Unexpected interaction: Phase 1 permits only specular reflection")
            object_ids = [identity[int(objects[d, r, p])].id for d in active]
            primitive_ids = [int(primitives[d, r, p]) for d in active]
            points = [
                transmitter.position_m,
                *[tuple(float(v) for v in vertices[d, r, p]) for d in active],
                receiver.position_m,
            ]
            coefficient = complex(coefficients[r, p])
            path = PropagationPath(
                id=f"{receiver.id}-path-{len(link_paths):04d}",
                transmitter_id=transmitter.id,
                receiver_id=receiver.id,
                vertices_m=points,
                interaction_object_ids=object_ids,
                kind="specular" if len(active) else "los",
                state="computed",
                delay_s=float(delays[r, p]),
                coefficient_real=coefficient.real,
                coefficient_imag=coefficient.imag,
            )
            details.append(geometric_details(path, primitive_ids, meshes))
            link_paths.append(path)
        extracted.extend(link_paths)
        a = np.array([complex(p.coefficient_real, p.coefficient_imag) for p in link_paths])
        tau = np.array([p.delay_s for p in link_paths])
        powers = np.abs(a) ** 2
        total = float(powers.sum())
        coherent = float(abs(a.sum()) ** 2)
        mean = float(np.dot(powers, tau) / total) if total else 0
        links.append(
            LinkSummary(
                receiver_id=receiver.id,
                path_count=len(link_paths),
                los_count=sum(p.kind == "los" for p in link_paths),
                reflected_count=sum(p.kind == "specular" for p in link_paths),
                coherent_power_dbm=config.transmit_power_dbm + 10 * np.log10(coherent)
                if coherent > 0
                else None,
                incoherent_power_dbm=config.transmit_power_dbm + 10 * np.log10(total)
                if total > 0
                else None,
                rms_delay_spread_s=float(np.sqrt(np.dot(powers, (tau - mean) ** 2) / total))
                if total
                else None,
                unavailable_reason=None
                if total > 0
                else "No nonzero paths found within configured model and sampling budget",
            )
        )
    frame = SimulationFrame(
        run_id=run_id,
        scene_id=manifest.id,
        scene_sha256=content_hash(manifest),
        frame_index=0,
        simulation_time_s=0,
        frequency_hz=config.frequency_hz,
        provenance="sionna_rt",
        purpose="research" if manifest.kind == "urban" else "compatibility_fixture",
        entities=config.entities,
        paths=extracted,
    )
    return frame, details, links


def solve(manifest, config, run_id, *, progress=lambda stage: None):
    start = time.perf_counter()
    progress("Loading CUDA and canonical geometry")
    scene, identity, error = adapt_scene(
        manifest, config, RUNTIME_ROOT / "meshes" / content_hash(manifest)
    )
    import drjit as dr
    import mitsuba as mi
    import sionna.rt as rt

    built = time.perf_counter()
    solver = rt.PathSolver(deterministic=True)
    settings = dict(
        max_depth=config.max_depth,
        samples_per_src=config.samples_per_src,
        max_num_paths_per_src=config.max_num_paths_per_src,
        synthetic_array=True,
        los=config.los,
        specular_reflection=config.specular_reflection,
        diffuse_reflection=False,
        refraction=False,
        diffraction=False,
        edge_diffraction=False,
        seed=config.seed,
    )
    progress("Initial full trace / kernel warm-up")
    initial = solver(scene, **settings)
    dr.eval(initial.a, initial.tau)
    dr.sync_thread()
    warmed = time.perf_counter()
    del initial
    progress("Measured full recomputation")
    paths = solver(scene, **settings)
    dr.eval(paths.a, paths.tau)
    dr.sync_thread()
    traced = time.perf_counter()
    progress("Validating and serializing propagation paths")
    frame, details, links = extract(paths, identity, manifest, config, run_id)
    extracted = time.perf_counter()
    memory = gpu_snapshot()
    result = StaticResult(
        id=run_id,
        created_at=datetime.now(UTC).isoformat(),
        config=config,
        config_sha256=content_hash(config),
        frame=frame,
        path_details=details,
        links=links,
        packages=package_versions(),
        timings_s={
            "scene_build_and_imports": built - start,
            "initial_trace_and_jit": warmed - built,
            "steady_full_trace": traced - warmed,
            "extraction_and_validation": extracted - traced,
            "worker_compute_total": extracted - start,
        },
        adapter=mi.variant(),
        geometry_maximum_error_m=error,
        worker_pid=os.getpid(),
        gpu_memory=memory,
        limitations=[
            (
                "Geometrical-optics LOS and specular reflection only; diffraction, "
                "refraction and diffuse scattering disabled."
            ),
            "Finite candidate sampling is not an exhaustive path-completeness guarantee.",
            (
                "Isotropic vertically polarized single-element antennas; carrier baseband "
                "coefficients from cir(normalize_delays=False)."
            ),
            (
                "Coherent power is narrowband |sum a|²; incoherent power sums |a|². "
                "Neither is field-measured validation."
            ),
            (
                "Steady trace is synchronized wall time in this worker after one "
                "identical warm-up; scene build, extraction and process startup excluded."
            ),
        ],
    )
    return result
