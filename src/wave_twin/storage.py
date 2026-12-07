import hashlib
import json
import os
import tempfile
import time
from pathlib import Path

from pydantic import BaseModel


def content_hash(model: BaseModel) -> str:
    data = json.dumps(
        model.model_dump(mode="json"), sort_keys=True, separators=(",", ":"), allow_nan=False
    )
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def read_atomic_text(path: Path) -> str:
    """Bounded retry of Windows sharing conflicts while a manifest is replaced."""
    for attempt in range(21):
        try:
            return path.read_text(encoding="utf-8")
        except PermissionError:
            if os.name != "nt" or attempt == 20:
                raise
            time.sleep(0.01 * min(attempt + 1, 5))
    raise AssertionError("Unreachable retry state")


def atomic_json(path: Path, data: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=2, allow_nan=False) + "\n"
    fd, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(text)
        # Windows readers may briefly hold a handle without FILE_SHARE_DELETE.
        # Retry only the transient replace failure; never expose a partial JSON file.
        for attempt in range(21):
            try:
                os.replace(temporary, path)
                break
            except PermissionError:
                if os.name != "nt" or attempt == 20:
                    raise
                time.sleep(0.01 * min(attempt + 1, 5))
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
