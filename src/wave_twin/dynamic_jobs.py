"""Bounded dynamic supervisor; workers alone own runtime/recording state."""

import logging
import queue
import subprocess
import sys
import threading
import time
import uuid

from filelock import FileLock

from wave_twin import dynamic_storage
from wave_twin.dynamic_storage import control, safe_id
from wave_twin.jobs import QueueFullError
from wave_twin.paths import PROJECT_ROOT
from wave_twin.storage import atomic_json


class DynamicJobs:
    def __init__(
        self,
        root=None,
        *,
        timeout_s=1200,
        stalled_s=180,
        command_factory=None,
        storage=None,
        worker_module="wave_twin.dynamic_worker",
        id_prefix="dynamic",
    ):
        self.store = storage or dynamic_storage
        self.id_prefix = id_prefix
        self.root = root or self.store.RUNS
        self.timeout_s, self.stalled_s = timeout_s, stalled_s
        self.queue = queue.Queue(maxsize=3)
        self.guard = threading.RLock()
        self.lock = FileLock(self.root / ".supervisor.lock", timeout=0)
        self.stopping = False
        self.thread = None
        self.command_factory = command_factory or (
            lambda identity: [
                sys.executable,
                "-m",
                worker_module,
                "--root",
                str(self.root),
                "--run-id",
                identity,
            ]
        )

    def start(self):
        self.root.mkdir(parents=True, exist_ok=True)
        self.lock.acquire()
        for path in self.root.glob("*/run.json"):
            try:
                run = self.store.read_run(path.parent.name, self.root)
                if run.state in ("pending", "initializing", "running", "paused"):
                    atomic_json(path.parent / "control.json", {"cancel": True, "pause": False})
                    run.state, run.stage, run.error = (
                        "failed",
                        "Interrupted supervisor",
                        (
                            "Previous process ended without a terminal state; committed "
                            "frames remain replayable"
                        ),
                    )
                    self.store.save_run(run, self.root)
            except (OSError, ValueError):
                continue
        self.thread = threading.Thread(target=self._loop, daemon=True, name="dynamic-supervisor")
        self.thread.start()

    def submit(self, scenario):
        with self.guard:
            if self.thread is None or self.stopping:
                raise RuntimeError("Dynamic supervisor unavailable")
            if self.queue.full():
                raise QueueFullError("Dynamic queue full: one active, three waiting")
            run = self.store.create_run(
                self.id_prefix + "-" + uuid.uuid4().hex[:16], scenario, self.root
            )
            self.queue.put_nowait(run.id)
            return run

    def get(self, identity):
        run = self.store.read_run(identity, self.root)
        requested = control(self.root / identity)
        if run.state in ("pending", "initializing", "running", "paused"):
            run.request = (
                "cancel" if requested.get("cancel") else "pause" if requested.get("pause") else None
            )
        return run

    def recent(self, limit=30, offset=0):
        result, errors = [], []
        files = sorted(self.root.glob("*/run.json"), key=lambda p: p.stat().st_mtime, reverse=True)[
            offset : offset + limit
        ]
        for file in files:
            try:
                result.append(self.get(file.parent.name))
            except (OSError, ValueError) as exc:
                errors.append(f"{file.parent.name}: {exc}")
        return result, errors

    def request(self, identity, action):
        with self.guard:
            run = self.get(identity)
            if action not in ("cancel", "pause", "resume"):
                raise ValueError("Unsupported computation control")
            if run.state in ("completed", "cancelled", "failed"):
                raise ValueError("Run is already terminal")
            old = control(self.root / safe_id(identity))
            if old.get("cancel") and action != "cancel":
                raise ValueError("Cancellation cannot be undone")
            atomic_json(
                self.root / identity / "control.json",
                {"cancel": action == "cancel", "pause": action == "pause"},
            )
            return self.get(identity)

    def _loop(self):
        while True:
            identity = self.queue.get()
            child = None
            try:
                if identity is None:
                    return
                run = self.store.read_run(identity, self.root)
                if self.stopping or control(self.root / identity).get("cancel"):
                    run.state, run.stage = "cancelled", "Cancelled before worker initialization"
                    self.store.save_run(run, self.root)
                    continue
                directory = self.root / identity
                try:
                    with (directory / "worker.log").open("w", encoding="utf-8") as log:
                        child = subprocess.Popen(
                            self.command_factory(identity),
                            cwd=PROJECT_ROOT,
                            stdout=log,
                            stderr=subprocess.STDOUT,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                        )
                        started = time.monotonic()
                        last_change, signature = started, None
                        reason = None
                        while child.poll() is None:
                            run = self.store.read_run(identity, self.root)
                            current = (run.state, run.stage, len(run.frames))
                            if current != signature or run.state == "paused":
                                signature, last_change = current, time.monotonic()
                            if (
                                time.monotonic() - started > self.timeout_s
                                or time.monotonic() - last_change > self.stalled_s
                            ):
                                reason = (
                                    "Supervisor timeout: process terminated; partial frames "
                                    "retained"
                                )
                            if self.stopping and time.monotonic() - last_change > 8:
                                reason = (
                                    "API shutdown forced worker termination after boundary-cancel "
                                    "grace"
                                )
                            if reason:
                                child.kill()
                                child.wait(timeout=15)
                                break
                            time.sleep(0.1)
                    run = self.store.read_run(identity, self.root)
                    if (
                        reason
                        or run.state not in ("completed", "failed", "cancelled")
                        or child.returncode != 0
                        and run.state != "failed"
                    ):
                        run.state, run.stage, run.error = (
                            "failed",
                            "Worker did not complete cleanly",
                            reason or f"Worker exit {child.returncode}; inspect worker.log",
                        )
                        self.store.save_run(run, self.root)
                    elif run.state == "completed":
                        # Streaming validation bounds memory to one frame.
                        for entry in run.frames:
                            self.store.read_frame(identity, entry.index, self.root)
                except Exception as exc:
                    if child is not None and child.poll() is None:
                        child.kill()
                        child.wait(timeout=15)
                    run = self.store.read_run(identity, self.root)
                    run.state, run.stage, run.error = (
                        "failed",
                        "Supervisor validation error",
                        str(exc),
                    )
                    self.store.save_run(run, self.root)
            except Exception:
                # Persistent unreadable storage cannot be repaired with stale
                # metadata. Report it without killing the queue thread or
                # overwriting a worker's newer committed frame index.
                logging.getLogger(__name__).exception(
                    "Supervisor could not persist terminal state for %s", identity
                )
            finally:
                self.queue.task_done()

    def close(self):
        self.stopping = True
        for run in self.recent(100)[0]:
            if run.state in ("pending", "initializing", "running", "paused"):
                self.request(run.id, "cancel")
        if self.thread:
            self.queue.put(None)
            self.thread.join(timeout=30)
        self.lock.release()
