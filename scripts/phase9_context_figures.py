"""Actual geographic footprints and an explicitly non-measured workflow schematic."""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from wave_twin.evaluation import digest
from wave_twin.paths import PROJECT_ROOT
from wave_twin.scene_import import load_scene
from wave_twin.storage import atomic_json


def main(output):
    output.mkdir(parents=True, exist_ok=False)
    plt.rcParams.update({"font.size": 9, "svg.fonttype": "none", "pdf.fonttype": 42})
    scenes = [load_scene("bengaluru-indiranagar-300"), load_scene("bengaluru-indiranagar-1200")]
    fig, axes = plt.subplots(1, 2, figsize=(10, 5), sharex=True, sharey=True)
    metadata = []
    all_points = []
    for axis, label, scene in zip(axes, ["B1", "B2"], scenes, strict=True):
        for obj in scene.objects:
            if obj.category != "building":
                continue
            for ring in obj.rings_m:
                points = np.asarray(ring)
                if len(points):
                    axis.plot(points[:, 0], points[:, 1], color="#166c83", linewidth=.35)
                    all_points.extend(points[:, :2].tolist())
        axis.set_title(f"{label}: {scene.statistics.buildings} building footprints")
        axis.set_xlabel("East (m), common ENU origin")
        axis.set_aspect("equal")
        axis.grid(alpha=.15)
        path = PROJECT_ROOT / "data/scenes" / scene.scene.id / "scene.json"
        metadata.append(dict(scene_id=scene.scene.id, scene_sha256=scene.scene_sha256,
                             source_path=str(path), source_sha256=digest(path),
                             statistics=scene.statistics.model_dump(mode="json")))
    points = np.asarray(all_points)
    axes[0].set_xlim(points[:, 0].min()-10, points[:, 0].max()+10)
    axes[0].set_ylim(points[:, 1].min()-10, points[:, 1].max()+10)
    axes[0].set_ylabel("North (m), common ENU origin")
    fig.suptitle("Bengaluru Indiranagar: preserved authoritative footprint geometry")
    fig.text(.02, .015, "Identical axes and spatial scale. Footprint outlines only; no imagery or RF field measurements. OSM-derived geometry.", fontsize=7)
    fig.tight_layout(rect=(0, .04, 1, .96))
    save(fig, output, "01-b1-b2-geometry", dict(scenes=metadata))
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(10, 5))
    axis.set(xlim=(0, 10), ylim=(0, 5))
    axis.axis("off")
    boxes = [
        (1.5, 4, "Frozen scenes, motion,\nmethods, seeds, versions"),
        (5, 4, "Dedicated leased workers\nFULL / incremental / backend"),
        (8.5, 4, "Sealed authoritative\nframes and diagnostics"),
        (8.5, 2, "Offline exact pairing\nFULL is numerical reference"),
        (5, 2, "Declared run units\naccuracy, cost, uncertainty"),
        (1.5, 2, "Traceable tables, figures\nand recorded 3D inspection"),
    ]
    texts = [axis.text(x, y, label, ha="center", va="center",
                       bbox=dict(boxstyle="round,pad=.8", facecolor="#e2f0f2", edgecolor="#166c83"))
             for x, y, label in boxes]
    # Arrows connect box edges (fractions of each label's extent) so none crosses box text.
    edges = {(0, 1): ((1, .5), (0, .5)), (1, 2): ((1, .5), (0, .5)), (2, 3): ((.5, 0), (.5, 1)),
             (3, 4): ((0, .5), (1, .5)), (4, 5): ((0, .5), (1, .5))}
    for (a, b), (start, end) in edges.items():
        axis.annotate("", xy=end, xycoords=texts[b], xytext=start, textcoords=texts[a],
                      arrowprops=dict(arrowstyle="->", color="#166c83", shrinkA=14, shrinkB=14))
    axis.text(5, .7, "Separate auxiliary studies: HOLD-4 channels, native radio maps and custom visibility kernels.\nReference recordings never feed evaluated incremental decisions.", ha="center", va="center")
    fig.suptitle("WAVE TWIN evaluation workflow — architecture schematic")
    fig.text(.02, .015, "Schematic contains no benchmark values or measured propagation results.", fontsize=7)
    fig.tight_layout(rect=(0, .04, 1, .96))
    save(fig, output, "02-evaluation-workflow", dict(kind="architecture schematic", boxes=boxes))
    plt.close(fig)
    print(output)


def save(fig, output, name, data):
    for extension in ["svg", "pdf", "png"]:
        fig.savefig(output / f"{name}.{extension}", dpi=300)
    atomic_json(output / f"{name}-data.json", dict(generator_sha256=digest(Path(__file__)),
                data=data, files={ext: digest(output / f"{name}.{ext}") for ext in ["svg","pdf","png"]}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    main(parser.parse_args().output)
