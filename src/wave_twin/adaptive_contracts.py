"""Observable scheduling policy and bounded diagnostics; no GPU dependencies."""

from typing import Literal

from pydantic import Field, FiniteFloat, model_validator

from wave_twin.contracts import Contract


class RiskWeights(Contract):
    motion: FiniteFloat = Field(default=2, ge=0)
    full_motion: FiniteFloat = Field(default=1, ge=0)
    turn: FiniteFloat = Field(default=0.5, ge=0)
    obstacle: FiniteFloat = Field(default=2, ge=0)
    churn: FiniteFloat = Field(default=2, ge=0)
    boundary: FiniteFloat = Field(default=1, ge=0)
    incidence: FiniteFloat = Field(default=1, ge=0)
    age: FiniteFloat = Field(default=1, ge=0)
    backlog: FiniteFloat = Field(default=0.5, ge=0)
    refresh_age: FiniteFloat = Field(default=0.5, ge=0)


class RiskPolicy(Contract):
    name: str = "p5-interpretable-v1"
    weights: RiskWeights = Field(default_factory=RiskWeights)
    motion_scale_m: FiniteFloat = Field(default=1, gt=0)
    full_motion_scale_m: FiniteFloat = Field(default=5, gt=0)
    obstacle_scale_m: FiniteFloat = Field(default=1, gt=0)
    obstacle_radius_m: FiniteFloat = Field(default=10, gt=0)
    boundary_scale_m: FiniteFloat = Field(default=0.5, gt=0)
    service_age_scale_frames: int = Field(default=4, ge=1, le=240)
    minimum_service: int = Field(default=1, ge=1, le=64)
    maximum_allocation: int = Field(default=16, ge=1, le=20000)
    max_refresh_age: int = Field(default=12, ge=1, le=240)
    discretionary_refresh: bool = True
    high_risk_threshold: FiniteFloat = Field(default=0.65, ge=0, le=1)
    high_risk_frames: int = Field(default=2, ge=1, le=240)
    refresh_cooldown: int = Field(default=4, ge=0, le=240)
    uniform_risk: bool = False
    candidate_order: Literal["length", "identity"] = "length"

    @model_validator(mode="after")
    def limits(self):
        if self.minimum_service > self.maximum_allocation:
            raise ValueError("Minimum service cannot exceed maximum allocation")
        return self


class ReceiverSchedule(Contract):
    receiver_id: str
    score: FiniteFloat | None = Field(ge=0, le=1)
    features: dict[str, FiniteFloat]
    contributions: dict[str, FiniteFloat]
    missing_reasons: dict[str, str] = Field(default_factory=dict)
    available_candidates: int = Field(ge=0)
    requested: int = Field(ge=0)
    allocated: int = Field(ge=0)
    executed: int = Field(ge=0)
    deferred: int = Field(ge=0)
    cycle_remaining: int = Field(ge=0)
    cycle_started_frame: int = Field(default=0, ge=0)
    oldest_deferred_age_frames: int = Field(default=0, ge=0)
    completed_cycles: int = Field(ge=0)
    service_age_before: int = Field(ge=0)
    last_service_frame: int
    minimum_satisfied: bool
    scheduling_reason: str
    selected_surface_ids: list[str] = Field(default_factory=list, max_length=64)
    selected_ids_omitted: int = Field(default=0, ge=0)


class SchedulerStats(Contract):
    policy_sha256: str
    policy_name: str
    mode: Literal["ADAPT", "ROUND_ROBIN"]
    candidate_budget: int = Field(ge=0)
    used_budget: int = Field(default=0, ge=0)
    unused_budget: int = Field(ge=0)
    insufficient_minimum_budget: bool = False
    discretionary_search_performed: bool = False
    skipped_reason: str | None = None
    refresh_kind: Literal["none", "mandatory", "quality", "mandatory_and_quality"] = "none"
    refresh_reasons: list[str] = Field(default_factory=list)
    mandatory_work_outside_budget: bool = True
    budget_overrun_reasons: list[str] = Field(default_factory=list)
    full_calls_outside_candidate_budget: int = Field(default=0, ge=0, le=1)
    maximum_observed_service_gap: int = Field(default=0, ge=0)
    high_risk_streak: int = Field(default=0, ge=0)
    cooldown_remaining: int = Field(default=0, ge=0)
    receivers: list[ReceiverSchedule]
    semantics: str = (
        "Heuristic scheduling risk, not error probability. Candidate cycles span changing "
        "states, never imply single-frame exhaustive search. Mandatory validation and FULL "
        "are outside the reflection-attempt budget."
    )
