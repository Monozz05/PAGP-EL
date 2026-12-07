"""Metadata inspection does not import computational backends."""

import importlib.metadata
import platform
import sys

PACKAGES = (
    "numpy",
    "pydantic",
    "fastapi",
    "uvicorn",
    "filelock",
    "shapely",
    "sionna-rt",
    "mitsuba",
    "drjit",
    "cupy-cuda12x",
    "cuda-toolkit",
)


def package_versions():
    versions = {}
    for name in PACKAGES:
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    return versions


def doctor():
    return {
        "application": "WAVE TWIN",
        "phase": "initialization",
        "python": sys.version,
        "executable": sys.executable,
        "platform": platform.platform(),
        "packages": package_versions(),
        "gpu_runtime_tested": False,
        "note": "Metadata is not runtime validation. Run compatibility explicitly.",
    }
