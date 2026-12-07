"""CPU-only research control and isolated, post-computation comparison endpoints."""

from functools import lru_cache

from fastapi import APIRouter, HTTPException, Query

from wave_twin.adaptive_contracts import RiskPolicy
from wave_twin.adaptive_metrics import SchedulerHistory, history
from wave_twin.comparison import (
    ComparisonRequest,
    FrameComparison,
    add_birth_metrics,
    compare_frames,
)
from wave_twin.dynamic_contracts import Scenario, ScenarioList
from wave_twin.dynamic_scenes import dynamic_scene
from wave_twin.dynamic_storage import safe_id
from wave_twin.jobs import QueueFullError
from wave_twin.motion import validate_scenario
from wave_twin.paths import PROJECT_ROOT
from wave_twin.research_contracts import (
    CatalogueSurface,
    ResearchBatch,
    ResearchFrame,
    ResearchRequest,
    ResearchRun,
    ResearchRunList,
    SurfaceCatalogueData,
)
from wave_twin.research_scenarios import presets
from wave_twin.research_storage import read_frame
from wave_twin.storage import atomic_json


def router(manager):
    api = APIRouter(prefix="/api/research")

    from wave_twin.gpu.reports import BenchmarkLibrary, library
    from wave_twin.gpu.telemetry import DeviceTelemetry, snapshot

    @api.get("/gpu/telemetry", response_model=DeviceTelemetry)
    def gpu_telemetry():
        return snapshot()

    @api.get("/gpu/benchmarks", response_model=BenchmarkLibrary)
    def gpu_benchmarks():
        return library()

    def call(function, *args):
        try:
            return function(*args)
        except FileNotFoundError as exc:
            raise HTTPException(404, "Local research recording not found") from exc
        except QueueFullError as exc:
            raise HTTPException(429, str(exc)) from exc
        except (ValueError, OSError) as exc:
            raise HTTPException(409, str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(503, str(exc)) from exc

    @api.get("/scenarios", response_model=ScenarioList)
    def scenarios(
        include_discovery: bool = False,
        include_adaptive: bool = False,
        include_scaling: bool = False,
    ):
        values = presets()
        if include_discovery:
            from wave_twin.discovery_scenarios import presets as discovery_presets

            values = list({s.id: s for s in [*values, *discovery_presets()]}.values())
        if include_adaptive:
            from wave_twin.adaptive_scenarios import presets as adaptive_presets

            values = list({s.id: s for s in [*values, *adaptive_presets()]}.values())
        if include_scaling:
            from wave_twin.dynamic_storage import scenarios as saved_scenarios

            values = list(
                {
                    s.id: s
                    for s in [*values, *[s for s in saved_scenarios() if s.id.startswith("p8-")]]
                }.values()
            )
        return ScenarioList(scenarios=values)

    @api.get("/policies/frozen", response_model=RiskPolicy)
    def frozen_policy():
        return RiskPolicy()

    @lru_cache(maxsize=4)
    def catalogue_data(identity):
        from wave_twin.topology import SurfaceIndex

        scene = dynamic_scene(identity)
        index = SurfaceIndex(scene.scene.meshes, scene.scene_sha256)
        return SurfaceCatalogueData(
            scene_sha256=scene.scene_sha256,
            surfaces=[
                CatalogueSurface(
                    id=s.id,
                    object_id=s.object_id,
                    material_id=s.material_id,
                    primitives=list(s.primitives),
                    normal=tuple(s.normal),
                    origin=tuple(s.origin),
                    lower_m=tuple(s.triangles.min(axis=(0, 1))),
                    upper_m=tuple(s.triangles.max(axis=(0, 1))),
                    geometry_version=s.geometry_version,
                )
                for s in sorted(index.surfaces.values(), key=lambda s: s.id)
                if not s.moving
            ],
        )

    @api.get("/surface-catalogue/{identity}", response_model=SurfaceCatalogueData)
    def catalogue(identity: str):
        return call(catalogue_data, identity)

    @api.post("/scenarios", response_model=Scenario)
    def save(scenario: Scenario):
        call(validate_scenario, call(dynamic_scene, scenario.scene_id), scenario)
        path = PROJECT_ROOT / "data" / "research-scenarios" / (safe_id(scenario.id) + ".json")
        call(atomic_json, path, scenario.model_dump(mode="json"))
        return scenario

    @api.post("/runs", response_model=ResearchRun, status_code=202)
    def submit(request: ResearchRequest):
        call(validate_scenario, call(dynamic_scene, request.scenario.scene_id), request.scenario)
        return call(manager.submit, request)

    @api.get("/runs", response_model=ResearchRunList)
    def runs(offset: int = Query(0, ge=0, le=100000)):
        values, errors = manager.recent(100, offset)
        return ResearchRunList(runs=values, unavailable_runs=errors)

    @api.get("/runs/{identity}", response_model=ResearchRun)
    def get(identity: str):
        return call(manager.get, identity)

    @api.get("/runs/{identity}/scheduler-history", response_model=SchedulerHistory)
    def scheduler_history(identity: str, reference: str | None = None):
        run = call(manager.get, identity)
        paired = call(manager.get, reference) if reference else None
        return call(history, run, paired, manager.root)

    @api.post("/runs/{identity}/{action}", response_model=ResearchRun)
    def action(identity: str, action: str):
        return call(manager.request, identity, action)

    @api.get("/runs/{identity}/frames/{index}", response_model=ResearchFrame)
    def frame(identity: str, index: int):
        return call(read_frame, identity, index, manager.root)

    @api.get("/runs/{identity}/frames", response_model=ResearchBatch)
    def frames(identity: str, start: int = Query(0, ge=0), count: int = Query(1, ge=1, le=2)):
        run = call(manager.get, identity)
        return ResearchBatch(
            run_id=identity,
            available_frames=len(run.frames),
            frames=[
                call(read_frame, identity, i, manager.root)
                for i in range(start, min(start + count, len(run.frames)))
            ],
        )

    @api.get("/runs/{identity}/events")
    def events(identity: str, after: int = Query(-1, ge=-1)):
        run = call(manager.get, identity)
        entries = run.frames[after + 1 : after + 17]
        return {
            "run_id": identity,
            "state": run.state,
            "stage": run.stage,
            "available_frames": len(run.frames),
            "expected_frames": run.expected_frames,
            "next_cursor": entries[-1].index if entries else after,
            "frames": [entry.model_dump(mode="json") for entry in entries],
        }

    @api.post("/compare", response_model=FrameComparison)
    def compare(request: ComparisonRequest):
        reference, method = (
            call(manager.get, identity)
            for identity in (request.reference_run_id, request.method_run_id)
        )
        rf = call(read_frame, reference.id, request.frame_index, manager.root)
        mf = call(read_frame, method.id, request.frame_index, manager.root)
        result = call(compare_frames, rf, mf, reference, method, None, request.reference_kind)
        previous = (
            call(read_frame, reference.id, request.frame_index - 1, manager.root)
            if request.frame_index
            else None
        )
        return call(add_birth_metrics, result, rf, mf, previous)

    return api
