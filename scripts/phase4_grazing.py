"""Read-only Sionna grazing investigation; no tolerance/production guard changes."""

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
import numpy as np
from wave_twin.contracts import EntityState
from wave_twin.electromagnetics import C, itu_slab, path_coefficient
from wave_twin.lease import GpuLease
from wave_twin.static_engine import adapt_scene
from wave_twin.static_validation import reflector_fixture
from wave_twin.storage import content_hash
from wave_twin.topology import (
    SurfaceIndex,
    extract_topology,
    reconstruct,
    Visibility,
    Reconstruction,
)
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]


def main():
    out = ROOT / "docs/phase4" / ("grazing-" + datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ"))
    out.mkdir(parents=True)
    report = {
        "status": "running",
        "purpose": "Controlled analytic/float64/float32/offset/Sionna diagnostic; unchanged production guard",
        "cases": [],
    }
    with GpuLease():
        import mitsuba as mi

        mi.set_variant("cuda_ad_mono_polarized")
        import drjit as dr
        import sionna.rt as rt
        from sionna.rt.utils import offset_p
        from sionna.rt.constants import EPSILON_FLOAT

        report["sionna_ray_offset_epsilon"] = float(EPSILON_FLOAT)
        source = Path(rt.__file__).parent
        report["source_sha256"] = {
            str(p.relative_to(source)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [
                source / "constants.py",
                source / "utils/ray_tracing.py",
                source / "path_solvers/image_method.py",
            ]
        }
        solver = rt.PathSolver(deterministic=True)
        for scale, translation, orientation in [
            (0.1, 0, 0),
            (1, 0, 0),
            (1, 0, 37),
            (10, 0, 0),
            (1, 2000, 90),
        ]:
            theta = np.deg2rad(orientation)
            co, si = np.cos(theta), np.sin(theta)
            rot = np.array([[1, 0, 0], [0, co, -si], [0, si, co]])
            center = np.array([translation, 0, 20 * scale])
            normal = rot @ np.array([0, -1, 0])
            for angle in [0, 20, 60, 70, 78, 78.463040967, 79, 85, 89]:
                if orientation == 90 and angle == 0:
                    continue
                for material in ["concrete", "glass", "metal"]:
                    scene, config = reflector_fixture()
                    config.frequency_hz = 3.5e9
                    scene.materials[0].radio_model = material
                    scene.meshes[0].vertices_m = [
                        tuple(rot @ v + center)
                        for v in np.array(
                            [[-200, 0, -200], [200, 0, -200], [200, 0, 200], [-200, 0, 200]]
                        )
                        * scale
                    ]
                    tangent = np.tan(np.deg2rad(angle))
                    tx = rot @ np.array([-5 * tangent, -5, 0]) * scale + center
                    rx = rot @ np.array([7 * tangent, -7, 0]) * scale + center
                    config.entities = [
                        EntityState(id="tx", kind="transmitter", position_m=tuple(tx)),
                        EntityState(id="rx", kind="receiver", position_m=tuple(rx)),
                    ]
                    indexed = SurfaceIndex(scene.meshes, content_hash(scene))
                    topology = extract_topology(
                        SimpleNamespace(
                            id="probe",
                            transmitter_id="tx",
                            receiver_id="rx",
                            interaction_object_ids=["wall"],
                        ),
                        SimpleNamespace(primitive_indices=[0]),
                        indexed,
                        "grazing-probe",
                        0,
                    )
                    candidate = reconstruct(topology, config.entities, indexed)

                    def intersect(dtype):
                        a, b, p, n = [np.asarray(v, dtype=dtype) for v in (tx, rx, center, normal)]
                        image = a - 2 * np.dot(a - p, n) * n
                        return image + np.dot(p - image, n) / np.dot(b - image, n) * (b - image)

                    cpu = intersect(np.float64)
                    float32 = intersect(np.float32)
                    im = tx - 2 * np.dot(tx - center, normal) * normal
                    offset = np.array(
                        offset_p(mi.Point3f(im), mi.Vector3f(rx - im), mi.Normal3f(normal))
                    ).reshape(3)
                    predicted = rx + np.dot(center - rx, normal) / np.dot(offset - rx, normal) * (
                        offset - rx
                    )
                    loaded, _, _ = adapt_scene(scene, config, ROOT / ".runtime/phase4-grazing")
                    paths = solver(
                        loaded,
                        max_depth=1,
                        los=False,
                        specular_reflection=True,
                        diffuse_reflection=False,
                        refraction=False,
                        diffraction=False,
                        edge_diffraction=False,
                        samples_per_src=50000,
                        max_num_paths_per_src=100000,
                        seed=91,
                    )
                    b, tau = paths.cir(normalize_delays=False, out_type="numpy")
                    dr.sync_thread()
                    valid = np.flatnonzero(np.asarray(paths.valid).ravel())
                    row = {
                        "scale": scale,
                        "translation_m": translation,
                        "orientation_deg": orientation,
                        "angle_deg": angle,
                        "material": material,
                        "sionna_valid_paths": len(valid),
                        "cpu_analytic_point_error_m": float(np.linalg.norm(cpu - center)),
                        "float32_analytic_point_error_m": float(np.linalg.norm(float32 - center)),
                        "offset_predicted_error_m": float(np.linalg.norm(predicted - center)),
                        "production_status": candidate.status,
                        "production_reason": candidate.reason,
                        "finite_surface_status": next(iter(indexed.surfaces.values())).locate(cpu)[
                            0
                        ],
                    }
                    checked = Visibility(scene.meshes).validate(
                        Reconstruction(
                            "valid",
                            "analytic_probe",
                            [tuple(tx), tuple(cpu), tuple(rx)],
                            [0],
                            next(iter(indexed.surfaces.values())),
                        )
                    )
                    row["analytic_visibility_status"] = checked.status
                    if len(valid) == 1:
                        i = valid[0]
                        point = np.asarray(paths.vertices).reshape(-1, 3)[i]
                        actual_a = complex(
                            np.asarray(paths.a[0]).ravel()[i], np.asarray(paths.a[1]).ravel()[i]
                        )
                        actual_b = complex(b.ravel()[i])
                        delay = float(tau.ravel()[i])
                        expected_b, expected_a, length, expected_delay = path_coefficient(
                            [tx, cpu, rx],
                            config.frequency_hz,
                            normal,
                            itu_slab(material, config.frequency_hz),
                        )
                        spread = C / (4 * np.pi * config.frequency_hz * length)
                        phase_budget = (
                            2e-5
                            + 4 * np.finfo(np.float32).eps * 2 * np.pi * config.frequency_hz * delay
                        )
                        row.update(
                            point_sionna=point.tolist(),
                            sionna_analytic_point_error_m=float(np.linalg.norm(point - center)),
                            sionna_offset_prediction_residual_m=float(
                                np.linalg.norm(point - predicted)
                            ),
                            sionna_geometric_length_error_m=float(
                                abs(
                                    np.linalg.norm(point - tx) + np.linalg.norm(rx - point) - length
                                )
                            ),
                            delay_length_error_m=abs(delay - expected_delay) * C,
                            carrier_free_normalized_error=abs(actual_a - expected_a) / spread,
                            baseband_normalized_error=abs(actual_b - expected_b) / spread,
                            carrier_convention_error=abs(
                                actual_b
                                - expected_a * np.exp(-2j * np.pi * config.frequency_hz * delay)
                            )
                            / spread,
                            carrier_convention_budget=float(phase_budget),
                            baseband_budget=float(
                                phase_budget
                                + 2 * np.pi * config.frequency_hz * abs(delay - expected_delay)
                            ),
                        )
                        row["strict_geometry_pass"] = (
                            row["sionna_analytic_point_error_m"] < 0.001
                            and row["delay_length_error_m"] < 0.001
                        )
                        row["strict_em_pass"] = (
                            row["carrier_free_normalized_error"] < 2e-5
                            and row["baseband_normalized_error"] < row["baseband_budget"]
                            and row["carrier_convention_error"] < phase_budget
                        )
                    report["cases"].append(row)
                    (out / "grazing.json").write_text(
                        json.dumps(report, indent=2, default=lambda x: x.item()) + "\n",
                        encoding="utf-8",
                    )
        report["status"] = "characterized_guard_unchanged"
        (out / "grazing.json").write_text(
            json.dumps(report, indent=2, default=lambda x: x.item()) + "\n", encoding="utf-8"
        )
        print(out, flush=True)


if __name__ == "__main__":
    main()
