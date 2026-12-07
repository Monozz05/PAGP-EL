"""Bounded local jobs. API process supervises children but never imports a GPU runtime."""

import json
import queue
import subprocess
import sys
import threading
import time
import uuid
from datetime import UTC, datetime

from filelock import FileLock

from wave_twin.paths import PROJECT_ROOT
from wave_twin.storage import atomic_json, content_hash
from wave_twin.urban_contracts import JobStatus, StaticResult


def now():
    return datetime.now(UTC).isoformat()


class QueueFullError(RuntimeError):
    pass


class JobManager:
    def __init__(self, root=None, *, timeout_s=180, command_factory=None):
        self.root = root or PROJECT_ROOT / "data" / "runs"
        self.timeout_s = timeout_s
        self.command_factory = command_factory or self._command
        self.queue = queue.Queue(maxsize=3)
        self.guard = threading.RLock()
        self.cancelled = set()
        self.thread = None
        self.stopping = False
        self.lock = FileLock(self.root / ".supervisor.lock", timeout=0)

    def start(self):
        self.root.mkdir(parents=True, exist_ok=True)
        self.lock.acquire()
        for file in self.root.glob("*/job.json"):
            try:
                job = JobStatus.model_validate_json(file.read_text("utf-8"))
                if job.state in ("pending", "running"):
                    self._save(
                        job.model_copy(
                            update={
                                "state": "failed",
                                "stage": "Interrupted",
                                "error": (
                                    "Previous API supervisor exited before "
                                    "recording completion; rerun explicitly"
                                ),
                                "updated_at": now(),
                            }
                        )
                    )
            except (ValueError, OSError):
                # Corrupt evidence remains on disk and is never reported as completed.
                continue
        self.thread = threading.Thread(target=self._loop, name="static-job-supervisor", daemon=True)
        self.thread.start()

    def _command(self, job):
        directory = self.root / job.id
        return [
            sys.executable,
            "-m",
            "wave_twin.static_worker",
            "--scene",
            job.scene_id,
            "--run-id",
            job.id,
            "--config",
            str(directory / "config.json"),
            "--output",
            str(directory / "result.json"),
            "--progress",
            str(directory / "progress.json"),
        ]

    def _save(self, job):
        atomic_json(self.root / job.id / "job.json", job.model_dump(mode="json"))

    def get(self, job_id):
        # Validate before filesystem access: route parameters are untrusted.
        import re

        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,95}", job_id):
            raise ValueError("Invalid job ID")
        with self.guard:
            job = JobStatus.model_validate_json(
                (self.root / job_id / "job.json").read_text("utf-8")
            )
            progress = self.root / job_id / "progress.json"
            if job.state == "running" and progress.is_file():
                try:
                    job.stage = (
                        "Cancelling worker"
                        if job_id in self.cancelled
                        else json.loads(progress.read_text("utf-8"))["stage"]
                    )
                except (OSError, ValueError, KeyError):
                    pass
            return job

    def recent(self, limit=30):
        files = sorted(self.root.glob("*/job.json"), key=lambda p: p.stat().st_mtime, reverse=True)[
            :limit
        ]
        jobs = []
        for file in files:
            try:
                jobs.append(self.get(file.parent.name))
            except (OSError, ValueError):
                continue
        return jobs

    def submit(self, config):
        with self.guard:
            if self.stopping or self.thread is None:
                raise RuntimeError("Job supervisor is unavailable")
            if self.queue.full():
                raise QueueFullError("Queue capacity reached: one active and three waiting jobs")
            identity = "run-" + uuid.uuid4().hex[:16]
            job = JobStatus(
                id=identity,
                scene_id=config.scene_id,
                state="pending",
                stage="Queued",
                created_at=now(),
                updated_at=now(),
            )
            atomic_json(self.root / identity / "config.json", config.model_dump(mode="json"))
            self._save(job)
            self.queue.put_nowait(identity)
            return job

    def cancel(self, job_id):
        with self.guard:
            job = self.get(job_id)
            if job.state == "pending":
                job.state, job.stage, job.updated_at = (
                    "cancelled",
                    "Cancelled before execution",
                    now(),
                )
                self._save(job)
            elif job.state == "running":
                self.cancelled.add(job_id)
                job.stage = "Cancelling worker"
            return job

    def result(self, job_id):
        job = self.get(job_id)
        if job.state != "completed":
            raise ValueError("Job has no completed result")
        result = StaticResult.model_validate_json(
            (self.root / job_id / "result.json").read_text("utf-8")
        )
        if result.id != job.id:
            raise ValueError("Stored result identity mismatch")
        return result

    def _loop(self):
        while True:
            identity = self.queue.get()
            try:
                if identity is None:
                    return
                with self.guard:
                    job = self.get(identity)
                    if job.state == "cancelled":
                        continue
                    job.state, job.stage, job.updated_at = (
                        "running",
                        "Starting isolated worker",
                        now(),
                    )
                    self._save(job)
                directory = self.root / identity
                try:
                    with (directory / "worker.log").open("w", encoding="utf-8") as log:
                        child = subprocess.Popen(
                            self.command_factory(job),
                            cwd=PROJECT_ROOT,
                            stdout=log,
                            stderr=subprocess.STDOUT,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                        )
                        deadline = time.monotonic() + self.timeout_s
                        timed_out = False
                        while child.poll() is None:
                            if (
                                identity in self.cancelled
                                or self.stopping
                                or time.monotonic() > deadline
                            ):
                                timed_out = identity not in self.cancelled and not self.stopping
                                child.kill()
                                child.wait(timeout=15)
                                break
                            time.sleep(0.1)
                    with self.guard:
                        if identity in self.cancelled or self.stopping:
                            job.state, job.stage = (
                                "cancelled",
                                "Worker stopped; GPU context released",
                            )
                        elif timed_out:
                            job.state, job.stage, job.error = (
                                "failed",
                                "Worker timed out",
                                f"Exceeded {self.timeout_s}s wall-clock limit",
                            )
                        elif child.returncode != 0:
                            job.state, job.stage = "failed", "Solver failed"
                            # Bounded tail: no unbounded log read into API memory.
                            with (directory / "worker.log").open("rb") as stream:
                                stream.seek(
                                    max(0, (directory / "worker.log").stat().st_size - 3000)
                                )
                                job.error = stream.read().decode("utf-8", errors="replace")
                        else:
                            result = StaticResult.model_validate_json(
                                (directory / "result.json").read_text("utf-8")
                            )
                            from wave_twin.scene_import import load_scene

                            scene = load_scene(job.scene_id)
                            if (
                                result.id != job.id
                                or result.frame.scene_sha256 != scene.scene_sha256
                            ):
                                raise ValueError("Worker result scene/identity mismatch")
                            from wave_twin.urban_contracts import StaticConfig

                            config = StaticConfig.model_validate_json(
                                (directory / "config.json").read_text("utf-8")
                            )
                            if result.config_sha256 != content_hash(config):
                                raise ValueError("Worker result configuration mismatch")
                            job.state, job.stage = "completed", "Completed and validated"
                            job.result_url = f"/api/jobs/{identity}/result"
                except Exception as exc:
                    job.state, job.stage, job.error = "failed", "Supervisor error", str(exc)
                with self.guard:
                    job.updated_at = now()
                    self._save(job)
                    self.cancelled.discard(identity)
            finally:
                self.queue.task_done()

    def close(self):
        with self.guard:
            self.stopping = True
            for job in self.recent(limit=100):
                if job.state in ("pending", "running"):
                    self.cancel(job.id)
        if self.thread:
            self.queue.put(None)
            self.thread.join(timeout=20)
        self.lock.release()


def import_result(path, root=None):
    manager = JobManager(root)
    result = StaticResult.model_validate_json(path.read_text("utf-8"))
    from wave_twin.scene_import import load_scene

    scene = load_scene(result.config.scene_id)
    if result.frame.scene_sha256 != scene.scene_sha256 or result.frame.purpose != "research":
        raise ValueError("Result is not research output for the installed scene")
    directory = manager.root / result.id
    if directory.exists():
        raise FileExistsError("Run already exists; evidence is immutable")
    atomic_json(directory / "result.json", result.model_dump(mode="json"))
    atomic_json(directory / "config.json", result.config.model_dump(mode="json"))
    manager._save(
        JobStatus(
            id=result.id,
            scene_id=scene.scene.id,
            state="completed",
            stage="Imported verified CLI result",
            created_at=result.created_at,
            updated_at=now(),
            result_url=f"/api/jobs/{result.id}/result",
        )
    )
    return result.id
