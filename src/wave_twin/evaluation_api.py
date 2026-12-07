"""Read-only experiment inspection; never owns or recovers CLI worker processes."""

import csv
import json
import re
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse

from wave_twin.evaluation import EXPERIMENTS, digest, load_plan
from wave_twin.paths import PROJECT_ROOT
from wave_twin.research_storage import read_frame, read_run
from wave_twin.storage import content_hash, read_atomic_text

# Evidence role of each Phase 9 plan (docs/phase9/RESULTS.md, execution accounting T00).
ROLES = {
    "p9-final-v2": ("primary", "Corrected primary matrix used for final inference"),
    "p9-final-v1": ("excluded", "Excluded: timing instrumentation; preserved for audit only"),
    "p9-timing-pilot-v1": ("pilot", "Planning pilot; not inference evidence"),
    "p9-hold-v1": ("auxiliary-hold4", "HOLD-4 channel-only baseline; separate from point links"),
    "p9-coverage-v1": ("auxiliary-coverage", "Native coverage capability study; not incremental"),
}


def router(root: Path = EXPERIMENTS):
    api = APIRouter(prefix="/api/experiments", tags=["experiments"])

    def directory(identity):
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,60}", identity):
            raise HTTPException(422, "Invalid experiment identity")
        path = root / identity
        if not (path / "plan.json").is_file():
            raise HTTPException(404, "Experiment not found")
        return path

    def evidence(identity):
        path = directory(identity)
        try:
            plan = load_plan(path, verify_source=False)
            progress = (
                json.loads(read_atomic_text(path / "progress.json"))
                if (path / "progress.json").exists()
                else {"state": "frozen", "trials": {}}
            )
            if progress.get("plan_sha256", digest(path / "plan.json")) != digest(
                path / "plan.json"
            ):
                raise ValueError("Progress does not match frozen plan")
            return plan, progress
        except (ValueError, KeyError) as exc:
            raise HTTPException(409, str(exc)) from exc

    @api.get("")
    def experiments():
        items, unavailable = [], []
        for path in sorted(root.glob("*/plan.json")):
            try:
                plan, progress = evidence(path.parent.name)
                items.append(
                    dict(
                        id=plan.id,
                        description=plan.description,
                        state=progress["state"],
                        planned=len(plan.trials),
                        completed=sum(
                            t["state"] == "completed" for t in progress["trials"].values()
                        ),
                        frames=sum(t.get("frames", 0) for t in progress["trials"].values()),
                        split=sorted({t.split for t in plan.trials}),
                        role=ROLES.get(plan.id, ("unclassified", "No recorded evidence role"))[0],
                        role_note=ROLES.get(plan.id, ("", "No recorded evidence role"))[1],
                    )
                )
            except HTTPException as exc:
                unavailable.append(dict(id=path.parent.name, reason=str(exc.detail)))
        return dict(experiments=items, unavailable=unavailable)

    @api.get("/{identity}")
    def experiment(
        identity: str,
        offset: int = Query(0, ge=0),
        limit: int = Query(50, ge=1, le=100),
        variant: str = Query("", max_length=40),
        backend: str = Query("", max_length=20),
        scene: str = Query("", max_length=60),
        group: str = Query("", max_length=40),
        split: str = Query("", max_length=40),
        receivers: int | None = Query(None, ge=1, le=64),
        repeat: int | None = Query(None, ge=0, le=100),
        q: str = Query("", max_length=80),
    ):
        plan, progress = evidence(identity)

        def keep(t):
            backend_name = t.request.execution.backend if t.request.execution else "REFERENCE"
            text = " ".join([t.id, t.variant, backend_name, t.split, t.realization, *t.groups])
            return (
                (not variant or t.variant == variant)
                and (not backend or backend_name == backend)
                and (not scene or t.request.scenario.scene_id == scene)
                and (not group or group in t.groups)
                and (not split or t.split == split)
                and (receivers is None or len(t.request.scenario.receivers) == receivers)
                and (repeat is None or t.repeat == repeat)
                and (not q or q.lower() in text.lower())
            )

        selected = [t for t in plan.trials if keep(t)]
        rows = []
        for t in selected[offset : offset + limit]:
            p = progress["trials"].get(t.id, {})
            rows.append(
                dict(
                    id=t.id,
                    variant=t.variant,
                    backend=t.request.execution.backend if t.request.execution else "REFERENCE",
                    groups=t.groups,
                    split=t.split,
                    realization=t.realization,
                    repeat=t.repeat,
                    scene=t.request.scenario.scene_id,
                    receivers=len(t.request.scenario.receivers),
                    state=p.get("state", "not_started"),
                    frames=p.get("frames", 0),
                    expected_frames=t.request.scenario.clock.frame_count,
                    process_wall_s=p.get("process_wall_s"),
                    error=p.get("error"),
                )
            )
        return dict(
            id=plan.id,
            description=plan.description,
            state=progress["state"],
            total=len(plan.trials),
            filtered_total=len(selected),
            facets=dict(
                variants=sorted({t.variant for t in plan.trials}),
                backends=sorted({
                    t.request.execution.backend if t.request.execution else "REFERENCE"
                    for t in plan.trials
                }),
                scenes=sorted({t.request.scenario.scene_id for t in plan.trials}),
                groups=sorted({g for t in plan.trials for g in t.groups}),
                splits=sorted({t.split for t in plan.trials}),
                receivers=sorted({len(t.request.scenario.receivers) for t in plan.trials}),
                repeats=sorted({t.repeat for t in plan.trials}),
            ),
            role=ROLES.get(plan.id, ("unclassified", ""))[0],
            offset=offset,
            trials=rows,
            frequency_offsets_hz=plan.frequency_offsets_hz,
            plan_sha256=digest(directory(identity) / "plan.json"),
            updated_at=progress.get("updated_at"),
            completed=sum(t["state"] == "completed" for t in progress["trials"].values()),
            failed=sum(
                t["state"] in {"failed", "invalid-artifact"} for t in progress["trials"].values()
            ),
        )

    @api.get("/{identity}/trials/{trial_id}")
    def trial(identity: str, trial_id: str):
        plan, progress = evidence(identity)
        selected = next((t for t in plan.trials if t.id == trial_id), None)
        if selected is None:
            raise HTTPException(404, "Trial not found")
        return dict(
            configuration=selected.model_dump(mode="json"),
            progress=progress["trials"].get(trial_id),
            integrity_note=(
                "Configuration hash verified; raw result seals verified by offline analysis"
            ),
        )

    @api.get("/{identity}/plan")
    def export_plan(identity: str):
        evidence(identity)
        return FileResponse(
            directory(identity) / "plan.json",
            media_type="application/json",
            filename=identity + "-plan.json",
        )

    @api.get("/{identity}/trials/{trial_id}/frame")
    def recorded_frame(identity: str, trial_id: str, index: int = Query(0, ge=0, le=239)):
        plan, progress = evidence(identity)
        selected = next((t for t in plan.trials if t.id == trial_id), None)
        state = progress["trials"].get(trial_id, {})
        if selected is None:
            raise HTTPException(404, "Trial not found")
        if state.get("state") != "completed":
            raise HTTPException(409, "Only sealed completed trials can be replayed here")
        root = directory(identity) / "runs"
        try:
            run = read_run(state["run_id"], root)
            seal = json.loads(read_atomic_text(root / run.id / "seal.json"))
            if (
                seal["plan_sha256"] != digest(directory(identity) / "plan.json")
                or seal["request_sha256"] != content_hash(selected.request)
                or seal["files"]["run.json"] != digest(root / run.id / "run.json")
                or run.scenario_sha256 != content_hash(selected.request.scenario)
                or run.method_sha256 != content_hash(selected.request.method)
                or run.execution != selected.request.execution
            ):
                raise ValueError("Recording does not match its sealed experiment configuration")
            if index >= len(run.frames):
                raise HTTPException(404, "Frame outside recording")
            frame = read_frame(run.id, index, root)
            return dict(run=run.model_dump(mode="json"), frame=frame.model_dump(mode="json"))
        except (ValueError, KeyError, FileNotFoundError) as exc:
            raise HTTPException(409, str(exc)) from exc

    @api.get("/{identity}/results")
    def results(identity: str):
        plan, _ = evidence(identity)
        pointer = directory(identity) / "analysis-pointer.json"
        if not pointer.exists():
            return dict(available=False, reason="No verified analysis snapshot published")
        try:
            link = json.loads(read_atomic_text(pointer))
            source = (PROJECT_ROOT / link["path"]).resolve()
            allowed = (PROJECT_ROOT / "docs/phase9/processed").resolve()
            if not source.is_relative_to(allowed) or source.name != "results.json":
                raise ValueError("Analysis source outside the authorized evidence directory")
            if digest(source) != link["sha256"]:
                raise ValueError("Analysis snapshot checksum mismatch")
            report = json.loads(read_atomic_text(source))
            if report["plan_id"] != plan.id or report["plan_sha256"] != digest(
                directory(identity) / "plan.json"
            ):
                raise ValueError("Analysis belongs to another plan")
            fields = [
                "trial_id",
                "variant",
                "backend",
                "scene_id",
                "split",
                "groups",
                "realization",
                "repeat",
                "scenario_sha256",
                "receiver_count",
                "process_wall_s",
                "channel_nmse",
                "matched_coefficient_nmse",
                "path_recall",
                "missing_path_frames",
                "full_calls",
                "backend_equivalence",
                "comparison_unavailable_reason",
            ]
            return dict(
                available=True,
                complete=report["complete"],
                completed_trials=report["completed_trials"],
                frames=report["frames"],
                source_sha256=link["sha256"],
                snapshot=report["progress_snapshot"],
                trials=[{k: r.get(k) for k in fields} for r in report["trials"]],
            )
        except (ValueError, KeyError, FileNotFoundError) as exc:
            raise HTTPException(409, str(exc)) from exc

    def publication(identity):
        """Final figure/table manifest bound to the currently published analysis hash."""
        plan, _ = evidence(identity)
        manifest_path = PROJECT_ROOT / "docs/phase9/publication" / (identity + ".json")
        pointer = directory(identity) / "analysis-pointer.json"
        if not manifest_path.exists() or not pointer.exists():
            return None
        try:
            manifest = json.loads(read_atomic_text(manifest_path))
            link = json.loads(read_atomic_text(pointer))
            if manifest["plan_id"] != plan.id or manifest["plan_sha256"] != digest(
                directory(identity) / "plan.json"
            ):
                raise ValueError("Publication belongs to another plan")
            if manifest["analysis_sha256"] != link["sha256"]:
                raise ValueError("Publication does not match the published analysis snapshot")
            return manifest
        except (ValueError, KeyError) as exc:
            raise HTTPException(409, str(exc)) from exc

    def published_file(identity, kind, name, suffix):
        manifest = publication(identity)
        if manifest is None:
            raise HTTPException(404, "No final publication")
        entry = next((e for e in manifest[kind] if e["name"] == name), None)
        if entry is None:
            raise HTTPException(404, "Not in publication")
        path = (PROJECT_ROOT / entry["path"]).resolve()
        allowed = (PROJECT_ROOT / "docs/phase9").resolve()
        if not path.is_relative_to(allowed) or path.suffix != suffix:
            raise HTTPException(409, "Published file outside the authorized evidence directory")
        if not path.is_file() or digest(path) != entry["sha256"]:
            raise HTTPException(409, "Published file checksum mismatch")
        return entry, path

    @api.get("/{identity}/publication")
    def publication_index(identity: str):
        manifest = publication(identity)
        if manifest is None:
            return dict(available=False, reason="No final figure/table publication for this plan")
        return dict(
            available=True,
            status=manifest["status"],
            analysis_sha256=manifest["analysis_sha256"],
            created_at=manifest["created_at"],
            note=manifest["note"],
            figures=[
                {k: e[k] for k in ["name", "title", "category", "sha256"]}
                for e in manifest["figures"]
            ],
            tables=[
                {k: e[k] for k in ["name", "title", "note", "sha256"]}
                for e in manifest["tables"]
            ],
        )

    @api.get("/{identity}/publication/figures/{name}")
    def publication_figure(identity: str, name: str):
        _, path = published_file(identity, "figures", name, ".png")
        return FileResponse(path, media_type="image/png")

    @api.get("/{identity}/publication/tables/{name}")
    def publication_table(identity: str, name: str):
        entry, path = published_file(identity, "tables", name, ".csv")
        with path.open(newline="", encoding="utf-8") as stream:
            lines = list(csv.reader(stream))
        if not lines:
            raise HTTPException(409, "Empty published table")
        return dict(name=name, title=entry["title"], note=entry["note"], header=lines[0],
                    rows=lines[1:], sha256=entry["sha256"])

    return api
