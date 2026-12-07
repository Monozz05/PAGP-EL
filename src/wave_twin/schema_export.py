import json
from pathlib import Path

from wave_twin.adaptive_contracts import RiskPolicy
from wave_twin.adaptive_metrics import SchedulerHistory
from wave_twin.comparison import ComparisonRequest, FrameComparison
from wave_twin.contracts import (
    CompatibilityReport,
    CompatibilityResponse,
    Health,
    SceneManifest,
    SimulationFrame,
)
from wave_twin.coverage_contracts import CoverageConfig, CoverageRun
from wave_twin.dynamic_contracts import (
    DynamicFrame,
    DynamicPreview,
    DynamicRun,
    DynamicRunList,
    DynamicScene,
    FrameBatch,
    Scenario,
    ScenarioList,
)
from wave_twin.gpu.reports import BenchmarkLibrary
from wave_twin.gpu.telemetry import DeviceTelemetry
from wave_twin.research_contracts import (
    ResearchBatch,
    ResearchFrame,
    ResearchRequest,
    ResearchRun,
    ResearchRunList,
    SurfaceCatalogueData,
)
from wave_twin.urban_contracts import (
    JobStatus,
    RunList,
    SceneList,
    StaticConfig,
    StaticResult,
    UrbanScene,
)


def export(directory: Path):
    directory.mkdir(parents=True, exist_ok=True)
    for model in (
        CoverageConfig,
        CoverageRun,
        Health,
        DeviceTelemetry,
        BenchmarkLibrary,
        SchedulerHistory,
        RiskPolicy,
        SceneManifest,
        SimulationFrame,
        CompatibilityReport,
        CompatibilityResponse,
        UrbanScene,
        StaticConfig,
        StaticResult,
        JobStatus,
        SceneList,
        RunList,
        Scenario,
        ScenarioList,
        DynamicScene,
        DynamicRun,
        DynamicRunList,
        DynamicFrame,
        DynamicPreview,
        FrameBatch,
        ResearchBatch,
        SurfaceCatalogueData,
        ResearchFrame,
        ResearchRequest,
        ResearchRun,
        ResearchRunList,
        ComparisonRequest,
        FrameComparison,
    ):
        schema = model.model_json_schema(mode="serialization")
        schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
        (directory / f"{model.__name__}.schema.json").write_text(
            json.dumps(schema, indent=2) + "\n", encoding="utf-8"
        )
