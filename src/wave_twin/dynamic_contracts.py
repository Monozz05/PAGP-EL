"""Dynamic boundaries compose, rather than redefine, the static scientific contracts."""

import math
from typing import Annotated, Literal, Self

from pydantic import Field, FiniteFloat, model_validator

from wave_twin.contracts import Contract, EntityState, SceneManifest, SimulationFrame, Vec3
from wave_twin.storage import content_hash
from wave_twin.urban_contracts import (
    Hash,
    LinkSummary,
    ObjectInfo,
    PathDetail,
    SafeId,
    SceneStatistics,
    StaticConfig,
)


class ClockConfig(Contract):
    duration_s: Annotated[FiniteFloat, Field(gt=0, le=120)] = 4
    step_s: Annotated[FiniteFloat, Field(ge=0.05, le=10)] = 0.25

    @model_validator(mode="after")
    def integral_steps(self) -> Self:
        ratio = self.duration_s / self.step_s
        if abs(ratio - round(ratio)) > 1e-8 or not 1 <= round(ratio) <= 239:
            raise ValueError(
                "Duration must be an integer multiple of step, with 2–240 inclusive frames"
            )
        return self

    @property
    def frame_count(self):
        return round(self.duration_s / self.step_s) + 1


class Waypoint(Contract):
    position_m: Vec3
    time_s: Annotated[FiniteFloat, Field(ge=0)] | None = None


class Trajectory(Contract):
    waypoints: list[Waypoint] = Field(min_length=1, max_length=256)
    speed_m_s: Annotated[FiniteFloat, Field(gt=0, le=30)] | None = None
    end: Literal["hold", "loop"] = "hold"
    stationary_heading_rad: FiniteFloat = 0
    route_id: str | None = None

    @model_validator(mode="after")
    def timing(self) -> Self:
        times = [p.time_s for p in self.waypoints]
        if len(times) == 1:
            if self.end == "loop" or self.speed_m_s is not None or times[0] not in (None, 0):
                raise ValueError("Stationary trajectory has one waypoint at t=0, no speed or loop")
        elif all(t is not None for t in times):
            if (
                self.speed_m_s is not None
                or times[0] != 0
                or any(b <= a for a, b in zip(times[:-1], times[1:], strict=True))
            ):
                raise ValueError(
                    "Timed waypoints start at zero and strictly increase; speed is omitted"
                )
            for a, b in zip(self.waypoints[:-1], self.waypoints[1:], strict=True):
                if math.dist(a.position_m, b.position_m) / (b.time_s - a.time_s) > 30:
                    raise ValueError("Timed segment exceeds 30 m/s")
        elif any(t is not None for t in times) or self.speed_m_s is None:
            raise ValueError("Use all explicit timestamps, or constant speed with no timestamps")
        elif any(
            a.position_m == b.position_m
            for a, b in zip(self.waypoints[:-1], self.waypoints[1:], strict=True)
        ):
            raise ValueError("Zero-length speed segment; use timed repeated positions for a wait")
        if self.end == "loop" and self.waypoints[0].position_m != self.waypoints[-1].position_m:
            raise ValueError("A looping route must close without teleportation")
        if any(abs(c) > 5000 for p in self.waypoints for c in p.position_m):
            raise ValueError("Trajectory exceeds supported local domain")
        return self


class Vehicle(Contract):
    id: SafeId
    model: Literal["car", "van", "bus"] = "car"
    color: str = Field(default="#32aabb", pattern=r"^#[0-9a-fA-F]{6}$")
    # Local x forward, y left, z up. Position is ground anchor, not cuboid center.
    dimensions_m: Vec3 = (4.4, 1.8, 1.5)
    material_id: Literal["vehicle-metal"] = "vehicle-metal"
    trajectory: Trajectory

    @model_validator(mode="after")
    def dimensions(self) -> Self:
        length, w, h = self.dimensions_m
        if not (2 <= length <= 12 and 1 <= w <= 2.6 and 1 <= h <= 4):
            raise ValueError("Vehicle dimensions must fit supported road vehicles")
        if any(abs(p.position_m[2]) > 1e-9 for p in self.trajectory.waypoints):
            raise ValueError("Ground vehicle trajectory must use U=0")
        return self


class ReceiverMotion(Contract):
    id: SafeId
    kind: Literal["stationary", "pedestrian", "independent", "mounted"] = "independent"
    trajectory: Trajectory | None = None
    parent_vehicle_id: SafeId | None = None
    local_offset_m: Vec3 = (0, 0, 2)
    antenna: Literal["single_isotropic_vertical"] = "single_isotropic_vertical"

    @model_validator(mode="after")
    def mount(self) -> Self:
        if self.kind == "mounted":
            if self.parent_vehicle_id is None or self.trajectory is not None:
                raise ValueError("Mounted receiver needs parent and local offset, no trajectory")
        elif self.trajectory is None or self.parent_vehicle_id is not None:
            raise ValueError("Independent/stationary receiver needs trajectory and no parent")
        elif self.kind == "stationary" and len(self.trajectory.waypoints) != 1:
            raise ValueError("Stationary receiver requires one waypoint")
        return self


class Scenario(Contract):
    schema_version: Literal["2.0"] = "2.0"
    id: SafeId
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(max_length=2000)
    scene_id: SafeId
    scene_sha256: Hash
    purpose: Literal["research", "compatibility_fixture"]
    clock: ClockConfig = Field(default_factory=ClockConfig)
    solver: StaticConfig
    vehicles: list[Vehicle] = Field(default_factory=list, max_length=16)
    receivers: list[ReceiverMotion] = Field(min_length=1, max_length=64)

    @model_validator(mode="after")
    def identities(self) -> Self:
        ids = [v.id for v in self.vehicles] + [e.id for e in self.solver.entities]
        if len(set(ids)) != len(ids) or self.scene_id != self.solver.scene_id:
            raise ValueError("Scenario entities must have unique IDs and one scene")
        if len({r.id for r in self.receivers}) != len(self.receivers) or {
            r.id for r in self.receivers
        } != {e.id for e in self.solver.entities if e.kind == "receiver"}:
            raise ValueError("Receiver motions must match solver receiver identities")
        for r in self.receivers:
            if r.kind == "mounted":
                parent = next((v for v in self.vehicles if v.id == r.parent_vehicle_id), None)
                if parent is None:
                    raise ValueError("Mounted receiver parent does not exist")
                x, y, z = r.local_offset_m
                length, w, h = parent.dimensions_m
                if (
                    abs(x) <= length / 2 + 0.05
                    and abs(y) <= w / 2 + 0.05
                    and -0.05 <= z <= h + 0.05
                ):
                    raise ValueError("Mounted antenna must be outside the RF solid with clearance")
        return self


class Route(Contract):
    id: SafeId
    name: str
    source_ids: list[str]
    points_m: list[Vec3]
    length_m: FiniteFloat
    lane_offset_m: FiniteFloat
    assumption: str


class DynamicScene(Contract):
    scene: SceneManifest
    scene_sha256: Hash
    extent_m: tuple[FiniteFloat, FiniteFloat, FiniteFloat, FiniteFloat]
    objects: list[ObjectInfo]
    statistics: SceneStatistics
    routes: list[Route]
    route_nodes: dict[str, Vec3]
    route_edges: list[tuple[str, str]]
    attribution: str


class Correspondence(Contract):
    path_id: str
    track_id: str
    state: Literal["appeared", "continuing", "uncertain"]
    previous_path_id: str | None = None


class PathEvents(Contract):
    current: list[Correspondence]
    disappeared_track_ids: list[str]
    uncertain_previous_track_ids: list[str]
    interpretation: Literal["observed_full_recomputation_not_reuse"] = (
        "observed_full_recomputation_not_reuse"
    )


class DynamicFrame(Contract):
    schema_version: Literal["2.0"] = "2.0"
    scenario_sha256: Hash
    state_sha256: Hash
    frame: SimulationFrame
    vehicle_poses: list[EntityState]
    path_details: list[PathDetail]
    links: list[LinkSummary]
    events: PathEvents
    timings_s: dict[str, FiniteFloat]
    geometry_maximum_error_m: FiniteFloat
    recorded_at: str

    @model_validator(mode="after")
    def integrity(self) -> Self:
        if any(p.state != "computed" for p in self.frame.paths):
            raise ValueError("Dynamic reference frames must use full recomputation")
        ids = [p.id for p in self.frame.paths]
        if sorted(ids) != sorted(p.path_id for p in self.path_details) or sorted(ids) != sorted(
            p.path_id for p in self.events.current
        ):
            raise ValueError("Dynamic path details/events must match frame paths")
        if any(e.kind != "vehicle" for e in self.vehicle_poses):
            raise ValueError("Invalid obstacle pose kind")
        if self.state_sha256 != pose_hash(self.frame.entities, self.vehicle_poses):
            raise ValueError("Authoritative state hash mismatch")
        return self


class PoseState(Contract):
    entities: list[EntityState]
    vehicles: list[EntityState]


class DynamicPreview(Contract):
    purpose: Literal["configuration_preview_not_solver_result"] = (
        "configuration_preview_not_solver_result"
    )
    scenario_sha256: Hash
    state: PoseState


def pose_hash(entities, vehicles):
    return content_hash(PoseState(entities=entities, vehicles=vehicles))


class FrameIndex(Contract):
    index: int = Field(ge=0)
    simulation_time_s: FiniteFloat
    sha256: Hash
    bytes: int = Field(gt=0)
    timings_s: dict[str, FiniteFloat]
    path_count: int = Field(ge=0)
    los_count: int = Field(ge=0)


class DynamicRun(Contract):
    schema_version: Literal["2.0"] = "2.0"
    id: SafeId
    scenario: Scenario
    scenario_sha256: Hash
    state: Literal[
        "pending", "initializing", "running", "paused", "completed", "cancelled", "failed"
    ]
    stage: str
    created_at: str
    updated_at: str
    expected_frames: int = Field(ge=2, le=240)
    frames: list[FrameIndex] = Field(default_factory=list, max_length=240)
    error: str | None = None
    request: Literal["pause", "cancel"] | None = None
    packages: dict[str, str | None] = Field(default_factory=dict)
    adapter: str | None = None
    gpu_memory: dict[str, FiniteFloat | str | None] = Field(default_factory=dict)
    timings_s: dict[str, FiniteFloat] = Field(default_factory=dict)
    worker_pid: int | None = None
    update_mechanism: str = (
        "Sionna SceneObject.orientation/position; scene parameters notified; all paths recomputed"
    )

    @model_validator(mode="after")
    def integrity(self) -> Self:
        if (
            self.scenario_sha256 != content_hash(self.scenario)
            or self.expected_frames != self.scenario.clock.frame_count
        ):
            raise ValueError("Run scenario hash/frame count mismatch")
        if [f.index for f in self.frames] != list(range(len(self.frames))):
            raise ValueError("Frame index must be a contiguous committed prefix")
        if len(self.frames) > self.expected_frames or (
            self.state == "completed" and len(self.frames) != self.expected_frames
        ):
            raise ValueError("Completed run must contain every requested frame")
        for f in self.frames:
            if abs(f.simulation_time_s - f.index * self.scenario.clock.step_s) > 1e-9:
                raise ValueError("Frame timestamp differs from simulation clock")
        return self


class ScenarioList(Contract):
    scenarios: list[Scenario]


class DynamicRunList(Contract):
    runs: list[DynamicRun]
    unavailable_runs: list[str] = Field(default_factory=list)


class FrameBatch(Contract):
    run_id: SafeId
    frames: list[DynamicFrame] = Field(max_length=4)
    available_frames: int
