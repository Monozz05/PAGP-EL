# WAVE TWIN — Performance baseline
Date: 2026-12-06 (Asia/Calcutta). **Host inventory only; no application benchmark is available.**

## Reproducible diagnostic

From the project folder:

```powershell
python scripts/diagnostics/phase0_probe.py
```

Saved evidence was generated with:

```powershell
python 'C:\Users\Manjo\Desktop\7thSemEL2\scripts\diagnostics\phase0_probe.py' --output 'C:\Users\Manjo\Desktop\7thSemEL2\docs\rebuild\phase0_environment.json'
```

Exit 0. [Raw JSON](phase0_environment.json) records capture time, paths, per-command exits and outputs. The probe uses Python distribution metadata and NVIDIA management queries; it never imports Sionna, Mitsuba, Dr.Jit or CuPy. Its command durations are **not** rendering or simulation timings. The first run failed creating a file in a missing directory; the diagnostic now creates that directory and refuses to overwrite existing evidence.

## Observed environment

| Item | Observation | Limit |
|---|---|---|
| OS | Windows 11, build 10.0.26200 | Native Windows process |
| PowerShell | 5.1.26100.9818 | Initial host query |
| Python | 3.12.10, 64-bit AMD64 | Global interpreter; prefix equals base_prefix |
| Python executable | C:\Users\Manjo\AppData\Local\Programs\Python\Python312\python.exe | Other environments not comprehensively inventoried |
| Node / npm | 24.19.0 / 11.17.0 | Both version probes exit 0 |
| GPU | NVIDIA GeForce RTX 3060 Laptop GPU | nvidia-smi query exit 0 |
| VRAM / driver | 6144 MiB / 621.14 | Management-reported values |
| CUDA UMD version | 13.5 | Driver report, **not** installed toolkit/runtime or validated solver compatibility |
| CUDA compiler | nvcc absent from PATH | Initial invocation failed; probe reports not_found, null exit code |
| GPU snapshot | 0% utilization, 0 MiB used | Single management sample without project workload, not sustained idle performance |
| pytest | 9.1.1 distribution metadata | No project test suite |
| Sionna / sionna-rt / Mitsuba / Dr.Jit | No distribution metadata in sampled interpreter | Does not establish machine-wide absence |
| CuPy variants / NumPy / FastAPI / uvicorn | No distribution metadata in sampled interpreter | No supported project environment supplied |
| Playwright Python package | No distribution metadata | No browser test harness supplied |
| React / Cesium / Three.js / R3F | Unknown | No frontend manifest or installed project |
| Chrome | 158.0.8127.37, installed executable | File-version query only |
| Edge | 158.0.4370.61, installed executable | File-version query only |
| Browser WebGL/WebGPU / active GPU | Not measured | Browser session and graphics probe required |

The Python launcher returned “No installed Pythons found!” in the sandbox while the direct interpreter worked; this is a discovery discrepancy, not proof that Python is absent. No project-local environment exists in the initially empty folder. Dependency compatibility and duplicated supported project environments cannot be determined without manifests/environment instructions.

## Existing-test baseline

| Requested check | Executed tests | Exit/result |
|---|---:|---|
| Frontend type check, lint, production build | 0 | Not invoked: no package.json, lockfile or source |
| Frontend unit / browser integration | 0 | Not invoked: no suite/application |
| Backend unit / API integration | 0 | Not invoked: no backend or suite |
| Research-engine and CPU numerical tests | 0 | Not invoked: no engine, references or suite |
| CUDA correctness / Sionna integration | 0 | Not invoked: no engine, lease or supported environment |
| Isolated metadata diagnostic | Not a test suite | Exit 0; four commands exit 0, nvcc not found |

Zero executed tests is not a passing test baseline. No application regression, numerical accuracy, or speedup is established.

## Measurements still blocked

Startup/page load, idle rendering, camera and replay frame times/FPS, main-thread work, network/WebSocket rate and size, browser memory, scene sizes/object counts, leased solver timings and combined GPU contention are all **N/A: application and assets absent**. Street-canyon, B1 and B2 were not available. No screenshots, browser traces or numerical outputs were generated.

After recovery, use the actual lockfile and scripts to build production assets. Record build versions, scene and replay hashes, viewport size/DPR, graphics preset, browser adapter, power mode, seed and solver configuration. For each available scene capture startup, 30 seconds idle, 30 seconds fixed camera navigation and 30 seconds fixed replay; repeat the same workload three times and retain raw samples. Report frame-time median/p95/p99, long tasks, draw calls/triangles, memory before/after scene switching, network bytes and solver compute times separately.

For contention, compare a small identical solver workload under its GPU lease with browser closed, idle, navigating and playing. Include compilation/warm-up and INIT separately according to recovered rev.3.1; do not invent their accounting. Browser frame cadence cannot be used as solver throughput. A renderer comparison must keep geometry, viewport, visible layers and workload constant; do not claim that one renderer wins until measured.

