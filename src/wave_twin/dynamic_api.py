"""Pull-based live transport: one bounded response per request, no frame broadcasts."""

from fastapi import APIRouter, HTTPException, Query

from wave_twin.dynamic_contracts import (
    DynamicFrame,
    DynamicRun,
    DynamicRunList,
    DynamicScene,
    FrameBatch,
    Scenario,
    ScenarioList,
)
from wave_twin.dynamic_scenes import dynamic_scene
from wave_twin.dynamic_storage import read_frame, save_scenario, scenarios
from wave_twin.jobs import QueueFullError
from wave_twin.motion import validate_scenario


def router(manager):
    api = APIRouter(prefix="/api/dynamic")

    def call(function, *args):
        try:
            return function(*args)
        except FileNotFoundError as exc:
            raise HTTPException(404, "Local scenario/run/frame not found") from exc
        except QueueFullError as exc:
            raise HTTPException(429, str(exc)) from exc
        except (ValueError, OSError) as exc:
            raise HTTPException(409, str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(503, str(exc)) from exc

    @api.get("/scenarios", response_model=ScenarioList)
    def listing():
        return ScenarioList(scenarios=call(scenarios))

    @api.post("/scenarios/validate", response_model=Scenario)
    def validate(scenario: Scenario):
        return call(validate_scenario, call(dynamic_scene, scenario.scene_id), scenario)

    @api.post("/scenarios", response_model=Scenario)
    def save(scenario: Scenario):
        validate(scenario)
        return call(save_scenario, scenario)

    from wave_twin.dynamic_contracts import DynamicPreview, PoseState
    from wave_twin.motion import state_at
    from wave_twin.storage import content_hash

    @api.post("/scenarios/preview", response_model=DynamicPreview)
    def preview(scenario: Scenario):
        validate(scenario)
        entities, vehicles = state_at(scenario, 0)
        return DynamicPreview(
            scenario_sha256=content_hash(scenario),
            state=PoseState(entities=entities, vehicles=vehicles),
        )

    @api.get("/scenes/{identity}", response_model=DynamicScene)
    def scene(identity: str):
        return call(dynamic_scene, identity)

    @api.post("/runs", response_model=DynamicRun, status_code=202)
    def submit(scenario: Scenario):
        validate(scenario)
        return call(manager.submit, scenario)

    @api.get("/runs", response_model=DynamicRunList)
    def runs(offset: int = Query(0, ge=0, le=100000)):
        # Bounded pages of 30; older recordings stay reachable through offsets.
        values, errors = manager.recent(30, offset)
        return DynamicRunList(runs=values, unavailable_runs=errors)

    @api.get("/runs/{identity}", response_model=DynamicRun)
    def get(identity: str):
        return call(manager.get, identity)

    @api.post("/runs/{identity}/{action}", response_model=DynamicRun)
    def action(identity: str, action: str):
        return call(manager.request, identity, action)

    @api.get("/runs/{identity}/frames/{index}", response_model=DynamicFrame)
    def frame(identity: str, index: int):
        return call(read_frame, identity, index, manager.root)

    @api.get("/runs/{identity}/frames", response_model=FrameBatch)
    def frames(identity: str, start: int = Query(0, ge=0), count: int = Query(1, ge=1, le=2)):
        run = call(manager.get, identity)
        return FrameBatch(
            run_id=identity,
            frames=[
                call(read_frame, identity, i, manager.root)
                for i in range(start, min(start + count, len(run.frames)))
            ],
            available_frames=len(run.frames),
        )

    @api.get("/runs/{identity}/events")
    def events(identity: str, after: int = Query(-1, ge=-1)):
        # Cursor is client acknowledgement. Slow/disconnected clients create no queue.
        # Full recordings remain on disk; metadata event batches contain no path geometry.
        run = call(manager.get, identity)
        entries = run.frames[after + 1 : after + 17]
        return {
            "run_id": identity,
            "state": run.state,
            "stage": run.stage,
            "request": run.request,
            "error": run.error,
            "available_frames": len(run.frames),
            "expected_frames": run.expected_frames,
            "next_cursor": entries[-1].index if entries else after,
            "frames": [f.model_dump(mode="json") for f in entries],
            "timings_s": run.timings_s,
        }

    return api
