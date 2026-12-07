"""Read-only application metadata for the Phase 10 shell (status, overview, library, claims).

Never initializes CUDA, never starts or recovers workers and never writes evidence. Listings
are bounded pages built from top-level run directories; per-run summaries are cached by
modification time so large evidence collections are not reparsed on every request.
"""

import hashlib
import json
import os
import platform
import re
import threading
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query, Request

from wave_twin import __version__
from wave_twin.environment import package_versions
from wave_twin.paths import PROJECT_ROOT

DATA = PROJECT_ROOT / "data"
CLAIMS = PROJECT_ROOT / "docs/phase9/CLAIMS_REGISTER.md"
KERNELS = PROJECT_ROOT / "docs/phase9/kernels-20261207T110333Z/results.json"
KERNEL_ATTEMPTS = {
    "a001": PROJECT_ROOT / "docs/phase9/kernel-execution.json",
    "a002": PROJECT_ROOT / "docs/phase9/kernel-execution-a002.json",
}
PUBLICATION = PROJECT_ROOT / "docs/phase9/publication/p9-final-v2.json"
LIMITS = {
    "point_link_receivers_max": 64,
    "point_link_vehicles_max": 16,
    "receiver_cap_meaning": "Application contract cap, not a measured GPU hardware maximum",
    "coverage_transmitter_cells_max": 2_000_000,
    "coverage_total_samples_max": 4_000_000,
    "grazing_guard": "cos(incidence) >= 0.2; outside it the frame falls back to FULL",
    "matching_gate_m": 0.001,
    "auto_backend": "Unavailable: Phase 9 established no validated CPU/GPU crossover rule",
}
KINDS = {
    "dynamic": ("dynamic-runs", "run.json"),
    "research": ("research-runs", "run.json"),
    "coverage": ("coverage-runs", "run.json"),
    "static": ("runs", "job.json"),
}
SCENE_LABELS = {
    "bengaluru-indiranagar-300": "B1",
    "bengaluru-indiranagar-1200": "B2",
    "bengaluru-indiranagar-b2": "B2 (initial import)",
}
_cache: dict[tuple[str, int], dict] = {}
_lock = threading.Lock()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _summary(kind: str, path: Path) -> dict:
    """Small, display-oriented summary of one stored run (cached by mtime)."""
    stat = path.stat()
    key = (str(path), stat.st_mtime_ns)
    with _lock:
        if key in _cache:
            return _cache[key]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        value = dict(id=path.parent.name, kind=kind, state="unreadable", error=str(exc)[:200])
    else:
        scenario = data.get("scenario") or {}
        config = data.get("config") or {}
        method = data.get("method") or {}
        execution = data.get("execution") or {}
        frames = data.get("frames")
        value = dict(
            id=data.get("id", path.parent.name),
            kind=kind,
            state=data.get("state"),
            stage=data.get("stage"),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at"),
            name=scenario.get("name") or config.get("name") or data.get("scene_id"),
            scenario_id=scenario.get("id"),
            scene_id=scenario.get("scene_id") or config.get("scene_id") or data.get("scene_id"),
            method=method.get("id"),
            backend=execution.get("backend"),
            frames=len(frames) if isinstance(frames, list) else None,
            expected_frames=data.get("expected_frames"),
            receivers=len(scenario.get("receivers") or []) or None,
            source_kind=config.get("source_kind"),
            error=(data.get("error") or None) and str(data.get("error"))[:300],
            scenario_sha256=data.get("scenario_sha256"),
            method_sha256=data.get("method_sha256"),
            worker_wall_s=(data.get("timings_s") or {}).get("worker_wall_total"),
        )
        value["scene_label"] = SCENE_LABELS.get(value["scene_id"] or "")
    with _lock:
        if len(_cache) > 4096:
            _cache.clear()
        _cache[key] = value
    return value


def parse_claims(text: str) -> list[dict]:
    """Rows of the claims table in docs/phase9/CLAIMS_REGISTER.md, verbatim cell text."""
    rows = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 4 and re.fullmatch(r"C\d+", cells[0]):
            rows.append(dict(id=cells[0], claim=cells[1], status=cells[2], evidence=cells[3]))
    return rows


def router(managers: dict | None = None):
    api = APIRouter(prefix="/api/app", tags=["application"])
    managers = managers or {}

    @api.get("/status")
    def status(request: Request):
        read_only = bool(getattr(request.app.state, "read_only", False))
        active = {}
        for name, manager in managers.items():
            try:
                runs = manager.recent(30) if name == "static" else manager.recent(30, 0)[0]
            except (OSError, ValueError):
                active[name] = None
                continue
            active[name] = [
                dict(id=r.id, state=r.state, stage=getattr(r, "stage", None))
                for r in runs
                if r.state in ("pending", "queued", "running", "paused", "initializing")
            ]
        return dict(
            application="WAVE TWIN",
            version=__version__,
            mode="read-only" if read_only else "simulation",
            mode_detail=(
                "GET-only evidence server: recordings, maps and results can be inspected; "
                "jobs, scenario saving and comparisons that need POST are disabled."
                if read_only
                else "Normal local API: scientific jobs run in leased worker processes."
            ),
            active_runs=active,
            gpu_initialized_in_api=False,
            limits=LIMITS,
        )

    @api.get("/overview")
    def overview():
        counts = {}
        for kind, (folder, name) in KINDS.items():
            root = DATA / folder
            counts[kind] = (
                sum(1 for e in os.scandir(root) if e.is_dir() and (Path(e.path) / name).is_file())
                if root.is_dir()
                else 0
            )
        publication = None
        if PUBLICATION.is_file():
            manifest = json.loads(PUBLICATION.read_text(encoding="utf-8"))
            publication = dict(
                plan_id=manifest["plan_id"],
                analysis_sha256=manifest["analysis_sha256"],
                created_at=manifest["created_at"],
                figures=len(manifest["figures"]),
                tables=len(manifest["tables"]),
                manifest_sha256=sha256(PUBLICATION),
            )
        packages = {k: v for k, v in package_versions().items() if v}
        return dict(
            counts=counts,
            publication=publication,
            environment=dict(
                python=platform.python_version(),
                platform=platform.platform(terse=True),
                processor=platform.processor() or None,
                packages=packages,
            ),
            limits=LIMITS,
        )

    @api.get("/claims")
    def claims():
        if not CLAIMS.is_file():
            raise HTTPException(404, "Claims register not found")
        text = CLAIMS.read_text(encoding="utf-8")
        rows = parse_claims(text)
        if not rows:
            raise HTTPException(409, "Claims register has no parsable claim rows")
        return dict(source="docs/phase9/CLAIMS_REGISTER.md", sha256=sha256(CLAIMS), claims=rows)

    @api.get("/kernels")
    def kernels():
        attempts = []
        for attempt, path in KERNEL_ATTEMPTS.items():
            if path.is_file():
                record = json.loads(path.read_text(encoding="utf-8"))
                attempts.append(dict(attempt=attempt, exit_code=record.get("exit_code"),
                                     process_wall_s=record.get("process_wall_s"),
                                     configuration_sha256=record.get("configuration_sha256")))
        if not KERNELS.is_file():
            return dict(available=False, reason="Phase 9 kernel benchmark results not found",
                        attempts=attempts)
        data = json.loads(KERNELS.read_text(encoding="utf-8"))
        rows = []
        for r in data["rows"]:
            samples = sorted(r["samples"], key=lambda s: s["cuda_wall_s"])
            cpu = sorted(s["optimized_cpu_s"] for s in r["samples"])
            cuda_median = samples[len(samples) // 2]["cuda_wall_s"]
            cpu_median = cpu[len(cpu) // 2]
            rows.append(dict(
                scene=r["scene"], triangles=r["triangles"], segments=r["segments"],
                pairs=r["pairs"], block=r["block"], grid=r["grid"], dtype=r["dtype"],
                repetitions=len(r["samples"]), warmups=r["warmups"],
                cuda_call_median_s=cuda_median, optimized_cpu_median_s=cpu_median,
                ratio=(cpu_median / cuda_median) if r["pairs"] else None,
                ratio_unavailable_reason=None if r["pairs"] else "No custom work (zero segments)",
                categorical_mismatches=r["categorical_mismatches"],
                geometry_bytes=r["geometry_bytes"], pool_bytes=r["pool_bytes"],
            ))
        return dict(
            available=True, source="docs/phase9/kernels-20261207T110333Z/results.json",
            sha256=sha256(KERNELS), status=data["status"], device=data["device"],
            cuda_runtime=data["runtime"], driver=data["driver"],
            initialization_s=data["initialization_s"], fixture_note=data["source"], rows=rows,
            attempts=attempts,
            note=("Median CUDA call wall time (including transfers) against optimized CPU for "
                  "unchanged float64 segment/triangle predicates. Operation-level only; not "
                  "frame or application speedup. One-time context/NVRTC costs excluded from rows."),
        )

    @api.get("/auxiliary")
    def auxiliary():
        """Phase 9 auxiliary studies (separate plan formats); counts from their progress files."""
        studies = []
        for identity, plan_name, role, note in (
            ("p9-hold-v1", "hold-plan.json", "auxiliary-hold4",
             "HOLD-4 channel-only baseline; no geometry; separate from point-link inference"),
            ("p9-coverage-v1", "coverage-plan.json", "auxiliary-coverage",
             "Native RadioMapSolver capability study; not incremental, not custom CUDA"),
        ):
            folder = DATA / "experiments" / identity
            progress_path = folder / "progress.json"
            if not progress_path.is_file():
                studies.append(dict(id=identity, role=role, note=note, available=False))
                continue
            progress = json.loads(progress_path.read_text(encoding="utf-8"))
            runs = progress.get("runs", [])
            studies.append(dict(
                id=identity, role=role, note=note, available=True, state=progress.get("state"),
                runs=len(runs), succeeded=sum(r.get("exit_code") == 0 for r in runs),
                plan_sha256=sha256(folder / plan_name) if (folder / plan_name).is_file() else None,
                process_wall_s=[r.get("process_wall_s") for r in runs],
                run_ids=[r.get("id") for r in runs],
            ))
        return dict(studies=studies, kernel=kernels().get("attempts"))

    @api.get("/library")
    def library(
        kind: str = Query("research", pattern="^(dynamic|research|coverage|static)$"),
        offset: int = Query(0, ge=0, le=100000),
        limit: int = Query(25, ge=1, le=50),
        q: str = Query("", max_length=80),
        state: str = Query("", max_length=20),
    ):
        folder, name = KINDS[kind]
        root = DATA / folder
        if not root.is_dir():
            return dict(kind=kind, total=0, offset=offset, items=[])
        files = sorted(
            (Path(e.path) / name for e in os.scandir(root) if e.is_dir()),
            key=lambda p: p.stat().st_mtime if p.is_file() else 0,
            reverse=True,
        )
        files = [p for p in files if p.is_file()]
        needle = q.strip().lower()
        if needle or state:
            items = [_summary(kind, p) for p in files]
            items = [
                i for i in items
                if (not state or i.get("state") == state)
                and (not needle or needle in " ".join(str(v) for v in i.values() if v).lower())
            ]
            total, page = len(items), items[offset : offset + limit]
        else:
            total, page = len(files), [_summary(kind, p) for p in files[offset : offset + limit]]
        return dict(kind=kind, total=total, offset=offset, limit=limit, items=page)

    @api.get("/comparison-groups")
    def comparison_groups(
        offset: int = Query(0, ge=0, le=100000),
        limit: int = Query(20, ge=1, le=50),
        q: str = Query("", max_length=80),
    ):
        """Research recordings grouped by identical scenario hash (bounded pages).

        Pairing compatibility stays with the comparison endpoint; a shared scenario hash is the
        necessary precondition shown here, not a claim that every pair is comparable.
        """
        root = DATA / "research-runs"
        if not root.is_dir():
            return dict(total=0, offset=offset, limit=limit, groups=[], singletons=0)
        groups: dict[str, list[dict]] = {}
        for entry in os.scandir(root):
            path = Path(entry.path) / "run.json"
            if entry.is_dir() and path.is_file():
                item = _summary("research", path)
                if item.get("scenario_sha256"):
                    groups.setdefault(item["scenario_sha256"], []).append(item)
        needle = q.strip().lower()
        rows = []
        for digest_value, runs in groups.items():
            if len(runs) < 2:
                continue
            runs.sort(key=lambda r: (r.get("method") != "FULL", r.get("created_at") or ""))
            text = " ".join(str(v) for r in runs for v in r.values() if v).lower()
            if needle and needle not in text:
                continue
            rows.append(dict(
                scenario_sha256=digest_value,
                name=runs[0].get("name"),
                scenario_id=runs[0].get("scenario_id"),
                scene_id=runs[0].get("scene_id"),
                scene_label=runs[0].get("scene_label"),
                methods=sorted({r.get("method") or "?" for r in runs}),
                has_full=any(r.get("method") == "FULL" and r.get("state") == "completed"
                             for r in runs),
                latest=max(r.get("created_at") or "" for r in runs),
                runs=runs,
            ))
        rows.sort(key=lambda g: g["latest"], reverse=True)
        return dict(
            total=len(rows), offset=offset, limit=limit, groups=rows[offset : offset + limit],
            singletons=sum(len(r) < 2 for r in groups.values()),
        )

    return api
