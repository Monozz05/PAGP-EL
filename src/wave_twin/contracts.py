"""Versioned JSON boundary. No GPU imports; no non-finite scientific quantities."""

from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, model_validator

Vec3 = tuple[FiniteFloat, FiniteFloat, FiniteFloat]
Nonnegative = Annotated[FiniteFloat, Field(ge=0)]
Positive = Annotated[FiniteFloat, Field(gt=0)]


class Contract(BaseModel):
    model_config = ConfigDict(
        extra="forbid", allow_inf_nan=False, json_schema_serialization_defaults_required=True
    )


class Origin(Contract):
    latitude_deg: Annotated[FiniteFloat, Field(ge=-90, le=90)]
    longitude_deg: Annotated[FiniteFloat, Field(ge=-180, le=180)]
    altitude_m: FiniteFloat
    datum: Literal["WGS84"] = "WGS84"


class Provenance(Contract):
    source: str
    license: str
    description: str
    height_method: Literal["measured", "estimated", "unknown", "not_applicable"]


class Material(Contract):
    id: str
    name: str
    radio_model: str | None
    color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")


class Mesh(Contract):
    id: str
    material_id: str
    role: Literal["electromagnetic", "visual_only"]
    vertices_m: list[Vec3] = Field(min_length=3)
    triangles: list[tuple[int, int, int]] = Field(min_length=1)
    provenance: Provenance

    @model_validator(mode="after")
    def valid_indices(self) -> Self:
        for triangle in self.triangles:
            if len(set(triangle)) != 3 or any(i < 0 or i >= len(self.vertices_m) for i in triangle):
                raise ValueError(
                    "Triangle indices must be distinct and reference existing vertices"
                )
        return self


class SceneManifest(Contract):
    schema_version: Literal["1.0"] = "1.0"
    id: str
    name: str
    kind: Literal["compatibility_fixture", "urban"]
    coordinate_frame: Literal["ENU"] = "ENU"
    units: Literal["m"] = "m"
    origin: Origin | None
    materials: list[Material]
    meshes: list[Mesh]
    provenance: Provenance

    @model_validator(mode="after")
    def valid_scene(self) -> Self:
        ids = [m.id for m in self.materials]
        mesh_ids = [m.id for m in self.meshes]
        if len(ids) != len(set(ids)) or len(mesh_ids) != len(set(mesh_ids)):
            raise ValueError("Scene IDs must be unique within each namespace")
        if any(m.material_id not in ids for m in self.meshes):
            raise ValueError("Every mesh must reference a material")
        if self.kind == "urban" and self.origin is None:
            raise ValueError("Urban geometry requires a documented geographic origin")
        return self


class EntityState(Contract):
    id: str
    kind: Literal["transmitter", "receiver", "vehicle"]
    position_m: Vec3
    orientation_rad: Vec3 = (0, 0, 0)


class PropagationPath(Contract):
    id: str
    transmitter_id: str
    receiver_id: str
    vertices_m: list[Vec3] = Field(min_length=2)
    interaction_object_ids: list[str]
    kind: Literal["los", "specular"]
    state: Literal["computed", "reused", "discovered"]
    delay_s: Nonnegative
    coefficient_real: FiniteFloat
    coefficient_imag: FiniteFloat
    coefficient_convention: Literal["baseband_at_carrier"] = "baseband_at_carrier"


class SimulationFrame(Contract):
    schema_version: Literal["1.0"] = "1.0"
    run_id: str
    scene_id: str
    scene_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    frame_index: int = Field(ge=0)
    simulation_time_s: Nonnegative
    frequency_hz: Positive
    provenance: Literal["sionna_rt", "validated_incremental"]
    purpose: Literal["compatibility_fixture", "research"]
    entities: list[EntityState]
    paths: list[PropagationPath]

    @model_validator(mode="after")
    def valid_frame(self) -> Self:
        entities = {e.id: e for e in self.entities}
        if len(entities) != len(self.entities):
            raise ValueError("Entity IDs must be unique")
        if len({p.id for p in self.paths}) != len(self.paths):
            raise ValueError("Path IDs must be unique")
        for p in self.paths:
            tx, rx = entities.get(p.transmitter_id), entities.get(p.receiver_id)
            if tx is None or rx is None or tx.kind != "transmitter" or rx.kind != "receiver":
                raise ValueError("Paths must reference a transmitter and receiver in this frame")
            if p.vertices_m[0] != tx.position_m or p.vertices_m[-1] != rx.position_m:
                raise ValueError("Path endpoints must agree with authoritative entity positions")
            if len(p.interaction_object_ids) != len(p.vertices_m) - 2:
                raise ValueError("One object ID is required for each interaction vertex")
        return self


class Check(Contract):
    name: str
    status: Literal["passed", "failed", "blocked"]
    detail: str
    measurements: dict[str, FiniteFloat | str | bool | None] = Field(default_factory=dict)


class CompatibilityReport(Contract):
    schema_version: Literal["1.0"] = "1.0"
    purpose: Literal["compatibility_fixture"] = "compatibility_fixture"
    captured_at: str
    worker_pid: int
    status: Literal["passed", "failed", "blocked"]
    packages: dict[str, str | None]
    checks: list[Check]
    scene: SceneManifest | None = None
    frame: SimulationFrame | None = None

    @model_validator(mode="after")
    def consistent_report(self) -> Self:
        expected = (
            "failed"
            if any(c.status == "failed" for c in self.checks)
            else "blocked"
            if not self.checks or any(c.status == "blocked" for c in self.checks)
            else "passed"
        )
        if self.status != expected:
            raise ValueError("Report status must agree with check outcomes")
        if self.frame is not None:
            if self.scene is None or self.scene.id != self.frame.scene_id:
                raise ValueError("A frame requires its matching scene")
            from wave_twin.storage import content_hash

            if self.frame.scene_sha256 != content_hash(self.scene):
                raise ValueError("Frame scene hash does not match its authoritative geometry")
            if self.frame.purpose != "compatibility_fixture":
                raise ValueError("Compatibility evidence cannot contain research output")
        return self


class Health(Contract):
    schema_version: Literal["1.0"] = "1.0"
    application: Literal["WAVE TWIN"] = "WAVE TWIN"
    version: str
    phase: Literal["initialization", "static_urban", "dynamic_urban"] = "dynamic_urban"
    gpu_initialized_in_api: Literal[False] = False
    packages: dict[str, str | None]


class CompatibilityResponse(Contract):
    report: CompatibilityReport | None
    unavailable_reason: str | None
