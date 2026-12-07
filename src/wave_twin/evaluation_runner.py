"""Sequential resumable experiments. Workers retain the machine-wide GPU lease."""

import argparse
import json
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import psutil
from filelock import FileLock

from wave_twin.dynamic_storage import now
from wave_twin.evaluation import digest, load_plan, validate_artifact, verify_seal
from wave_twin.gpu.telemetry import snapshot
from wave_twin.paths import PROJECT_ROOT
from wave_twin.research_storage import create_run, read_run
from wave_twin.storage import atomic_json, content_hash


class ProcessClock:
    """Observe process exit independently of blocking telemetry and file reads."""

    def __init__(self, child, start):
        self.finished = threading.Event()
        self.elapsed_s = None

        def wait():
            child.wait()
            self.elapsed_s = time.perf_counter() - start
            self.finished.set()

        self.thread = threading.Thread(target=wait, daemon=True)
        self.thread.start()


def execute(directory: Path, *, retry_failed=False, limit=None):
    if limit is not None and limit < 0:
        raise ValueError("Trial limit must be nonnegative")
    plan = load_plan(directory)
    plan_hash = digest(directory / "plan.json")
    root = directory / "runs"
    root.mkdir(exist_ok=True)
    report_path = directory / "progress.json"
    report = (
        json.loads(report_path.read_text())
        if report_path.exists()
        else {"plan_sha256": plan_hash, "created_at": now(), "trials": {}, "events": []}
    )
    if report["plan_sha256"] != plan_hash:
        raise ValueError("Progress manifest belongs to another plan")

    def save():
        report["updated_at"] = now()
        atomic_json(report_path, report)

    executed = 0
    with (
        FileLock(str(directory / "runner.lock"), timeout=0),
        FileLock(str(root) + ".supervisor.lock", timeout=0),
    ):
        report["state"] = "running"
        save()
        for trial in plan.trials:
            previous = report["trials"].get(trial.id)
            if previous and previous["state"] == "completed":
                verify_seal(trial, root / previous["run_id"], root, plan_hash)
                continue
            if (directory / "cancel.request").exists():
                report["state"] = "cancelled"
                break
            if previous and previous.get("pid") and psutil.pid_exists(previous["pid"]):
                try:
                    command = psutil.Process(previous["pid"]).cmdline()
                except psutil.NoSuchProcess:
                    command = []
                if previous["run_id"] in command:
                    raise RuntimeError("Previous owned worker still active; do not duplicate it")
            if previous and not retry_failed:
                report["state"] = "failed-needs-explicit-retry"
                break
            if limit is not None and executed >= limit:
                report["state"] = "checkpointed"
                break
            if shutil.disk_usage(directory).free < plan.minimum_free_bytes:
                report["state"] = "insufficient-disk"
                break
            load_plan(
                directory
            )  # Recheck frozen code and dependency identities before every worker.
            attempt = 1 + len(list(root.glob(trial.id + "-a*")))
            identity = f"{trial.id}-a{attempt:03d}"
            create_run(identity, trial.request, root)
            command = [
                sys.executable,
                "-m",
                "wave_twin.research_worker",
                "--root",
                str(root),
                "--run-id",
                identity,
            ]
            row = dict(
                run_id=identity,
                state="running",
                started_at=now(),
                command=command,
                request_sha256=content_hash(trial.request),
                samples=[],
                device_samples=[],
                frames=0,
            )
            if previous:
                report["events"].append(dict(trial=trial.id, previous_attempt=previous))
            report["trials"][trial.id] = row
            start = time.perf_counter()
            with (root / identity / "worker.log").open("w", encoding="utf-8") as log:
                child = subprocess.Popen(
                    command,
                    cwd=PROJECT_ROOT,
                    stdout=log,
                    stderr=log,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                row["pid"] = child.pid
                process_clock = ProcessClock(child, start)
                save()
                try:
                    while child.poll() is None:
                        elapsed = time.perf_counter() - start
                        if (
                            not row["device_samples"]
                            or elapsed - row["device_samples"][-1]["elapsed_s"] >= 5
                        ):
                            row["device_samples"].append(
                                dict(elapsed_s=elapsed, **snapshot().model_dump(mode="json"))
                            )
                        if (directory / "cancel.request").exists():
                            atomic_json(root / identity / "control.json", {"cancel": True})
                        if elapsed > plan.worker_timeout_s:
                            child.terminate()
                            child.wait(timeout=30)
                            row["termination_reason"] = "Owned worker exceeded frozen timeout"
                            break
                        try:
                            process = psutil.Process(child.pid)
                            row["samples"].append(
                                dict(elapsed_s=elapsed, rss_bytes=process.memory_info().rss)
                            )
                            current = read_run(identity, root)
                            row.update(frames=len(current.frames), stage=current.stage)
                        except (psutil.NoSuchProcess, FileNotFoundError):
                            pass
                        save()
                        process_clock.finished.wait(timeout=1)
                except BaseException:
                    atomic_json(root / identity / "control.json", {"cancel": True})
                    try:
                        child.wait(timeout=30)
                    except subprocess.TimeoutExpired:
                        child.terminate()
                        child.wait(timeout=30)
                    row.update(
                        state="interrupted",
                        exit_code=child.returncode,
                        process_wall_s=time.perf_counter() - start,
                    )
                    save()
                    raise
            process_clock.thread.join()
            row.update(
                exit_code=child.returncode,
                process_wall_s=process_clock.elapsed_s,
                timing_scope=(
                    "Parent launch to process exit observation on dedicated waiter; "
                    "includes process startup and shutdown"
                ),
                finished_at=now(),
            )
            current = read_run(identity, root)
            row.update(state=current.state, frames=len(current.frames), error=current.error)
            if current.state == "completed" and child.returncode == 0:
                try:
                    files = validate_artifact(trial, identity, root)
                except Exception as exc:
                    row.update(state="invalid-artifact", error=str(exc))
                    report["state"] = "stopped-on-failure"
                    save()
                    break
                seal = dict(
                    plan_sha256=plan_hash,
                    request_sha256=content_hash(trial.request),
                    files=files,
                    completed_at=now(),
                )
                atomic_json(root / identity / "seal.json", seal)
            else:
                if current.state not in {"failed", "cancelled"}:
                    row["state"] = "failed"
                    row["error"] = (
                        "Worker exited without a valid complete artifact; partial files preserved"
                    )
                report["state"] = (
                    "cancelled" if current.state == "cancelled" else "stopped-on-failure"
                )
                save()
                break
            executed += 1
            save()
            print(
                f"{trial.id}: completed {row['frames']} frames / {row['process_wall_s']:.2f} s",
                flush=True,
            )
        else:
            report["state"] = "completed"
        save()
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--retry-failed", action="store_true")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--cancel", action="store_true")
    parser.add_argument("--resume-cancelled", action="store_true")
    args = parser.parse_args()
    if args.cancel:
        load_plan(args.directory, verify_source=False)
        (args.directory / "cancel.request").write_text(now())
        return 0
    if args.resume_cancelled:
        (args.directory / "cancel.request").unlink(missing_ok=True)
    result = execute(args.directory, retry_failed=args.retry_failed, limit=args.limit)
    print(json.dumps(dict(state=result["state"], trials=len(result["trials"]))))
    return 0 if result["state"] in {"completed", "checkpointed", "cancelled"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
