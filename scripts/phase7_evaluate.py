"""Representative bounded native radio-map experiments; immutable fresh recordings."""

import json, subprocess, sys, time
from pathlib import Path
from datetime import datetime, timezone
import numpy as np
from wave_twin.coverage_contracts import CoverageConfig, CoverageTx
from wave_twin import coverage_storage as store
from wave_twin.coverage_math import centers

ROOT = Path(__file__).resolve().parents[1]


def main():
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = ROOT / "docs/phase7" / ("evaluation-" + stamp)
    out.mkdir()
    cases = []
    base = CoverageConfig(
        scene_id="dynamic-free-space",
        center_m=(0, 0),
        size_m=(40, 30),
        cell_size_m=2,
        max_depth=0,
        transmitters=[CoverageTx(id="tx-01", position_m=(-10, 0, 8))],
    )
    for samples in [10000, 100000, 500000]:
        for seed in [11, 29, 42]:
            cases.append(
                (
                    f"free-{samples}-{seed}",
                    base.model_copy(update={"samples_per_tx": samples, "seed": seed}),
                )
            )
    for depth in [0, 1]:
        cases.append(
            (
                f"reflection-{depth}",
                base.model_copy(
                    update={
                        "scene_id": "dynamic-reflection",
                        "center_m": (0, -10),
                        "size_m": (16, 12),
                        "transmitters": [CoverageTx(id="tx", position_m=(-5, -5, 6))],
                        "max_depth": depth,
                        "samples_per_tx": 500000,
                    }
                ),
            )
        )
    urban = CoverageConfig.model_validate_json(
        (ROOT / "docs/phase7/urban-preview.json").read_text()
    )
    for cell, height in [(10, 1.5), (5, 1.5), (2, 1.5), (1, 1.5), (0.5, 1.5), (5, 5), (5, 10)]:
        cases.append(
            (
                f"urban-{cell}-{height}",
                urban.model_copy(
                    update={"cell_size_m": cell, "height_m": height, "samples_per_tx": 500000}
                ),
            )
        )
    cases.append(
        (
            "multi",
            base.model_copy(
                update={
                    "transmitters": [
                        CoverageTx(id="left", position_m=(-10, 0, 8), power_dbm=30),
                        CoverageTx(id="right", position_m=(10, 5, 8), power_dbm=20),
                    ],
                    "samples_per_tx": 100000,
                }
            ),
        )
    )
    cases.append(
        (
            "power",
            base.model_copy(
                update={
                    "transmitters": [CoverageTx(id="tx-01", position_m=(-10, 0, 8), power_dbm=40)],
                    "seed": 42,
                    "samples_per_tx": 100000,
                }
            ),
        )
    )
    for scenario, kind in [("p3-los-obstruction", "controlled"), ("p3-urban-heldout-los", "urban")]:
        source = None
        for p in sorted((ROOT / "data/research-runs").glob("*/run.json")):
            r = json.loads(p.read_text(encoding="utf-8"))
            if r["state"] == "completed" and r["scenario"]["id"] == scenario:
                source = r
                break
        assert source
        for frame in [0, 8, 16]:
            c = urban if kind == "urban" else base
            cases.append(
                (
                    f"snapshot-{kind}-{frame}",
                    c.model_copy(
                        update={
                            "scene_id": source["scenario"]["scene_id"],
                            "source_kind": "research",
                            "source_run": source["id"],
                            "source_frame": frame,
                            "transmitters": [],
                            "height_m": 1 if kind == "controlled" else 1.5,
                            "samples_per_tx": 500000,
                        }
                    ),
                )
            )
    rows = json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else []
    rows = [r for r in rows if not (store.RUNS / r["id"] / "excluded.json").exists()]
    completed_names = {r["name"] for r in rows if r["exit_code"] == 0}
    rows = [r for r in rows if r["exit_code"] == 0]
    for i, (name, c) in enumerate(cases):
        if name in completed_names:
            continue
        identity = f"p7-{name}-{stamp}".replace(".", "-")
        store.create_run(identity, c)
        command = [sys.executable, "-m", "wave_twin.coverage_worker", "--run-id", identity]
        start = time.perf_counter()
        r = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=600)
        (out / (name + ".log")).write_text(r.stdout + r.stderr, encoding="utf-8")
        row = dict(
            name=name,
            id=identity,
            command=command,
            exit_code=r.returncode,
            process_seconds=time.perf_counter() - start,
        )
        if r.returncode == 0:
            result = store.result(identity)
            row.update(shape=result["shape"], timings=result["timings_s"], gpu=result["gpu_after"])
        rows.append(row)
        (out / "execution.json").write_text(json.dumps(rows, indent=2))
        print(name, r.returncode, flush=True)
    # Analytical cell-average quadrature, not center-point Friis.
    grid = centers(base)
    truth = np.zeros(grid.shape[:2])
    tx = np.array(base.transmitters[0].position_m)
    for x in (np.arange(24) + 0.5) / 24 - 0.5:
        for y in (np.arange(24) + 0.5) / 24 - 0.5:
            delta = grid + np.array([x * 2, y * 2, 0]) - tx
            truth += (299792458 / 3.5e9 / (4 * np.pi)) ** 2 / np.sum(delta * delta, axis=-1) / 576
    analysis = []
    for r in rows:
        if r["exit_code"] != 0:
            continue
        a = store.arrays(r["id"])
        g = a["gain"]
        v = dict(name=r["name"], id=r["id"], positive=int((g > 0).sum()), zero=int((g == 0).sum()))
        if r["name"].startswith("free-"):
            v.update(
                relative_rmse=float(np.sqrt(np.mean((g[0] - truth) ** 2)) / np.mean(truth)),
                relative_bias=float(np.mean(g[0] - truth) / np.mean(truth)),
            )
        analysis.append(v)
    (out / "analysis.json").write_text(json.dumps(analysis, indent=2))
    np.save(out / "free-space-cell-average-reference.npy", truth)
    print(out, flush=True)
    if any(r["exit_code"] for r in rows):
        raise SystemExit(1)


if __name__ == "__main__":
    from filelock import FileLock

    with FileLock(store.RUNS / ".supervisor.lock", timeout=0):
        main()
