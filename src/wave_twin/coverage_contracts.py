"""CPU-only validated coverage boundary. Native radio maps, not incremental paths."""

import math
from typing import Annotated, Literal

from pydantic import Field, FiniteFloat, model_validator

from wave_twin.contracts import Contract, Vec3
from wave_twin.urban_contracts import SafeId


class CoverageTx(Contract):
    id: SafeId
    position_m: Vec3
    power_dbm: Annotated[FiniteFloat, Field(ge=-30, le=60)] = 30


class CoverageConfig(Contract):
    schema_version: Literal["7.0"] = "7.0"
    scene_id: SafeId = "bengaluru-indiranagar-300"
    source_kind: Literal["static", "research", "dynamic"] = "static"
    source_run: SafeId | None = None
    source_frame: int = Field(default=0, ge=0, le=239)
    center_m: tuple[FiniteFloat, FiniteFloat] = (0, 0)
    size_m: tuple[FiniteFloat, FiniteFloat] = (100, 100)
    height_m: Annotated[FiniteFloat, Field(ge=0.5, le=100)] = 1.5
    cell_size_m: Annotated[FiniteFloat, Field(ge=0.5, le=10)] = 5
    samples_per_tx: int = Field(default=100000, ge=10000, le=2000000)
    seed: int = Field(default=42, ge=0, le=2147483647)
    max_depth: int = Field(default=1, ge=0, le=1)
    los: bool = True
    specular_reflection: bool = True
    frequency_hz: Literal[3500000000.0] = 3500000000.0
    transmitters: list[CoverageTx] = Field(default_factory=list, max_length=4)
    antenna: Literal["single_isotropic_vertical"] = "single_isotropic_vertical"
    receiver: Literal["ideal_matched_noncoherent_cell_average"] = (
        "ideal_matched_noncoherent_cell_average"
    )

    @model_validator(mode="after")
    def limits(self):
        if any(v <= 0 or v > 1300 for v in self.size_m):
            raise ValueError("Map dimensions must be in (0,1300] m")
        if any(abs(v) > 5000 for v in self.center_m):
            raise ValueError("Map center exceeds local coordinate limit")
        if self.grid()[0] * self.grid()[1] * max(1, len(self.transmitters)) > 2000000:
            raise ValueError("Map exceeds two million transmitter-cells")
        if self.samples_per_tx * max(1, len(self.transmitters)) > 4000000:
            raise ValueError("Map exceeds four million total samples")
        if (self.source_kind == "static") != (self.source_run is None):
            raise ValueError("Recorded snapshots require a run; static maps do not")
        if len({t.id for t in self.transmitters}) != len(self.transmitters):
            raise ValueError("Duplicate transmitter identity")
        if any(
            any(abs(v) > 5000 for v in t.position_m) or not 0.2 <= t.position_m[2] <= 100
            for t in self.transmitters
        ):
            raise ValueError("Transmitter outside supported coordinates")
        if any(abs(t.position_m[2] - self.height_m) < 0.1 for t in self.transmitters):
            raise ValueError(
                "Measurement plane must be at least 0.1 m from each transmitter height; "
                "coplanar SBR is degenerate"
            )
        return self

    def grid(self):
        return (
            math.ceil(self.size_m[1] / self.cell_size_m),
            math.ceil(self.size_m[0] / self.cell_size_m),
        )


class CoverageRun(Contract):
    id: SafeId
    config: CoverageConfig
    cache_key: str
    state: Literal["pending", "initializing", "running", "completed", "failed", "cancelled"] = (
        "pending"
    )
    stage: str = "Queued"
    created_at: str
    updated_at: str
    error: str | None = None
    request: Literal["cancel", "pause"] | None = None
    preparation_time_s: FiniteFloat = 0
    frames: list = Field(default_factory=list, max_length=0)
