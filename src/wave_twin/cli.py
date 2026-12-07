import argparse
import json
import subprocess
import sys
from pathlib import Path

from wave_twin.environment import doctor
from wave_twin.paths import COMPATIBILITY_REPORT, PROJECT_ROOT


def main():
    parser = argparse.ArgumentParser(prog="wave-twin")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor", help="Read environment metadata without initializing CUDA")
    serve = sub.add_parser("serve", help="Start local API")
    serve.add_argument("--port", type=int, default=8010)
    probe = sub.add_parser("compatibility", help="Run small, explicitly labeled GPU test fixtures")
    probe.add_argument("--output", type=Path, default=COMPATIBILITY_REPORT)
    probe.add_argument("--timeout", type=int, default=240)
    sub.add_parser("export-contracts", help="Export JSON schemas; no GPU initialization")
    importer = sub.add_parser("import-scene", help="Build a canonical scene from cached OSM")
    importer.add_argument(
        "--region", default="indiranagar", choices=["indiranagar", "indiranagar-b2"]
    )
    for command in ("solve", "validate-static"):
        static = sub.add_parser(command, help="Run a leased static GPU worker")
        static.add_argument("--output", type=Path, required=True)
        static.add_argument("--timeout", type=int, default=180)
        if command == "solve":
            static.add_argument("--scene", default="bengaluru-indiranagar-300")
            static.add_argument("--config", type=Path)
            static.add_argument("--run-id", default="static-cli")
    register = sub.add_parser(
        "register-result", help="Register a completed CLI result in the local library"
    )
    register.add_argument("path", type=Path)
    dynamic = sub.add_parser(
        "dynamic", help="Run a saved/default scenario in a persistent leased worker"
    )
    dynamic.add_argument("--scenario", required=True, help="Built-in ID or scenario JSON path")
    dynamic.add_argument("--run-id", required=True)
    dynamic.add_argument("--root", type=Path, default=PROJECT_ROOT / "data" / "dynamic-runs")
    dynamic.add_argument("--timeout", type=int, default=1200)
    sub.add_parser("scenarios", help="List deterministic demonstration scenarios")
    research = sub.add_parser("research", help="Run a leased full or incremental research method")
    research.add_argument("--scenario", required=True)
    research.add_argument("--run-id", required=True)
    research.add_argument(
        "--search-mode", choices=["exhaustive", "filtered", "bounded"], default="filtered"
    )
    research.add_argument("--backend", choices=["REFERENCE", "CPU", "CUDA"], default=None)
    research.add_argument("--allow-cpu-fallback", action="store_true")
    research.add_argument("--candidate-budget", type=int, default=None)
    research.add_argument(
        "--policy", type=Path, help="ADAPT/ROUND_ROBIN risk policy JSON or frozen policy envelope"
    )
    research.add_argument(
        "--method",
        choices=["FULL", "DISTANCE", "REFIT", "DISCOVER", "ADAPT", "ROUND_ROBIN"],
        default="REFIT",
    )
    research.add_argument(
        "--refresh-interval",
        type=int,
        default=None,
        help="Frames; 0 disables periodic refresh. Default: scheduled methods 0, others 8",
    )
    research.add_argument("--refresh-on-invalidation", action="store_true")
    research.add_argument("--root", type=Path, default=PROJECT_ROOT / "data" / "research-runs")
    research.add_argument("--timeout", type=int, default=1200)
    compare = sub.add_parser(
        "compare", help="Compare one frame of compatible completed or partial recordings"
    )
    compare.add_argument("--reference", required=True)
    compare.add_argument("--method-run", required=True)
    compare.add_argument("--frame", type=int, required=True)
    compare.add_argument(
        "--reference-kind", choices=["FULL", "REFIT", "DISCOVER", "ROUND_ROBIN"], default="FULL"
    )
    compare.add_argument("--root", type=Path, default=PROJECT_ROOT / "data" / "research-runs")
    compare.add_argument("--output", type=Path)
    coverage = sub.add_parser(
        "coverage", help="Compute a native Sionna radio map in a leased worker"
    )
    coverage.add_argument("--config", type=Path, required=True)
    coverage.add_argument("--run-id", required=True)
    coverage.add_argument("--root", type=Path, default=PROJECT_ROOT / "data" / "coverage-runs")
    args = parser.parse_args()
    if args.command == "coverage":
        from wave_twin import coverage_storage
        from wave_twin.coverage_contracts import CoverageConfig

        config = CoverageConfig.model_validate_json(args.config.read_text(encoding="utf-8"))
        from filelock import FileLock

        args.root.mkdir(parents=True, exist_ok=True)
        with FileLock(args.root / ".supervisor.lock", timeout=0):
            coverage_storage.create_run(args.run_id, config, args.root)
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "wave_twin.coverage_worker",
                    "--run-id",
                    args.run_id,
                    "--root",
                    str(args.root),
                ],
                cwd=PROJECT_ROOT,
                timeout=1200,
            )
        raise SystemExit(result.returncode)
    if args.command == "compare":
        from wave_twin.comparison import add_birth_metrics, compare_frames
        from wave_twin.research_storage import read_frame, read_run

        result = compare_frames(
            read_frame(args.reference, args.frame, args.root),
            read_frame(args.method_run, args.frame, args.root),
            read_run(args.reference, args.root),
            read_run(args.method_run, args.root),
            reference_kind=args.reference_kind,
        )
        result = add_birth_metrics(
            result,
            read_frame(args.reference, args.frame, args.root),
            read_frame(args.method_run, args.frame, args.root),
            read_frame(args.reference, args.frame - 1, args.root) if args.frame else None,
        )
        serialized = result.model_dump_json(indent=2)
        if args.output:
            with args.output.open("x", encoding="utf-8") as target:
                target.write(serialized + "\n")
        else:
            print(serialized)
    elif args.command == "research":
        from wave_twin.adaptive_contracts import RiskPolicy
        from wave_twin.adaptive_scenarios import presets as adaptive_presets
        from wave_twin.discovery_scenarios import presets as discovery_presets
        from wave_twin.dynamic_contracts import Scenario
        from wave_twin.dynamic_scenes import dynamic_scene
        from wave_twin.motion import validate_scenario
        from wave_twin.research_contracts import (
            DiscoverConfig,
            MethodConfig,
            ResearchRequest,
            SchedulerConfig,
        )
        from wave_twin.research_scenarios import presets
        from wave_twin.research_storage import create_run, read_run, save_run

        selected = next(
            (
                s
                for s in [*presets(), *discovery_presets(), *adaptive_presets()]
                if s.id == args.scenario
            ),
            None,
        )
        if selected is None:
            selected = Scenario.model_validate_json(Path(args.scenario).read_text("utf-8"))
        validate_scenario(dynamic_scene(selected.scene_id), selected)
        scheduled = args.method in ("ADAPT", "ROUND_ROBIN")
        refresh = (
            args.refresh_interval if args.refresh_interval is not None else (0 if scheduled else 8)
        )
        budget = (
            args.candidate_budget
            if args.candidate_budget is not None
            else (24 if scheduled else 64)
        )
        if args.timeout <= 0 or not 0 <= refresh <= 240:
            parser.error("Positive timeout and refresh interval in [0,240] required")
        if args.policy and not scheduled:
            parser.error("--policy applies only to ADAPT or ROUND_ROBIN")
        method_type = (
            SchedulerConfig
            if scheduled
            else DiscoverConfig
            if args.method == "DISCOVER"
            else MethodConfig
        )
        extra = (
            {"search_mode": args.search_mode, "candidate_budget": budget}
            if args.method == "DISCOVER"
            else {}
        )
        if scheduled:
            policy = RiskPolicy()
            if args.policy:
                raw = json.loads(args.policy.read_text(encoding="utf-8"))
                policy = RiskPolicy.model_validate(raw.get("policy", raw))
            extra = {"search_mode": "bounded", "candidate_budget": budget, "policy": policy}
        from wave_twin.gpu.contracts import ExecutionConfig

        request = ResearchRequest(
            execution=ExecutionConfig(backend=args.backend, strict=not args.allow_cpu_fallback)
            if args.backend
            else None,
            scenario=selected,
            method=method_type(
                **extra,
                id=args.method,
                refresh_interval=refresh or None,
                refresh_on_invalidation=args.refresh_on_invalidation,
            ),
        )
        create_run(args.run_id, request, args.root)
        try:
            return subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "wave_twin.research_worker",
                    "--root",
                    str(args.root.resolve()),
                    "--run-id",
                    args.run_id,
                ],
                cwd=PROJECT_ROOT,
                timeout=args.timeout,
                check=False,
            ).returncode
        except subprocess.TimeoutExpired:
            run = read_run(args.run_id, args.root)
            run.state, run.stage, run.error = (
                "failed",
                "CLI timeout",
                "Worker terminated; committed prefix retained",
            )
            save_run(run, args.root)
            return 3
    elif args.command == "scenarios":
        from wave_twin.dynamic_storage import scenarios

        print(
            json.dumps(
                [{"id": s.id, "name": s.name, "frames": s.clock.frame_count} for s in scenarios()],
                indent=2,
            )
        )
    elif args.command == "dynamic":
        from wave_twin.dynamic_contracts import Scenario
        from wave_twin.dynamic_scenes import dynamic_scene
        from wave_twin.dynamic_storage import create_run, read_run, save_run, scenarios
        from wave_twin.motion import validate_scenario

        selected = next((s for s in scenarios() if s.id == args.scenario), None)
        if selected is None:
            selected = Scenario.model_validate_json(Path(args.scenario).read_text("utf-8"))
        validate_scenario(dynamic_scene(selected.scene_id), selected)
        if args.timeout <= 0:
            parser.error("timeout must be positive")
        create_run(args.run_id, selected, args.root)
        try:
            return subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "wave_twin.dynamic_worker",
                    "--root",
                    str(args.root.resolve()),
                    "--run-id",
                    args.run_id,
                ],
                cwd=PROJECT_ROOT,
                timeout=args.timeout,
                check=False,
            ).returncode
        except subprocess.TimeoutExpired:
            run = read_run(args.run_id, args.root)
            run.state, run.stage, run.error = (
                "failed",
                "CLI timeout",
                "Worker terminated; partial committed frames remain available",
            )
            save_run(run, args.root)
            return 3
    elif args.command == "doctor":
        print(json.dumps(doctor(), indent=2))
    elif args.command == "serve":
        import uvicorn

        uvicorn.run("wave_twin.api:app", host="127.0.0.1", port=args.port)
    elif args.command == "export-contracts":
        from wave_twin.schema_export import export

        export(PROJECT_ROOT / "contracts")
    elif args.command == "import-scene":
        from wave_twin.scene_import import save_scene

        scene, path = save_scene(args.region)
        print(
            json.dumps(
                {
                    "path": str(path),
                    "sha256": scene.scene_sha256,
                    "statistics": scene.statistics.model_dump(),
                },
                indent=2,
            )
        )
    elif args.command == "register-result":
        from wave_twin.jobs import import_result

        print(import_result(args.path))
    elif args.command in ("solve", "validate-static"):
        if args.timeout < 1:
            parser.error("timeout must be positive")
        command = [
            sys.executable,
            "-m",
            "wave_twin.static_worker",
            "--output",
            str(args.output.resolve()),
        ]
        if args.command == "validate-static":
            command.append("--validate")
        else:
            command.extend(["--scene", args.scene, "--run-id", args.run_id])
            if args.config:
                command.extend(["--config", str(args.config.resolve())])
        try:
            return subprocess.run(
                command, cwd=PROJECT_ROOT, timeout=args.timeout, check=False
            ).returncode
        except subprocess.TimeoutExpired:
            print(
                "Static worker timed out and was terminated; no result is implied.", file=sys.stderr
            )
            return 3
    else:
        if args.timeout < 1:
            parser.error("timeout must be positive")
        output = args.output.resolve()
        # Fresh evidence is never silently overwritten; runtime latest is a separate snapshot.
        if output != COMPATIBILITY_REPORT and output.exists():
            parser.error("Evidence file already exists; choose a new output path")
        try:
            result = subprocess.run(
                [sys.executable, "-m", "wave_twin.worker", "--output", str(output)],
                cwd=PROJECT_ROOT,
                timeout=args.timeout,
                check=False,
            )
            return result.returncode
        except subprocess.TimeoutExpired:
            print(
                "Compatibility worker timed out and was terminated; no result is implied.",
                file=sys.stderr,
            )
            return 3
    return 0
