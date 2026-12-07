import os
import sys
import time
from pathlib import Path

import pytest

from wave_twin.storage import read_atomic_text


@pytest.mark.skipif(os.name != "nt", reason="Windows sharing retry")
def test_manifest_reader_retries_sharing_failure_and_retains_utf8(tmp_path, monkeypatch):
    path = tmp_path / "run.json"
    path.write_text('{"value":"Bengaluru"}', encoding="utf-8")
    original = Path.read_text
    attempts = []

    def transient(self, *args, **kwargs):
        attempts.append(self)
        if len(attempts) < 3:
            raise PermissionError("test-only sharing conflict")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", transient)
    monkeypatch.setattr("wave_twin.storage.time.sleep", lambda _: None)
    assert read_atomic_text(path) == '{"value":"Bengaluru"}'
    assert attempts == [path, path, path]


def test_manifest_reader_does_not_hide_persistent_permission_or_missing_file(tmp_path, monkeypatch):
    attempts = []

    def denied(self, *args, **kwargs):
        attempts.append(self)
        raise PermissionError("test-only permanent failure")

    with monkeypatch.context() as patch:
        patch.setattr(Path, "read_text", denied)
        patch.setattr("wave_twin.storage.time.sleep", lambda _: None)
        with pytest.raises(PermissionError):
            read_atomic_text(tmp_path / "denied.json")
    assert len(attempts) == (21 if os.name == "nt" else 1)
    with pytest.raises(FileNotFoundError):
        read_atomic_text(tmp_path / "missing.json")


def test_unreadable_manifest_does_not_stop_supervisor_queue(tmp_path, monkeypatch, caplog):
    from wave_twin import dynamic_storage
    from wave_twin.dynamic_jobs import DynamicJobs
    from wave_twin.dynamic_scenes import demos

    manager = DynamicJobs(tmp_path, command_factory=lambda _: [sys.executable, "-c", "exit(3)"])
    manager.start()
    original = dynamic_storage.read_run
    try:
        dynamic_storage.create_run("test-unreadable", demos()[0], tmp_path)

        def fail_one(identity, root):
            if identity == "test-unreadable":
                raise PermissionError("test-only unreadable manifest")
            return original(identity, root)

        monkeypatch.setattr(dynamic_storage, "read_run", fail_one)
        manager.queue.put("test-unreadable")
        good = manager.submit(demos()[0])
        deadline = time.monotonic() + 5
        while manager.get(good.id).state != "failed" and time.monotonic() < deadline:
            time.sleep(0.02)
        assert manager.get(good.id).state == "failed"
        assert manager.thread.is_alive()
        assert "could not persist terminal state" in caplog.text
    finally:
        manager.close()
