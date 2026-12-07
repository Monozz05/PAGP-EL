"""Research envelopes 3.0/4.0 preserve earlier immutable contracts and recordings."""

from typing import Literal, Self

from pydantic import ConfigDict, Field, FiniteFloat, model_validator

from wave_twin.adaptive_contracts import RiskPolicy, SchedulerStats
from wave_twin.contracts import Contract, EntityState, SimulationFrame, Vec3
from wave_twin.dynamic_contracts import DynamicRun, FrameIndex, Scenario, pose_hash
from wave_twin.gpu.contracts import ExecutionConfig, ExecutionDiagnostics
from wave_twin.storage import content_hash
from wave_twin.urban_contracts import Hash, LinkSummary, PathDetail

MethodId = Literal["FULL", "DISTANCE", "REFIT", "DISCOVER", "ADAPT", "ROUND_ROBIN"]
CoefficientSource = Literal["sionna_fresh", "numpy_physics", "distance_approximation"]
ValidationStatus = Literal[
    "solver_only", "validated", "invalid", "unsupported", "ambiguous", "uncertain"
]


class MethodConfig(Contract):
    id: Literal["FULL", "DISTANCE", "REFIT"] = "REFIT"
    refresh_interval: int | None = Field(default=8, ge=1, le=240)
    refresh_on_invalidation: bool = False
    explicit_refresh_frames: list[int] = Field(default_factory=list, max_length=240)
    max_cache_entries: int = Field(default=5000, ge=1, le=5000)

    @model_validator(mode="after")
    def valid_requests(self) -> Self:
        if len(set(self.explicit_refresh_frames)) != len(self.explicit_refresh_frames) or any(
            i < 0 or i > 239 for i in self.explicit_refresh_frames
        ):
            raise ValueError("Refresh frames must be unique indices within [0,239]")
        return self


class DiscoverConfig(MethodConfig):
    id: Literal["DISCOVER"] = "DISCOVER"
    search_mode: Literal["exhaustive", "filtered", "bounded"] = "filtered"
    candidate_budget: int = Field(default=64, ge=0, le=20000)
    inactive_history_frames: int = Field(default=240, ge=1, le=240)


class SchedulerConfig(DiscoverConfig):
    id: Literal["ADAPT", "ROUND_ROBIN"] = "ADAPT"
    refresh_interval: int | None = Field(default=None, ge=1, le=240)
    search_mode: Literal["bounded"] = "bounded"
    candidate_budget: int = Field(default=24, ge=0, le=20000)
    policy: RiskPolicy = Field(default_factory=RiskPolicy)


class CatalogueSurface(Contract):
    id: str
    object_id: str
    material_id: str
    primitives: list[int]
    normal: Vec3
    origin: Vec3
    lower_m: Vec3
    upper_m: Vec3
    geometry_version: str


class SurfaceCatalogueData(Contract):
    scene_sha256: str
    surfaces: list[CatalogueSurface]


def optional_execution(schema):
    if "execution" in schema.get("required", []):
        schema["required"].remove("execution")


class ResearchRequest(Contract):
    model_config = ConfigDict(json_schema_extra=optional_execution)
    execution: ExecutionConfig | None = None
    scenario: Scenario
    method: MethodConfig | DiscoverConfig | SchedulerConfig

    @model_validator(mode="after")
    def valid_frames(self) -> Self:
        if any(i >= self.scenario.clock.frame_count for i in self.method.explicit_refresh_frames):
            raise ValueError("Explicit refresh exceeds scenario clock")
        return self


class DiscoveryProvenance(Contract):
    discovery_frame: int = Field(ge=0)
    discovery_type: Literal["full", "new_los", "new_reflection", "restored", "continuing"]
    first_observed_frame: int = Field(ge=0)
    last_active_frame: int = Field(ge=0)
    previous_active_frame: int | None
    candidate_rank: int | None
    history_scope: str = "Bounded observed history; first-time means not retained in history"


class SearchDiagnostic(Contract):
    topology_id: str
    receiver_id: str
    surface_id: str | None
    rank: int | None
    outcome: str
    reason: str
    vertices_m: list[Vec3]
    blocker_object_id: str | None = None


class DiscoveryStats(Contract):
    mode: Literal["exhaustive", "filtered", "bounded"]
    candidate_budget: int
    catalogue_surfaces: int
    surfaces_considered: int = 0
    safely_filtered: int = 0
    reconstruction_attempts: int = 0
    los_attempts: int = 0
    visibility_checks: int = 0
    coefficient_evaluations: int = 0
    accepted_candidates: int = 0
    duplicate_candidates: int = 0
    newly_discovered_los: int = 0
    newly_discovered_reflections: int = 0
    restored_paths: int = 0
    rejected_candidates: int = 0
    unsupported_candidates: int = 0
    uncertain_candidates: int = 0
    rejection_reasons: dict[str, int] = Field(default_factory=dict)
    budget_truncated: bool = False
    truncated_candidates: int = 0
    search_performed: bool = False
    search_skipped_reason: str | None = None
    output_discarded_for_full: bool = False
    inactive_history_size: int = 0
    history_evictions: int = 0
    diagnostics: list[SearchDiagnostic] = Field(default_factory=list, max_length=64)
    diagnostics_omitted: int = 0
    completeness: str = "Declared supported candidate model only; no physical completeness claim"


class PathAudit(Contract):
    model_config = ConfigDict(json_schema_serialization_defaults_required=False)
    path_id: str
    topology_id: str
    transmitter_id: str
    receiver_id: str
    interaction_types: list[Literal["specular"]]
    object_ids: list[str]
    surface_ids: list[str]
    material_ids: list[str]
    geometry_versions: list[str]
    face_primitives: list[list[int]]
    topology_support: Literal["supported", "unsupported", "ambiguous"]
    coefficient_source: CoefficientSource
    validation_status: ValidationStatus
    validation_reason: str
    source_run_id: str
    source_frame: int = Field(ge=0)
    source_path_id: str
    last_full_refresh_frame: int = Field(ge=0)
    last_validated_frame: int | None = Field(default=None, ge=0)
    age_frames: int = Field(ge=0)
    discovery: DiscoveryProvenance | None = None


class CandidateDiagnostic(Contract):
    topology_id: str
    source_path_id: str
    status: Literal["invalid", "unsupported", "ambiguous", "uncertain"]
    reason: str
    vertices_m: list[Vec3]
    surface_ids: list[str]
    blocker_object_id: str | None


class MethodAccounting(Contract):
    model_config = ConfigDict(json_schema_serialization_defaults_required=False)
    cache_before: int = Field(ge=0, le=5000)
    cache_after: int = Field(ge=0, le=5000)
    eligible_cached_paths: int = Field(ge=0)
    reconstructed_paths: int = Field(ge=0)
    validated_reused_paths: int = Field(ge=0)
    invalidated_paths: int = Field(ge=0)
    unsupported_paths: int = Field(ge=0)
    uncertain_paths: int = Field(ge=0)
    freshly_solved_paths: int = Field(ge=0)
    independently_discovered_paths: int = Field(default=0, ge=0)
    full_solver_calls: int = Field(ge=0, le=1)
    refresh_requested: bool
    refresh_performed: bool
    refresh_reasons: list[str]
    completeness: Literal[
        "finite_budget_full_solve",
        "cached_topologies_only_births_may_be_missing",
        "supported_candidate_search",
        "budget_limited_candidate_search",
    ]

    @model_validator(mode="after")
    def accounting(self) -> Self:
        if self.refresh_performed != bool(self.full_solver_calls):
            raise ValueError("Refresh accounting must reflect actual full solver calls")
        if self.refresh_performed and not self.refresh_requested:
            raise ValueError("Performed refresh requires a recorded request/reason")
        if self.full_solver_calls and (
            self.validated_reused_paths or self.independently_discovered_paths
        ):
            raise ValueError(
                "Full replacement frame cannot count discarded attempts as output reuse"
            )
        return self


class ResearchFrame(Contract):
    execution: ExecutionDiagnostics | None = None
    model_config = ConfigDict(json_schema_serialization_defaults_required=False)
    schema_version: Literal["3.0", "4.0", "5.0"] = "3.0"
    method: MethodId
    method_sha256: Hash
    scenario_sha256: Hash
    state_sha256: Hash
    frame: SimulationFrame
    vehicle_poses: list[EntityState]
    path_details: list[PathDetail]
    links: list[LinkSummary]
    path_audits: list[PathAudit]
    diagnostics: list[CandidateDiagnostic]
    accounting: MethodAccounting
    timings_s: dict[str, FiniteFloat]
    geometry_maximum_error_m: FiniteFloat | None
    recorded_at: str
    discovery: DiscoveryStats | None = None
    scheduler: SchedulerStats | None = None

    @model_validator(mode="after")
    def integrity(self) -> Self:
        ids = [p.id for p in self.frame.paths]
        if sorted(ids) != sorted(p.path_id for p in self.path_details) or sorted(ids) != sorted(
            p.path_id for p in self.path_audits
        ):
            raise ValueError("Every path requires one geometry detail and one provenance audit")
        if self.state_sha256 != pose_hash(self.frame.entities, self.vehicle_poses):
            raise ValueError("Research state hash mismatch")
        audits = {p.path_id: p for p in self.path_audits}
        fresh = reused = discovered = 0
        for p in self.frame.paths:
            audit = audits[p.id]
            if audit.transmitter_id != p.transmitter_id or audit.receiver_id != p.receiver_id:
                raise ValueError("Audit endpoint identity mismatch")
            if (
                audit.last_full_refresh_frame > self.frame.frame_index
                or audit.age_frames != self.frame.frame_index - audit.last_full_refresh_frame
            ):
                raise ValueError("Invalid cache age or refresh frame")
            if audit.coefficient_source == "sionna_fresh":
                if p.state != "computed":
                    raise ValueError("Fresh Sionna coefficient must be computed")
                fresh += 1
            else:
                if (
                    p.state not in ("reused", "discovered")
                    or audit.validation_status != "validated"
                    or audit.topology_support != "supported"
                ):
                    raise ValueError("Only supported, validated reconstructed paths may be reused")
                required = (
                    "numpy_physics"
                    if self.method in ("REFIT", "DISCOVER", "ADAPT", "ROUND_ROBIN")
                    else "distance_approximation"
                )
                if self.method == "FULL" or audit.coefficient_source != required:
                    raise ValueError("Coefficient provenance differs from method")
                if p.state == "discovered":
                    if (
                        self.method not in ("DISCOVER", "ADAPT", "ROUND_ROBIN")
                        or audit.discovery is None
                    ):
                        raise ValueError("Discovered paths require DISCOVER lifecycle provenance")
                    discovered += 1
                else:
                    reused += 1
        if (fresh, reused, discovered) != (
            self.accounting.freshly_solved_paths,
            self.accounting.validated_reused_paths,
            self.accounting.independently_discovered_paths,
        ):
            raise ValueError("Output path accounting mismatch")
        if self.method == "DISCOVER" and (self.schema_version != "4.0" or self.discovery is None):
            raise ValueError("DISCOVER requires version 4 discovery accounting")
        if self.method in ("ADAPT", "ROUND_ROBIN"):
            if self.schema_version != "5.0" or self.scheduler is None or self.discovery is None:
                raise ValueError("Scheduled methods require version 5 diagnostics")
            s = self.scheduler
            if s.mode != self.method or s.used_budget != sum(r.executed for r in s.receivers):
                raise ValueError("Scheduler execution accounting mismatch")
            if (
                s.used_budget > s.candidate_budget
                or s.unused_budget != s.candidate_budget - s.used_budget
            ):
                raise ValueError("Candidate allocation exceeds configured budget")
            if s.full_calls_outside_candidate_budget != self.accounting.full_solver_calls:
                raise ValueError("Scheduler FULL accounting mismatch")
        if self.accounting.full_solver_calls:
            if self.frame.provenance != "sionna_rt":
                raise ValueError("Full refresh must retain Sionna provenance")
        elif self.frame.provenance != "validated_incremental":
            raise ValueError("Incremental frame provenance required")
        return self


class ResearchIndex(FrameIndex):
    full_solver_calls: int = Field(ge=0, le=1)
    reused_paths: int = Field(ge=0)
    refresh_reasons: list[str]


class ResearchRun(DynamicRun):
    model_config = ConfigDict(json_schema_extra=optional_execution)
    execution: ExecutionConfig | None = None
    schema_version: Literal["3.0", "4.0", "5.0"] = "3.0"
    method: MethodConfig | DiscoverConfig | SchedulerConfig
    method_sha256: Hash
    reference_recording_guard_active: bool = False
    frames: list[ResearchIndex] = Field(default_factory=list, max_length=240)
    update_mechanism: str = (
        "CPU topology reconstruction/visibility/coefficients; explicit Sionna FULL refresh"
    )

    @model_validator(mode="after")
    def method_integrity(self) -> Self:
        if self.method_sha256 != content_hash(self.method):
            raise ValueError("Method hash mismatch")
        ResearchRequest(scenario=self.scenario, method=self.method)
        return self


class ResearchRunList(Contract):
    runs: list[ResearchRun]
    unavailable_runs: list[str] = Field(default_factory=list)


class ResearchBatch(Contract):
    run_id: str
    frames: list[ResearchFrame] = Field(max_length=2)
    available_frames: int
