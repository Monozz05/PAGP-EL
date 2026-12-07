"""Local control plane: no solver imports and no implicit computational jobs."""

from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.gzip import GZipMiddleware
from pydantic import ValidationError

from wave_twin import __version__
from wave_twin.contracts import CompatibilityReport, CompatibilityResponse, Health
from wave_twin.environment import package_versions
from wave_twin.jobs import JobManager, QueueFullError
from wave_twin.paths import COMPATIBILITY_REPORT
from wave_twin.scene_import import DATA, load_scene, validate_placement
from wave_twin.urban_contracts import (
    JobStatus,
    RunList,
    SceneList,
    SceneSummary,
    StaticConfig,
    StaticResult,
    UrbanScene,
)


def create_app(report_path: Path = COMPATIBILITY_REPORT, *, jobs_root=None):
    manager = JobManager(jobs_root)
    from wave_twin.dynamic_api import router
    from wave_twin.dynamic_jobs import DynamicJobs

    dynamic = DynamicJobs(jobs_root.parent / (jobs_root.name + "-dynamic") if jobs_root else None)
    from wave_twin import research_storage
    from wave_twin.research_api import router as research_router

    research = DynamicJobs(
        jobs_root.parent / (jobs_root.name + "-research") if jobs_root else None,
        storage=research_storage,
        worker_module="wave_twin.research_worker",
        id_prefix="research",
    )

    from wave_twin import coverage_storage
    from wave_twin.coverage_api import router as coverage_router

    coverage = DynamicJobs(
        jobs_root.parent / (jobs_root.name + "-coverage") if jobs_root else None,
        storage=coverage_storage,
        worker_module="wave_twin.coverage_worker",
        id_prefix="coverage",
        stalled_s=1200,
    )

    @asynccontextmanager
    async def lifespan(app):
        manager.start()
        try:
            dynamic.start()
            research.start()
            coverage.start()
            yield
        finally:
            coverage.close()
            research.close()
            dynamic.close()
            manager.close()

    app = FastAPI(title="WAVE TWIN", version=__version__, lifespan=lifespan)
    app.add_middleware(GZipMiddleware, minimum_size=1500)
    app.include_router(router(dynamic))
    app.include_router(research_router(research))
    app.include_router(coverage_router(coverage))
    from wave_twin.evaluation_api import router as evaluation_router

    app.include_router(evaluation_router())
    from wave_twin.app_api import router as app_router

    app.include_router(
        app_router(dict(static=manager, dynamic=dynamic, research=research, coverage=coverage))
    )

    @lru_cache(maxsize=4)
    def scene_by_id(identity):
        try:
            return load_scene(identity)
        except FileNotFoundError as exc:
            raise HTTPException(404, "Scene not found") from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.get("/api/scenes", response_model=SceneList)
    def scenes():
        summaries = []
        for path in sorted((DATA / "scenes").glob("*/scene.json")):
            summary = path.with_name("summary.json")
            if summary.is_file():
                summaries.append(SceneSummary.model_validate_json(summary.read_text("utf-8")))
            else:
                s = scene_by_id(path.parent.name)
                summaries.append(
                    SceneSummary(
                        id=s.scene.id,
                        name=s.scene.name,
                        scene_sha256=s.scene_sha256,
                        statistics=s.statistics,
                        acquired_at=s.acquired_at,
                    )
                )
        return SceneList(
            scenes=sorted(summaries, key=lambda s: (s.id != "bengaluru-indiranagar-300", s.id))
        )

    @app.get("/api/scenes/{identity}", response_model=UrbanScene)
    def scene(identity: str):
        return scene_by_id(identity)

    @app.post("/api/jobs", response_model=JobStatus, status_code=202)
    def submit(config: StaticConfig):
        try:
            validate_placement(scene_by_id(config.scene_id), config)
            return manager.submit(config)
        except QueueFullError as exc:
            raise HTTPException(429, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(503, str(exc)) from exc

    @app.get("/api/jobs", response_model=RunList)
    def runs():
        return RunList(runs=manager.recent())

    def job_call(function, identity):
        try:
            return function(identity)
        except FileNotFoundError as exc:
            raise HTTPException(404, "Job not found") from exc
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.get("/api/jobs/{identity}", response_model=JobStatus)
    def job(identity: str):
        return job_call(manager.get, identity)

    @app.post("/api/jobs/{identity}/cancel", response_model=JobStatus)
    def cancel(identity: str):
        return job_call(manager.cancel, identity)

    @app.get("/api/jobs/{identity}/result", response_model=StaticResult)
    def result(identity: str):
        return job_call(manager.result, identity)

    @app.get("/api/health", response_model=Health)
    def health():
        return Health(version=__version__, packages=package_versions())

    @app.get("/api/compatibility", response_model=CompatibilityResponse)
    def compatibility():
        if not report_path.is_file():
            return CompatibilityResponse(
                report=None,
                unavailable_reason="No compatibility run recorded. Run wave-twin compatibility.",
            )
        try:
            report = CompatibilityReport.model_validate_json(report_path.read_text("utf-8"))
        except (ValidationError, OSError) as exc:
            raise HTTPException(
                503, "Stored compatibility evidence is invalid or unreadable"
            ) from exc
        return CompatibilityResponse(report=report, unavailable_reason=None)

    return app


app = create_app()
