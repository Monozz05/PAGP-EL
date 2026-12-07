# WAVE TWIN
Local urban wireless digital twin and GPU ray-tracing research platform.

**Current milestone: Phase 10 (completed): integrated application.** One local application with ten workspaces:
- Overview
- Scene Studio
- Simulation Lab
- Coverage Analysis
- Method Comparison
- Experiments
- Results & Analytics
- GPU Profiler
- Project Library
- Settings

It also has eleven guided demonstrations, deep links and read-only, offline and immersive modes. All of them use recorded evidence. See the [Phase 10 report](docs/phase10/REPORT.md), [application guide](docs/phase10/APPLICATION_GUIDE.md) and [demonstration guide](docs/phase10/DEMONSTRATION_GUIDE.md).

The scientific results are those of the frozen Phase 9 evaluation ([report](docs/phase9/REPORT.md)), which Phase 10 did not change. No physical-world calibration or novelty is claimed. Phase 11 (paper and publication) is not authorized.

## Run the application

From this folder, in Windows PowerShell:

```powershell
.\scripts\launch.ps1                   # evidence mode: GET-only server 8017 + UI http://127.0.0.1:4173
.\scripts\launch.ps1 -Mode Simulation  # normal API 8010 + dev UI 5174 (jobs in leased GPU workers)
.\scripts\launch.ps1 -Status
.\scripts\launch.ps1 -Stop             # stops only verified processes the launcher started
```

The launcher never changes the execution policy and never stops other programs. Details and manual equivalents: [application guide](docs/phase10/APPLICATION_GUIDE.md).

## Run locally (manual)

From this folder, use two PowerShell terminals:

```powershell
.\.venv\Scripts\python.exe -m wave_twin serve
```

```powershell
npm.cmd run dev
```

Open http://127.0.0.1:5174. The API is at http://127.0.0.1:8010. These ports avoid the earlier project's existing services. Dynamic Lab opens a recorded multi-entity scenario when available. Use **Scenario** to configure motion, **Compute scenario** to run every timestamp, **Entities** to inspect/follow vehicles and receivers, and **Recordings** to reopen complete or partial runs. Playback controls operate on stored frames; they never invoke Sionna. **Static workspace** opens `/?workspace=static`; **Checks** opens the separate Phase 0 fixture.

Computation pause/cancel takes effect between frames. A native trace already executing finishes before cooperative control is acknowledged. Exact playback keeps poses and paths aligned. Optional smooth visual motion is labeled and hides computed paths; pausing returns to exact recorded state.

Core operation needs no internet, imagery, token or paid API after dependencies and the included dataset are installed. The browser may use integrated graphics even when Sionna uses NVIDIA CUDA; see **Display** for the actual adapter.

## Environment and verification

```powershell
.\.venv\Scripts\python.exe -m wave_twin doctor
.\.venv\Scripts\python.exe -m wave_twin compatibility
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check src tests
npm.cmd run typecheck
npm.cmd run lint
npm.cmd test
npm.cmd run build
npm.cmd run test:browser
```

GPU work runs in a separate process under the project's GPU lease. The API never initializes CUDA. Browser tests use installed Chrome and temporary local servers; the performance test executes real GPU jobs and cancellation. CPU-only supervisor fixtures use temporary test storage. Scientific results are never mocked.

```powershell
# Rebuild deterministically from the included cached OSM source:
.\.venv\Scripts\python.exe -m wave_twin import-scene
# Choose fresh output filenames: existing scientific evidence is not overwritten.
.\.venv\Scripts\python.exe -m wave_twin validate-static --output .runtime\controlled-check-new.json
.\.venv\Scripts\python.exe -m wave_twin solve --run-id my-static-run --output .runtime\my-static-run.json
.\.venv\Scripts\python.exe -m wave_twin register-result .runtime\my-static-run.json
# Software checks with logs in a new timestamped directory:
.\.venv\Scripts\python.exe scripts\verify.py
# List the eight short deterministic demonstrations:
.\.venv\Scripts\python.exe -m wave_twin scenarios
# Fresh run ID; writes a recording under data/dynamic-runs:
.\.venv\Scripts\python.exe -m wave_twin dynamic --scenario urban-multiple --run-id my-dynamic-run
# A scenario JSON file is also accepted by --scenario.
# Actual controlled and urban CUDA validation, saved under docs/phase2:
.\.venv\Scripts\python.exe scripts\phase2_validate.py
```

For custom CLI settings, copy the `defaults` object from the scene JSON into a configuration file and pass `--config path.json`. API documentation is at http://127.0.0.1:8010/docs.

See the [Phase 2 report](docs/phase2/REPORT.md), [dynamic implementation conventions](docs/phase2/IMPLEMENTATION.md), [Phase 2 screenshots](docs/phase2/screenshots), preserved [Phase 1 report](docs/phase1/REPORT.md) and [geometry provenance](docs/phase1/GEOMETRY.md). Heights, road widths and materials are modeled assumptions; numerical validation does not establish physical-world accuracy.

To regenerate contracts:

```powershell
.\.venv\Scripts\python.exe -m wave_twin export-contracts
npm.cmd run contracts
```

See [environment and compatibility evidence](docs/ENVIRONMENT.md) for pinned setup/reproduction instructions, actual test results and remaining warnings.

## Project documents

- [Project specification](docs/PROJECT_SPECIFICATION.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Research methodology](docs/RESEARCH_METHODOLOGY.md)
- [Data contracts](docs/DATA_CONTRACTS.md)
- [Experimental framework](docs/EXPERIMENTS.md)
- [Development roadmap](docs/DEVELOPMENT_ROADMAP.md)
- [Permanent development rules](AGENTS.md)

The prior docs/rebuild reports are historical records of the empty folder. The new specifications above supersede their dependency on an earlier project. No Git/GitHub workflow is used.

# Research workspace

Implemented: independently validated NumPy LOS/single-reflection physics, conservative REFIT,
approximate DISTANCE, FULL refresh, topology inspection and paired recording comparisons.
See [Phase 3 report](docs/phase3/REPORT.md), [physics](docs/phase3/ELECTROMAGNETICS.md)
and [measured pilots](docs/phase3/MEASUREMENTS.md) remain historical evidence. Phase 4 adds DISCOVER; see its report for exact reproduction commands.

Start the API with `.venv\Scripts\python.exe -m wave_twin serve --port 8010`.
In a second PowerShell terminal run `npm.cmd run dev -- --port 5174 --strictPort`.
Open `http://127.0.0.1:5174/?workspace=research`. The existing dynamic and static workspaces remain available.


## Adaptive research reproduction

```powershell
.\.venv\Scripts\python.exe -m wave_twin research --scenario p5-urban-multi --method ADAPT --candidate-budget 6 --refresh-interval 0 --policy docs/phase5/FROZEN_POLICY.json --run-id my-adapt-fresh-run
.\.venv\Scripts\python.exe scripts/phase5_validate.py
.\.venv\Scripts\python.exe scripts/phase5_auxiliary.py
```

Use a fresh run ID. The full pilot creates a new timestamped frozen plan and independent workers; it does not overwrite previous evidence. HOLD-4 is a separate channel-only research baseline in the auxiliary script; stale geometry is never displayed. Stop before Phase 6 unless separately authorized.


## Custom CUDA research execution

```powershell
.\.venv\Scripts\python.exe -m wave_twin research --scenario p5-urban-multi --method ADAPT --candidate-budget 6 --refresh-interval 0 --backend CUDA --run-id my-fresh-cuda-run
# --backend CPU uses vectorized visibility; REFERENCE retains the scalar CPU reference.
# CUDA is strict by default; --allow-cpu-fallback explicitly permits recorded safe fallback.
.\.venv\Scripts\python.exe scripts/phase6_kernels.py
.\.venv\Scripts\python.exe scripts/phase6_pipeline.py
```

Use a fresh run ID. The GPU Profiler reads completed local benchmark summaries; it does not run experiments automatically. Full reproduction and limits are in docs/phase6/REPORT.md.


## Phase 7: Coverage Analysis

Open `http://127.0.0.1:5174/?workspace=coverage` after starting the API and frontend in separate terminals:

```powershell
.\.venv\Scripts\python.exe -m wave_twin serve
npm.cmd run dev
```

Select a saved native radio map or explicitly generate one. Inspect raw cells, change display range/opacity, compare compatible maps and export NPZ, CSV, numerical PNG and metadata. Recorded snapshots remain locked to their authoritative source state. See [Phase 7 report](docs/phase7/REPORT.md).

Independent CLI (stop the API supervisor first, or use a separate recording root):

```powershell
.\.venv\Scripts\python.exe -m wave_twin coverage --config docs/phase7/urban-preview.json --run-id my-new-coverage
```

Always use a fresh run identity. Native coverage is noncoherent cell-average power with an ideal receiver, not incremental point-link acceleration or physical-world calibration.

## Phase 9 scientific evaluation (completed)

Results are in `/?workspace=results`. Open `/?workspace=experiments` for frozen plans, execution progress, individual configurations, verified analysis snapshots, exact-realization timing charts and filtered numerical CSV exports. Opening this workspace does not launch simulations. Partial snapshots are explicitly labeled interim.

The completed 418-trial matrix (418/418) and the separate HOLD-4, native-coverage and kernel studies are documented in the [Phase 9 report](docs/phase9/REPORT.md) and [status](docs/phase9/STATUS.md). [Reproduction instructions](docs/phase9/REPRODUCIBILITY.md) describe how to reproduce them. The p9-final-v2 analysis, tables, figures and publication manifest are immutable. Do not modify frozen scientific source. Evaluation and plotting dependencies are pinned in the existing Windows lockfile and declared in the `research` extra; no installed packages were upgraded.
