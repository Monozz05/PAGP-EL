"""Static urban contracts, composed around the unchanged Phase 0 scene/frame schema."""

from typing import Annotated, Literal, Self

from pydantic import Field, FiniteFloat, model_validator

from wave_twin.contracts import Contract, EntityState, SceneManifest, SimulationFrame, Vec3
from wave_twin.storage import content_hash

SafeId = Annotated[str, Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,95}$")]
Hash = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]


class ObjectInfo(Contract):
    id: str
    name: str
    category: Literal["building", "road", "pavement", "ground"]
    mesh_ids: list[str]
    osm_id: str | None
    tags: dict[str, str]
    center_m: Vec3
    height_m: FiniteFloat | None
    height_method: str | None
    width_m: FiniteFloat | None
    width_method: str | None
    # Building exterior + holes or a road centerline; all ENU metres.
    rings_m: list[list[Vec3]]
    material_assumption: str


class StaticConfig(Contract):
    scene_id: SafeId
    frequency_hz: Annotated[FiniteFloat, Field(ge=1e9, le=10e9)] = 3.5e9
    transmit_power_dbm: Annotated[FiniteFloat, Field(ge=-30, le=60)] = 30
    max_depth: int = Field(default=2, ge=0, le=3)
    samples_per_src: int = Field(default=100000, ge=1000, le=1000000)
    max_num_paths_per_src: int = Field(default=100000, ge=100, le=200000)
    seed: int = Field(default=91, ge=0, le=2147483647)
    los: bool = True
    specular_reflection: bool = True
    deterministic: Literal[True] = True
    antenna: Literal["single_isotropic_vertical"] = "single_isotropic_vertical"
    entities: list[EntityState] = Field(min_length=2, max_length=65)

    @model_validator(mode="after")
    def links(self) -> Self:
        if len({e.id for e in self.entities}) != len(self.entities):
            raise ValueError("Entity IDs must be unique")
        if any(e.kind == "vehicle" for e in self.entities):
            raise ValueError("Static phase does not support vehicles")
        if sum(e.kind == "transmitter" for e in self.entities) != 1:
            raise ValueError("Exactly one transmitter is supported")
        if not any(e.kind == "receiver" for e in self.entities):
            raise ValueError("At least one receiver is required")
        for e in self.entities:
            if any(c != 0 for c in e.orientation_rad):
                raise ValueError("Phase 1 antennas have fixed zero orientation")
            if not all(abs(v) <= 5000 for v in e.position_m) or not 0.2 <= e.position_m[2] <= 100:
                raise ValueError("Entity position is outside supported bounds")
        if len({e.position_m for e in self.entities}) != len(self.entities):
            raise ValueError("Entities must have distinct positions")
        return self


class SceneStatistics(Contract):
    buildings: int
    roads: int
    electromagnetic_triangles: int
    visual_triangles: int
    vertices: int
    dimensions_m: Vec3
    tagged_heights: int
    levels_heights: int
    default_heights: int


class UrbanScene(Contract):
    schema_version: Literal["1.0"] = "1.0"
    scene: SceneManifest
    scene_sha256: Hash
    source_sha256: Hash
    acquired_at: str
    source_url: str
    attribution: str
    bbox_south_west_north_east: tuple[FiniteFloat, FiniteFloat, FiniteFloat, FiniteFloat]
    extent_m: tuple[FiniteFloat, FiniteFloat, FiniteFloat, FiniteFloat]
    objects: list[ObjectInfo]
    statistics: SceneStatistics
    diagnostics: list[str]
    assumptions: list[str]
    defaults: StaticConfig

    @model_validator(mode="after")
    def integrity(self) -> Self:
        if self.scene.kind != "urban" or self.scene_sha256 != content_hash(self.scene):
            raise ValueError("Urban scene kind/hash mismatch")
        if self.defaults.scene_id != self.scene.id:
            raise ValueError("Default configuration references another scene")
        if len({o.id for o in self.objects}) != len(self.objects):
            raise ValueError("Duplicate object ID")
        ids = {m.id for m in self.scene.meshes}
        if any(m not in ids for o in self.objects for m in o.mesh_ids):
            raise ValueError("Object references unknown mesh")
        return self


class PathDetail(Contract):
    path_id: str
    length_m: FiniteFloat
    gain_db: FiniteFloat | None
    primitive_indices: list[int]
    material_ids: list[str]
    maximum_surface_error_m: FiniteFloat
    maximum_specular_error: FiniteFloat
    delay_length_error_m: FiniteFloat


class LinkSummary(Contract):
    receiver_id: str
    path_count: int
    los_count: int
    reflected_count: int
    coherent_power_dbm: FiniteFloat | None
    incoherent_power_dbm: FiniteFloat | None
    rms_delay_spread_s: FiniteFloat | None
    unavailable_reason: str | None


class StaticResult(Contract):
    schema_version: Literal["1.0"] = "1.0"
    id: SafeId
    created_at: str
    config: StaticConfig
    config_sha256: Hash
    frame: SimulationFrame
    path_details: list[PathDetail]
    links: list[LinkSummary]
    packages: dict[str, str | None]
    timings_s: dict[str, FiniteFloat]
    adapter: str
    geometry_maximum_error_m: FiniteFloat
    worker_pid: int
    gpu_memory: dict[str, FiniteFloat | str | None]
    limitations: list[str]

    @model_validator(mode="after")
    def integrity(self) -> Self:
        if self.config_sha256 != content_hash(self.config):
            raise ValueError("Configuration hash mismatch")
        if self.frame.run_id != self.id or self.frame.scene_id != self.config.scene_id:
            raise ValueError("Result/frame identity mismatch")
        if self.frame.entities != self.config.entities:
            raise ValueError("Frame entities differ from configuration")
        if self.frame.frequency_hz != self.config.frequency_hz:
            raise ValueError("Frame frequency differs from configuration")
        if {p.id for p in self.frame.paths} != {p.path_id for p in self.path_details}:
            raise ValueError("Path detail IDs do not match frame")
        if len(self.path_details) != len(self.frame.paths):
            raise ValueError("Duplicate path details")
        return self


class JobStatus(Contract):
    schema_version: Literal["1.0"] = "1.0"
    id: SafeId
    scene_id: SafeId
    state: Literal["pending", "running", "completed", "cancelled", "failed"]
    stage: str
    created_at: str
    updated_at: str
    error: str | None = None
    result_url: str | None = None


class SceneSummary(Contract):
    id: str
    name: str
    scene_sha256: Hash
    statistics: SceneStatistics
    acquired_at: str


class SceneList(Contract):
    scenes: list[SceneSummary]


class RunList(Contract):
    runs: list[JobStatus]
