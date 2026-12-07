"""Execution is orthogonal to scientific method and its historical hash."""

from typing import Literal

from pydantic import Field, FiniteFloat

from wave_twin.contracts import Contract


class ExecutionConfig(Contract):
    backend: Literal["REFERENCE", "CPU", "CUDA"] = "CPU"
    strict: bool = True
    block_size: Literal[64, 128, 256, 512] = 128
    max_pairs: int = Field(default=2_000_000, ge=1, le=4_000_000)
    memory_limit_mb: int = Field(default=256, ge=16, le=512)


class ExecutionDiagnostics(Contract):
    schema_version: Literal["1.0"] = "1.0"
    requested: Literal["REFERENCE", "CPU", "CUDA"]
    actual: Literal["REFERENCE", "CPU", "CUDA_HYBRID", "SIONNA_ONLY", "NO_VISIBILITY_WORK"]
    strict: bool
    config_sha256: str
    kernels: list[str]
    calls: int = Field(ge=0)
    work_items: int = Field(ge=0)
    segments: int = Field(ge=0)
    reference_resolutions: int = Field(ge=0)
    block_size: int = Field(ge=0)
    max_grid_blocks: int = Field(ge=0)
    precision: Literal["float64"] = "float64"
    device_buffer_bytes: int = Field(ge=0)
    pool_reserved_bytes: int = Field(ge=0)
    timings_s: dict[str, FiniteFloat]
    fallback_reasons: list[str]
    cpu_operations: list[str]
    semantics: str = (
        "Pair-parallel visibility; CPU resolves ambiguity and canonical first obstruction. "
        "FULL remains Sionna CUDA. Timings contain nested scopes."
    )
