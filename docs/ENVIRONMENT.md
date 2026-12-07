# Environment and verification
Measured 2026-12-06 (Asia/Calcutta). Raw artifacts retain UTC timestamps.

## Readiness

**The native Windows static and dynamic urban applications are operational.** Phase 2 extends the same installed Sionna CUDA environment with persistent full-recomputation recordings and replay. No dependency upgrade or additional package was needed. Earlier observations below are retained historically; see the current [Phase 2 evidence](phase2/REPORT.md). Numerical checks do not establish physical-world accuracy.

| Component | Verified observation |
|---|---|
| OS / shell | Windows 11 build 10.0.26200; PowerShell 5.1.26100.9818 |
| CPU | AMD Ryzen 7 5800H, 8 cores / 16 logical processors |
| OS-reported physical memory | 14,877,265,920 bytes (about 13.86 GiB) |
| NVIDIA GPU | GeForce RTX 3060 Laptop GPU, 6144 MiB VRAM |
| NVIDIA driver | 621.14; reported CUDA driver capability 13.5 |
| Python | 3.12.10, project-local .venv; global packages unchanged |
| NumPy / Pydantic | 2.3.5 / 2.12.5 |
| Shapely | 2.1.2 Windows wheel added in Phase 1 for constrained polygon triangulation; existing runtime pins retained |
| FastAPI / uvicorn / filelock | 0.165.2 / 0.55.0 / 3.20.0 |
| Sionna RT / Mitsuba / Dr.Jit | 2.2.1 / 3.9.1 / 1.5.0 |
| CuPy | cupy-cuda12x 14.2.0, actual device execution passed |
| CUDA components | cuda-toolkit metapackage 12.9.2.0; runtime 12.9.79; NVRTC 12.9.86 |
| CUDA runtime used by CuPy | 12.9 (runtimeGetVersion = 12090) |
| Node / npm | 24.19.0 / 11.17.0 |
| React / React DOM | 19.3.1 / 19.3.1 |
| Three.js / R3F / Drei | 0.187.0 / 9.8.2 / 10.7.9 |
| Vite / React plugin / TypeScript | 8.4.1 / 6.3.1 / 5.9.3 |
| Chrome tested | 158.0.8127.37, installed browser via Playwright 1.65.2 |
| Browser graphics actually selected | ANGLE / AMD Radeon integrated graphics / Direct3D11, WebGL2 |
| Browser maximum texture size | 16384 (capability, not a safe allocation budget) |
| Offline nvcc / MSVC cl / CMake | Not found on PATH; no offline compiler build verified |
| LLVM CPU solver | Initialization warning; CPU Sionna execution not verified |

Pinned direct dependencies are in pyproject.toml and frontend/package.json. package-lock.json records the complete frontend resolution. requirements-windows.lock.txt records installed Python versions, including transitive dependencies. pip check passed; npm installation reported zero audit vulnerabilities at installation time.

Only CUDA runtime/NVRTC components needed by the current probe were installed, not the complete CUDA math/toolchain stack. Do not infer that every CuPy operation, an offline nvcc build, or every Sionna feature is validated. CuPy supports installing CUDA components through PyPI; the smaller subset here is justified by the executed raw-kernel test. [CuPy installation guidance](https://docs.cupy.dev/en/stable/install.html). Sionna RT is installed separately from PHY/SYS. [Sionna installation guidance](https://nvlabs.github.io/sionna/installation.html).

## Preserved Phase 0 compatibility and test results

| Command / check | Actual outcome |
|---|---|
| .venv\Scripts\python.exe scripts/verify.py | Exit 0; all seven constituent checks exit 0 |
| python -m ruff check src tests | Passed |
| python -m pytest -q | 27 passed; one TestClient deprecation warning |
| python -m pip check | No broken requirements |
| npm run typecheck | Passed |
| npm run lint | Passed |
| npm test | 9 passed |
| npm run build | Passed; lazy-loaded 3D chunk retains a size warning |
| npm run test:browser | 4 passed, 0 skipped, 8.6 seconds for this run |
| wave-twin compatibility --output docs/initialization/gpu-compatibility-02.json | Exit 0; both GPU checks passed under the lease |

The verification script runs CPU/API/contract/lease checks, frontend checks and build, saves logs/exit codes, and uses project-local pytest scratch space. GPU compatibility is deliberately separate. Browser tests launch temporary local API/production-preview servers and installed Chrome; no browser binary download was required.

### Actual numerical evidence

- CUDA C++ segment-length kernel compiled with NVRTC, 8192 float64 segments, seeded 91, including a zero-length segment. Maximum absolute NumPy discrepancy: **4.547473508864641e-13 m**, against rtol 1e-12 and atol 1e-10 m.
- Sionna variant: **cuda_ad_mono_polarized**. Deterministic PathSolver, isotropic aligned SISO antennas, 3.5 GHz, free-space LOS at 10/40/20 m. Delay, amplitude and complex-coefficient assertions passed. Maximum relative amplitude error: **8.621687590475183e-08**.
- Recorded 20 m link: delay **6.671281482795166e-08 s**; single-path gain **-69.34974327329827 dB**. These are genuine solver outputs from an explicitly artificial compatibility fixture.
- No reflection, obstruction, coverage, dynamic scene, geographic model or incremental algorithm was tested by that fixture. No GPU speedup was measured.

### Actual browser evidence

Production build at 1440 × 1000; installed Chrome on AMD integrated graphics. Controls, panel toggles, schema-validated API data, actual solver-link inspection, backend failure state and 760-pixel-wide layout passed. No page errors or external asset requests were observed in the primary check.

After settling, **zero new rendered frames during a 700 ms idle interval**. This verifies demand-rendering behavior in the empty workspace, not city FPS or CUDA contention. Screenshots were captured and visually inspected.

Final build output: application chunk 370.05 kB (112.33 kB gzip), lazy 3D chunk 935.95 kB (247.88 kB gzip), CSS 8.06 kB. These are build sizes, not page-load timings. Further splitting/optimization should be driven by real city workloads.

## Failures fixed and warnings retained

- Sandboxed registry sockets and Windows hardware queries were blocked; approved targeted operations completed them.
- One GPU dependency download timed out. Cached core dependencies installed first; the GPU retry used a longer timeout and completed.
- Initial ESLint flat-config error was fixed; final lint passed.
- Initial pytest temp access was denied. Final verifier uses project-local scratch space; cache writes are disabled. All tests now pass.
- First Sionna attempt failed during result serialization because scene.frequency is a Dr.Jit scalar, not a Python float. Explicit NumPy scalar extraction fixed it. The failed evidence is retained as gpu-compatibility-01.json; the corrected run is -02.json.
- CuPy emits a missing CUDA_PATH warning although runtime/NVRTC discovery and execution pass. No system toolkit is configured.
- Dr.Jit emits an LLVM initialization warning; the tested CUDA variant succeeds. LLVM CPU execution remains unverified.
- Starlette warns that its httpx TestClient integration is deprecated in favor of httpx2. The pinned tests currently pass; no speculative dependency upgrade was made.
- The renderer chunk exceeds Vite's 500 kB advisory threshold. The application shell now loads separately; no load-time or urban-FPS claim is made.

## Reproduce on this machine

The environment already exists. Start with README.md. For a new isolated environment on Windows x64 with Python 3.12 and a compatible NVIDIA driver:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -e '.[dev,gpu]' -c requirements-windows.lock.txt
npm.cmd ci
.\.venv\Scripts\python.exe -m wave_twin export-contracts
npm.cmd run contracts
.\.venv\Scripts\python.exe scripts/verify.py
.\.venv\Scripts\python.exe -m wave_twin compatibility
npm.cmd run test:browser
```

Do not recreate .venv over an existing environment without inspecting it. No Git operation is involved. Reproduction with the full transitive constraints has not been tested in a second clean environment; the recorded existing environment and package consistency checks are the current evidence.

## Preserved Phase 0 evidence

- [Software checks, commands and exits](initialization/verification.json)
- [Python results](initialization/python-tests.xml)
- [GPU results](initialization/gpu-compatibility-02.json)
- [Browser capability and idle sample](initialization/browser-compatibility.json)
- [Browser tests](initialization/browser-tests.json)
- [Workspace screenshot](initialization/workspace.png)
- [Actual solver fixture screenshot](initialization/solver-fixture.png)
- Installation metadata: initialization/core-install.json and initialization/gpu-install.json
- Exact dependency snapshot: ../requirements-windows.lock.txt and ../package-lock.json

## Phase 1 additions and remaining limits

Shapely 2.1.2 is the only added runtime dependency; no existing Python/frontend dependency was upgraded. Its constrained triangulation handles finite polygon boundaries and holes. The editable package metadata was refreshed with pip's isolated build environment. A `--no-build-isolation` attempt failed because setuptools is absent from the runtime venv; the normal isolated build succeeded.

The CuPy/NVRTC and Sionna free-space checks were rerun successfully in [compatibility-recheck.json](phase1/compatibility-recheck.json). Controlled reflection/obstruction, urban solves, sampling budgets, software tests and browser tests are recorded in [the Phase 1 report](phase1/REPORT.md). The LLVM/CUDA_PATH/TestClient warnings above remain; they did not prevent the exercised CUDA/test paths.

Public Overpass requests failed (HTTP 502 / non-JSON response), so the bounded official OSM map API supplied the cached extract. No online geodata request occurs during normal operation. The first sandboxed Playwright run passed but stalled cleaning up its server children; those verified test processes were stopped and subsequent runs used approved execution, exiting cleanly. No unrelated project process was stopped.

Launch ports are now 8010/5174 to avoid existing services from the previous project. Chrome used AMD integrated graphics; Sionna used RTX 3060 CUDA. Headless samples at device DPR 1 do not establish high-DPI, maximum-scale, same-GPU contention, thermal endurance or visible-window FPS. Offline nvcc/MSVC and Sionna LLVM execution remain unverified; neither is required for this Sionna CUDA static baseline.

## Phase 2 verification

No dependencies were added or upgraded. The installed environment supports persistent Sionna CUDA scene transforms and complete per-frame recomputation. The [Phase 2 report](phase2/REPORT.md) records eight successful numerical/demo runs (136 frames), 76 Python tests, 23 frontend tests, all 12 browser regressions and a final four-test dynamic browser pass. [Final environment snapshot and software logs](phase2/verification-20261206T160259Z/verification.json) retain exact commands and zero exits, including pip consistency, type checks, lint and production build.

Final headless rendering measurements were approximately 149 render callbacks/s during actual CUDA computation and 157 during recorded playback on separate AMD browser/NVIDIA compute adapters. Idle rendering was zero over 1.5 s; geometry count stayed 39 across 12 seeks. These are short measurements at DPR 1, not visible-window FPS guarantees. A Windows transient reader/writer sharing race was corrected with bounded atomic-metadata replacement retries and verified with unit and real-worker lifecycle tests. The earlier failed recording is preserved. No outstanding environment blocker prevents the exercised Phase 2 workflows; the existing unverified CPU/offline-compiler and scale limits remain.


## Phase 3 verification

No dependencies were installed or upgraded. Independent physics targets the existing Sionna RT 2.2.1 / Mitsuba 3.9.1 / Dr.Jit 1.5.0 stack. CUDA remains leased on the RTX 3060 Laptop GPU; Chrome reports AMD integrated ANGLE. Native LLVM remains unavailable and is not required by the exercised CUDA worker. Use npm.cmd under PowerShell execution policy. Set PYTEST_DEBUG_TEMPROOT to the workspace .runtime/pytest for test scratch files. Current package evidence is in docs/phase3/verification-*/environment-final.json. See phase3/REPORT.md.

## Phase 4 environment

The existing pinned Windows environment runs DISCOVER with NumPy CPU candidate search and Sionna CUDA FULL initialization/fallback. No packages were added or upgraded. Actual physics, baseline, 67-run discovery, software and Chrome evidence is linked from [Phase 4 report](phase4/REPORT.md). API imports and catalogue inspection remain CPU-only; the worker retains the GPU lease and reference-file read guard. Custom incremental CUDA, offline nvcc/MSVC and LLVM CPU tracing remain unimplemented/unverified. The browser and solver GPU adapters are recorded independently.


## Phase 5 verification (7 December 2026, Asia/Calcutta)

No dependency upgrades were required. Existing Windows/Python/Sionna/Mitsuba/Dr.Jit/CUDA and React/R3F stack executed 79 main research runs, fresh baseline reproduction, 56 selective receiver solves, two HOLD-4 recordings and actual browser worker/replay checks. Exact software commands, environment-final.json and output logs are under docs/phase5/verification-*. Browser uses its reported AMD ANGLE adapter while Sionna uses the NVIDIA GPU; render callback FPS is not solver throughput. Existing bundle-size and Starlette TestClient deprecation warnings remain non-blocking; no unsolicited upgrade was made.


## Phase 6 continuation

The existing pinned Python 3.12.10 / CuPy 14.2.0 / CUDA runtime 12.9 / Sionna RT 2.2.1 environment compiled and executed custom CUDA C++ via NVRTC on the RTX 3060 Laptop GPU. No dependency or system CUDA-toolkit upgrade was needed. CPU/API imports remain CUDA-free. Browser renderer and numerical GPU are measured independently. Exact current metadata is in phase6/environment.json; runtime evidence and software/browser command logs are indexed by phase6/VERIFICATION.md. Offline nvcc/MSVC and LLVM execution remain unnecessary and unverified.


## Phase 7 continuation

Phase 7 uses the existing pinned environment without upgrades. Native Sionna RT 2.2.1 RadioMapSolver, Mitsuba 3.9.1 and Dr.Jit 1.5.0 execute under the GPU lease. CuPy custom visibility remains independent. CPU-only API/replay import checks pass. Existing non-fatal LLVM initialization, TestClient deprecation and frontend chunk warnings remain. See phase7/VERIFICATION.md.

## Phase 8 measured environment

The existing pinned environment remains in use; no dependency upgrades were required. B2 scientific workers ran on NVIDIA RTX 3060 Laptop GPU, while Chromium reported AMD integrated ANGLE. Do not combine browser callback rates with native solver throughput. See docs/phase8/REPORT.md and timestamped verification environment JSON for actual versions, tests, workload observations and limitations. The nonfatal LLVM initialization diagnostic does not imply CPU substitution: the selected CUDA variants and recorded native results remain explicit.
