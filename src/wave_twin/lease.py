"""A cross-process OS-backed lease. File existence alone never signifies ownership."""

from pathlib import Path

from filelock import FileLock, Timeout

from wave_twin.paths import GPU_LOCK


class GpuBusyError(RuntimeError):
    pass


class GpuLease:
    def __init__(self, path: Path = GPU_LOCK):
        self.path = Path(path)
        self._lock = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = FileLock(str(self.path), timeout=0)
        try:
            self._lock.acquire()
        except Timeout as exc:
            raise GpuBusyError("GPU 0 is owned by another WAVE TWIN worker") from exc
        return self

    def __exit__(self, *_):
        if self._lock:
            self._lock.release()
