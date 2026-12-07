"""Frozen experiment manifests and integrity checks; no GPU initialization."""

import hashlib
import json
import platform
from pathlib import Path
from typing import Literal, Self

from pydantic import Field, model_validator

from wave_twin.contracts import Contract
from wave_twin.environment import package_versions
from wave_twin.paths import PROJECT_ROOT
from wave_twin.research_contracts import ResearchRequest
from wave_twin.research_storage import read_frame, read_run
from wave_twin.storage import content_hash

EXPERIMENTS = PROJECT_ROOT / "data" / "experiments"
SCIENTIFIC_FILES = (
    "contracts coordinates dynamic_contracts dynamic_engine dynamic_scenes dynamic_storage "
    "electromagnetics geodesy meshing motion numerics path_tracking topology "
    "static_engine scene_import urban_contracts storage lease research_contracts "
    "research_worker research_storage research_isolation incremental discovery "
    "adaptive_contracts scheduling evaluation evaluation_runner"
).split()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fingerprint():
    source = PROJECT_ROOT / "src/wave_twin"
    files = [source / (name + ".py") for name in SCIENTIFIC_FILES]
    files += [p for p in (source / "gpu").rglob("*") if p.suffix in {".py", ".cu"}]
    return {
        "source": {p.relative_to(PROJECT_ROOT).as_posix(): digest(p) for p in sorted(files)},
        "packages": package_versions(),
        "python": platform.python_version(),
    }


class Trial(Contract):
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{0,70}$")
    groups: list[str] = Field(min_length=1)
    split: Literal["pilot", "development", "held_out", "timing_repeat"]
    realization: str
    repeat: int = Field(ge=0)
    variant: str
    request: ResearchRequest


class ExperimentPlan(Contract):
    schema_version: Literal["9.0"] = "9.0"
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{0,60}$")
    description: str
    ordering_seed: int
    implementation: dict
    trials: list[Trial] = Field(min_length=1, max_length=2000)
    frequency_offsets_hz: list[float] = Field(default_factory=lambda: [-1e7, -5e6, 0, 5e6, 1e7])
    minimum_free_bytes: int = Field(default=5 * 1024**3, ge=1024**3)
    worker_timeout_s: int = Field(default=900, ge=30, le=7200)

    @model_validator(mode="after")
    def unique(self) -> Self:
        if len({t.id for t in self.trials}) != len(self.trials):
            raise ValueError("Duplicate trial identities")
        if len(set(self.frequency_offsets_hz)) != len(self.frequency_offsets_hz):
            raise ValueError("Duplicate frequency offsets")
        return self


def freeze(plan: ExperimentPlan, root=EXPERIMENTS):
    if plan.implementation != fingerprint():
        raise ValueError("Scientific implementation differs from requested freeze")
    directory = root / plan.id
    directory.mkdir(parents=True, exist_ok=False)
    raw = plan.model_dump_json(indent=2).encode()
    (directory / "plan.json").write_bytes(raw)
    (directory / "plan.sha256").write_text(hashlib.sha256(raw).hexdigest(), encoding="ascii")
    return directory


def load_plan(directory: Path, *, verify_source=True):
    path = directory / "plan.json"
    if digest(path) != (directory / "plan.sha256").read_text().strip():
        raise ValueError("Experiment plan checksum mismatch")
    plan = ExperimentPlan.model_validate_json(path.read_bytes())
    if directory.name != plan.id:
        raise ValueError("Experiment directory identity mismatch")
    if verify_source and plan.implementation != fingerprint():
        raise ValueError("Frozen scientific source, Python or dependencies changed")
    return plan


def validate_artifact(trial: Trial, run_id: str, root: Path):
    run = read_run(run_id, root)
    expected = trial.request
    if (
        run.state != "completed"
        or run.scenario_sha256 != content_hash(expected.scenario)
        or run.method_sha256 != content_hash(expected.method)
        or run.execution != expected.execution
        or run.packages != package_versions()
    ):
        raise ValueError("Incomplete or incompatible experimental artifact")
    for i in range(run.expected_frames):
        read_frame(run_id, i, root)
    files = [root / run_id / "run.json", *sorted((root / run_id / "frames").glob("*.json"))]
    return {p.relative_to(root / run_id).as_posix(): digest(p) for p in files}


def verify_seal(trial: Trial, attempt: Path, root: Path, plan_hash: str):
    seal = json.loads((attempt / "seal.json").read_text())
    if seal["plan_sha256"] != plan_hash or seal["request_sha256"] != content_hash(trial.request):
        raise ValueError("Artifact seal belongs to another frozen configuration")
    actual = validate_artifact(trial, attempt.name, root)
    if actual != seal["files"]:
        raise ValueError("Completed experimental artifact changed after sealing")
    return seal
