"""Small numerical sampling pilot, not evidence of physical accuracy or completeness."""
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from wave_twin.scene_import import SCENE_ID, load_scene
from wave_twin.storage import atomic_json
from wave_twin.urban_contracts import StaticResult

ROOT = Path(__file__).resolve().parents[1]


def signature(path):
    return (path.receiver_id, tuple(path.interaction_object_ids),
            tuple(tuple(round(v, 3) for v in point) for point in path.vertices_m[1:-1]))


def main():
    scene = load_scene(SCENE_ID)
    folder = ROOT / "docs" / "phase1" / ("sampling-" + datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ"))
    folder.mkdir(parents=True, exist_ok=False)
    results = []
    for samples in (100000, 200000, 500000):
        config = scene.defaults.model_copy(update={"samples_per_src": samples})
        config_path, output = folder / f"config-{samples}.json", folder / f"result-{samples}.json"
        atomic_json(config_path, config.model_dump(mode="json"))
        command = [sys.executable, "-m", "wave_twin", "solve", "--config", str(config_path),
                   "--run-id", f"sampling-{samples}", "--output", str(output)]
        completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=180)
        (folder / f"worker-{samples}.log").write_text(completed.stdout + completed.stderr, "utf-8")
        if completed.returncode:
            raise RuntimeError(f"Sampling pilot failed at {samples}: {completed.stdout}")
        results.append(StaticResult.model_validate_json(output.read_text("utf-8")))
        print(f"{samples} samples: {len(results[-1].frame.paths)} computed paths", flush=True)
    reference = results[-1]
    high = {signature(p): p for p in reference.frame.paths}
    comparisons = []
    for result in results[:-1]:
        low = {signature(p): p for p in result.frame.paths}
        common = high.keys() & low.keys()
        a = np.array([complex(low[k].coefficient_real, low[k].coefficient_imag) for k in sorted(common)])
        b = np.array([complex(high[k].coefficient_real, high[k].coefficient_imag) for k in sorted(common)])
        comparisons.append({"samples": result.config.samples_per_src, "reference_samples": 500000,
            "common_paths": len(common), "only_lower_budget": len(low.keys()-high.keys()),
            "only_higher_budget": len(high.keys()-low.keys()),
            "common_path_coefficient_relative_l2": float(np.linalg.norm(a-b)/np.linalg.norm(b)) if len(common) and np.linalg.norm(b) else None,
            "links": [{"receiver_id": link.receiver_id, "coherent_power_difference_db":
                link.coherent_power_dbm - next(l for l in reference.links if l.receiver_id == link.receiver_id).coherent_power_dbm}
                for link in result.links]})
    baseline = StaticResult.model_validate_json((ROOT / "docs/phase1/urban-baseline-01.json").read_text("utf-8"))
    original = {signature(p):p for p in baseline.frame.paths}
    repeated = {signature(p):p for p in results[0].frame.paths}
    common = original.keys() & repeated.keys()
    repeat_error = max(abs(complex(original[k].coefficient_real,original[k].coefficient_imag)-
                           complex(repeated[k].coefficient_real,repeated[k].coefficient_imag)) for k in common)
    report = {"captured_at": datetime.now(UTC).isoformat(), "scene_sha256": scene.scene_sha256,
              "depth": 2, "seed": 91, "comparisons": comparisons,
              "independent_worker_repeat": {"same_topology_geometry_set": original.keys() == repeated.keys(),
                  "maximum_absolute_coefficient_difference": repeat_error},
              "limitations": ["One static scene, two receivers and one seed only.",
                  "No convergence or exhaustive completeness claim beyond the sampled settings.",
                  "Topology matching uses source object sequences and interaction points rounded to 1 mm.",
                  "Repeated identical seeds are a reproducibility check, not independent random samples."]}
    atomic_json(folder / "comparison.json", report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
