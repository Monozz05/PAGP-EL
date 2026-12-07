import json, subprocess, sys
from pathlib import Path
from datetime import datetime, timezone
from wave_twin.coverage_contracts import CoverageConfig
from wave_twin import coverage_storage as store
from filelock import FileLock


def main():
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = Path("docs/phase7") / ("snapshots-" + stamp)
    out.mkdir()
    rows = []
    with FileLock(store.RUNS / ".supervisor.lock", timeout=0):
        for name, run, height in [
            ("controlled", "p3-los-obstruction-full-20261206T164652Z", 1.0),
            ("urban", "p3-urban-heldout-los-distance-k4-20261206T164652Z", 1.5),
        ]:
            from wave_twin.research_storage import read_run

            source = read_run(run)
            for frame in [0, 8, 16]:
                c = CoverageConfig(
                    scene_id=source.scenario.scene_id,
                    source_kind="research",
                    source_run=run,
                    source_frame=frame,
                    center_m=(0, 0) if name == "controlled" else (2, 2.5),
                    size_m=(40, 30) if name == "controlled" else (332, 331),
                    cell_size_m=1 if name == "controlled" else 2,
                    height_m=height,
                    max_depth=0 if name == "controlled" else 1,
                    samples_per_tx=1000000,
                )
                identity = f"p7-verified-{name}-{frame}-{stamp}"
                store.create_run(identity, c)
                command = [sys.executable, "-m", "wave_twin.coverage_worker", "--run-id", identity]
                r = subprocess.run(command, capture_output=True, text=True, timeout=600)
                (out / (name + str(frame) + ".log")).write_text(r.stdout + r.stderr)
                rows.append(
                    dict(
                        name=name, frame=frame, id=identity, exit_code=r.returncode, command=command
                    )
                )
                (out / "execution.json").write_text(json.dumps(rows, indent=2))
                print(identity, r.returncode, flush=True)
                assert r.returncode == 0
    print(out)


if __name__ == "__main__":
    main()
