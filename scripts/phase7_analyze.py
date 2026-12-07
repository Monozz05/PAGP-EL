"""Offline evaluation only; never supplies reference errors to native computation."""

import json
from pathlib import Path
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from wave_twin import coverage_storage as store
from wave_twin.coverage_math import power

ROOT = Path(__file__).resolve().parents[1]


def main():
    out = ROOT / "docs/phase7/analysis"
    out.mkdir(exist_ok=True)
    matrix = ROOT / "docs/phase7/evaluation-20261206T215217Z"
    execution = json.loads((matrix / "execution.json").read_text())
    ids = {r["name"]: r["id"] for r in execution}
    measurements = json.loads((matrix / "analysis.json").read_text())
    convergence = [r for r in measurements if r["name"].startswith("free-")]
    assert max(r["relative_rmse"] for r in convergence if "500000" in r["name"]) < 0.01
    assert max(r["relative_rmse"] for r in convergence if "100000-" in r["name"]) < 0.03
    # Same sampling setup, power-only modification; output gain is power independent.
    low = store.arrays(ids["free-100000-42"])["gain"]
    high = store.arrays(ids["power"])["gain"]
    np.testing.assert_allclose(high, low, rtol=1e-5, atol=1e-14)
    valid = (low > 0) & (high > 0)
    difference = 10 * np.log10(power(high, 40)[valid] / power(low, 30)[valid])
    np.testing.assert_allclose(difference, 10, atol=1e-3)
    snapshots = json.loads(
        (ROOT / "docs/phase7/snapshots-20261206T215405Z/execution.json").read_text()
    )
    dynamic = {}
    for kind in ["controlled", "urban"]:
        entries = [r for r in snapshots if r["name"] == kind]
        maps = [store.arrays(r["id"]) for r in entries]
        before, during, after = [a["gain"][0] for a in maps]
        dynamic[kind] = dict(
            ids=[r["id"] for r in entries],
            before_during_relative_l1=float(np.abs(before - during).sum() / before.sum()),
            changed_cells=int(np.count_nonzero(before != during)),
            geometry_hashes=[store.result(r["id"])["geometry_sha256"] for r in entries],
        )
        assert len(set(dynamic[kind]["geometry_hashes"])) == 3
        if kind == "controlled":
            xyz = maps[0]["centers"]
            shadow = (xyz[:, :, 0] > 3) & (np.abs(xyz[:, :, 1]) < 1)
            means = [float(a["gain"][0][shadow].mean()) for a in maps]
            dynamic[kind]["shadow_region_mean_gain"] = means
            assert means[0] > 0 and means[1] == 0 and np.isclose(means[2], means[0], rtol=0.001)
            fig, axes = plt.subplots(1, 3, figsize=(12, 4), layout="constrained")
            for ax, g, title in zip(axes, [before, during, after], ["Before", "During", "After"]):
                db = np.full_like(g, np.nan)
                positive = g > 0
                db[positive] = 10 * np.log10(g[positive]) + 30
                im = ax.imshow(
                    db,
                    origin="lower",
                    extent=(-20, 20, -15, 15),
                    vmin=-70,
                    vmax=-20,
                    cmap="viridis",
                )
                ax.set_title(title)
                ax.set_xlabel("East (m)")
            axes[0].set_ylabel("North (m)")
            fig.colorbar(im, ax=axes, label="RSS estimate (dBm); blank = zero estimate")
            fig.savefig(out / "controlled-obstruction.png", dpi=160)
            plt.close(fig)
    urban = []
    for r in execution:
        if r["name"].startswith("urban-"):
            data = store.result(r["id"])
            cfg = data["config"]
            stats = data["statistics"][cfg["transmitters"][0]["id"]]["outdoor"]
            urban.append(
                dict(
                    id=r["id"],
                    cell_m=cfg["cell_size_m"],
                    height_m=cfg["height_m"],
                    shape=data["shape"],
                    solver_s=data["timings_s"]["solver"],
                    total_s=data["timings_s"]["total"],
                    device_snapshot_mib=data["gpu_after"]["device_used_mib"],
                    stats=stats,
                )
            )
    fig, ax = plt.subplots(figsize=(6, 4), layout="constrained")
    for seed in [11, 29, 42]:
        rs = [r for r in convergence if r["name"].endswith("-" + str(seed))]
        ax.loglog(
            [int(r["name"].split("-")[1]) for r in rs],
            [100 * r["relative_rmse"] for r in rs],
            "o-",
            label=f"seed {seed}",
        )
    ax.set(
        xlabel="Samples per transmitter",
        ylabel="Relative RMSE (%)",
        title="Free-space cell-average convergence",
    )
    ax.legend()
    ax.grid(alpha=0.2)
    fig.savefig(out / "sampling-convergence.png", dpi=160)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    rs = sorted([r for r in urban if r["height_m"] == 1.5], key=lambda r: r["cell_m"])
    axes[0].plot([r["cell_m"] for r in rs], [r["solver_s"] for r in rs], "o-")
    axes[0].set(xlabel="Cell width (m)", ylabel="Native solver time (s)")
    axes[1].plot(
        [r["cell_m"] for r in rs],
        [100 * r["stats"]["positive_cells"] / r["stats"]["eligible_cells"] for r in rs],
        "o-",
    )
    axes[1].set(xlabel="Cell width (m)", ylabel="Positive estimates / eligible outdoor cells (%)")
    fig.suptitle("Indiranagar: fixed 500,000 samples, 1.5 m plane")
    fig.savefig(out / "urban-resolution.png", dpi=160)
    plt.close(fig)
    report = dict(
        convergence=convergence,
        power_change_db_min=float(difference.min()),
        power_change_db_max=float(difference.max()),
        dynamic=dynamic,
        urban=urban,
        limitations=[
            "Direct Fibonacci lattice sampling is nearly seed invariant; repetitions are not independent uncertainty draws",
            "Original coplanar controlled snapshots and source-on-wall reflection attempts are excluded from validation",
            "Initial urban snapshots without vehicles correctly had nearly identical maps; corrected vehicle snapshots are separately named",
            "No calibrated physical-world validation",
            "Native Sionna coverage is not incremental-method spatial acceleration",
        ],
    )
    (out / "results.json").write_text(json.dumps(report, indent=2))
    print(
        json.dumps(
            {
                "power_db_range": [report["power_change_db_min"], report["power_change_db_max"]],
                "urban_cases": len(urban),
                "dynamic": dynamic,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
