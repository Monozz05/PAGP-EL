"""Owned isolated coverage cancellation/recovery probes. No GPU runtime in parent."""

import json, subprocess, sys, time
from pathlib import Path
from datetime import datetime, timezone
from wave_twin import coverage_storage as store
from wave_twin.coverage_contracts import CoverageConfig
from wave_twin.dynamic_jobs import DynamicJobs
from wave_twin.lease import GpuLease
from wave_twin.storage import atomic_json


def main():
    out = Path("docs/phase8") / (
        "lifecycle-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    )
    out.mkdir()
    root = out / "recordings"
    config = CoverageConfig(scene_id="bengaluru-indiranagar-1200", size_m=(20, 20), max_depth=0)
    manager = DynamicJobs(
        root, storage=store, worker_module="wave_twin.coverage_worker", id_prefix="coverage"
    )
    manager.start()
    results = {}
    try:
        with GpuLease():
            run = manager.submit(config)
            deadline = time.monotonic() + 10
            while manager.get(run.id).state == "pending" and time.monotonic() < deadline:
                time.sleep(0.05)
            assert manager.get(run.id).state == "initializing"
            manager.request(run.id, "cancel")
            while (
                manager.get(run.id).state not in ("cancelled", "failed")
                and time.monotonic() < deadline
            ):
                time.sleep(0.05)
            assert manager.get(run.id).state == "cancelled"
            results["lease_wait_cancel"] = manager.get(run.id).model_dump(mode="json")
        run = manager.submit(config)
        deadline = time.monotonic() + 180
        while (
            manager.get(run.id).state not in ("completed", "failed") and time.monotonic() < deadline
        ):
            time.sleep(0.1)
        assert manager.get(run.id).state == "completed"
        store.result(run.id, root)
        results["fresh_success"] = run.id
    finally:
        manager.close()
    before = (root / run.id / "arrays.npz").read_bytes()
    manager = DynamicJobs(root, storage=store, worker_module="wave_twin.coverage_worker")
    manager.start()
    try:
        assert store.arrays(run.id, root)["gain"].shape == (1, 4, 4)
        assert (root / run.id / "arrays.npz").read_bytes() == before
        results["replay_after_restart_unchanged"] = True
    finally:
        manager.close()
    # Abruptly terminate only this owned process while it waits on the lease.
    with GpuLease():
        interrupted = store.create_run("owned-interruption", config, root)
        with (out / "terminated-worker.log").open("w") as log:
            child = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "wave_twin.coverage_worker",
                    "--root",
                    str(root),
                    "--run-id",
                    interrupted.id,
                ],
                stdout=log,
                stderr=subprocess.STDOUT,
            )
            deadline = time.monotonic() + 10
            while (
                store.read_run(interrupted.id, root).state == "pending"
                and time.monotonic() < deadline
            ):
                time.sleep(0.05)
            child.kill()
            child.wait(timeout=10)
    manager = DynamicJobs(root, storage=store, worker_module="wave_twin.coverage_worker")
    manager.start()
    try:
        assert manager.get(interrupted.id).state == "failed"
        results["owned_termination_recovered"] = True
    finally:
        manager.close()
    atomic_json(out / "result.json", results)
    print(out)


if __name__ == "__main__":
    main()
