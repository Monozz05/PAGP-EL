from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RUNTIME_ROOT = PROJECT_ROOT / ".runtime"
GPU_LOCK = RUNTIME_ROOT / "gpu-0.lock"
COMPATIBILITY_REPORT = RUNTIME_ROOT / "compatibility.json"
