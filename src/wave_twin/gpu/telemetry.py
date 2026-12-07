"""Throttled device-wide nvidia-smi sensors; no CUDA context or NVML dependency."""

import subprocess
import threading
import time
from datetime import UTC, datetime

from pydantic import Field, FiniteFloat

from wave_twin.contracts import Contract


class DeviceTelemetry(Contract):
    sampled_at: str
    scope: str = "Device-wide NVIDIA GPU 0, not utilization attributable to WAVE TWIN"
    device: str | None = None
    driver: str | None = None
    memory_total_mb: FiniteFloat | None = None
    memory_used_mb: FiniteFloat | None = None
    utilization_percent: FiniteFloat | None = None
    temperature_c: FiniteFloat | None = None
    power_w: FiniteFloat | None = None
    unavailable: list[str] = Field(default_factory=list)
    minimum_interval_s: int = 5


_lock = threading.Lock()
_sample = None
_at = 0.0


def snapshot():
    global _at, _sample
    with _lock:
        if _sample is not None and time.monotonic() - _at < 5:
            return _sample
        result = DeviceTelemetry(sampled_at=datetime.now(UTC).isoformat())
        try:
            command = [
                "nvidia-smi",
                "--id=0",
                "--query-gpu=name,driver_version,memory.total,memory.used,utilization.gpu,temperature.gpu,power.draw",
                "--format=csv,noheader,nounits",
            ]
            process = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=3,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            if process.returncode:
                raise RuntimeError(process.stderr.strip())
            row = process.stdout.strip().split(",")
            if len(row) != 7:
                raise ValueError("Unexpected sensor response")
            result.device, result.driver = row[0].strip(), row[1].strip()
            for name, value in zip(
                (
                    "memory_total_mb",
                    "memory_used_mb",
                    "utilization_percent",
                    "temperature_c",
                    "power_w",
                ),
                row[2:],
                strict=True,
            ):
                try:
                    setattr(result, name, float(value))
                except ValueError:
                    result.unavailable.append(f"{name}: {value.strip()}")
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
            result.unavailable.append(f"Sensors unavailable: {type(exc).__name__}: {exc}")
        _sample = DeviceTelemetry.model_validate(result.model_dump())
        _at = time.monotonic()
        return _sample
