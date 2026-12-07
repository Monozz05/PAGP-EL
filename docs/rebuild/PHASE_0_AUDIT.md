# WAVE TWIN — Phase 0 audit
Date: 2026-12-06 (Asia/Calcutta). Scope: local, non-destructive audit only.

## Finding and scope limitation

**The requested folder was empty before audit artifacts were added.** The existing WAVE TWIN application described in the brief was not supplied here. This is a source-availability blocker, not evidence that its implementation is defective. The environment baseline and these reports are complete; the repository, scientific, and application-performance audits remain blocked.

Verified root: `C:\Users\Manjo\Desktop\7thSemEL2`. An elevated read-only PowerShell enumeration included hidden items:

```powershell
$root = 'C:\Users\Manjo\Desktop\7thSemEL2'
$entries = @(Get-ChildItem -LiteralPath $root -Force)
Write-Output ('TopLevelEntryCount=' + $entries.Count)
```

Output: `TopLevelEntryCount=0`; command exit 0. The directory existed and was not reported as a link. No parent AGENTS.md was found at C:\, C:\Users, C:\Users\Manjo, or C:\Users\Manjo\Desktop.

Initial sandbox directory access returned Access Denied; the elevated listing resolved the ambiguity. Initial relative scans ran from C:\ despite the requested working directory; they were stopped and excluded from project evidence. Subsequent probes use explicit absolute paths.

No production files were modified, dependencies installed, experiments deleted, or version-control commands run during this audit. No solver was imported or CUDA context created by the diagnostic.

## Source-of-truth inventory

| Requested evidence | Observation in selected folder |
|---|---|
| AGENTS.md, PROJECT_STRUCTURE.md, data_contracts.md, experiments.md | Absent |
| rev.3.1 scientific specification | Absent; the two supplied briefs refer to it but do not contain it |
| Frontend manifests, lockfiles, build configuration, components | Absent |
| Python manifests, research CLI, backend, routes, WebSockets | Absent |
| GPU lease, worker lifecycle, CUDA kernels, NumPy references | Absent |
| Sionna integration, method definitions, experiments E1–E6 | Absent |
| Street-canyon, B1, B2 assets; provenance and building-height metadata | Absent |
| Saved results, validation reports, tests, profiling scripts | Absent |
| Git status/history | Deliberately not inspected, as instructed |
| Reported screenshot | No image attachment supplied in this turn; description is not runtime evidence |

The only available requirements are the two user-supplied briefs. No source symbols or working implementations can honestly be identified.

## Ten visualization investigations

| Question | Evidence-based disposition / next verification |
|---|---|
| Missing simulation buildings / “No scene geometry shown” | Unverified. Need original frontend; find exact text and rendering condition, trace asset request, layer state, mesh bounds, transform, camera and errors. An empty selected folder does not explain the original viewport. |
| Blurry city | Unverified. Measure canvas CSS size versus drawing-buffer size, device pixel ratio, imagery level/error state, anti-aliasing and zoom with the original app. |
| Slow app | Unverified. Need a production build, recorded camera workload, browser trace and solver timing trace. |
| Direct Three.js rendering of authoritative assets | Unknown: no assets or formats supplied. Inspect actual meshes, transforms, units, IDs and EM materials before deciding import versus conversion. |
| Coordinate transforms | No implementation to validate. Require ENU origin/units, test basis vectors, surveyed/geographic checkpoints and round trips. |
| Browser/CUDA contention | Possible shared-resource concern, not measured here. Run identical leased solver workloads with browser closed, idle, navigating and replaying; identify the browser GPU adapter. |
| Heatmap cost | No implementation or jobs to inspect. Trace triggers, numerical-cache keys, payload size, object count and texture updates. |
| Authoritative vehicles, receivers and rays | Cannot verify. Trace frame IDs and engine outputs through persistence, transport, store and renderer; compare seek/replay. |
| Frontend worth retaining | No component-level decision possible. Preserve recovered code until tests establish its behavior. |
| Components to rebuild | No measured case for a specific replacement yet. Three.js/R3F is a candidate for the required offline local workspace. |

Do not turn these next checks into claimed root causes.

## Baseline and decisions

See [performance evidence](PERFORMANCE_BASELINE.md) and [implementation matrix](IMPLEMENTATION_MATRIX.md). Available host: Windows 11, Python 3.12.10, Node 24.19.0, npm 11.17.0, RTX 3060 Laptop GPU 6144 MiB, driver 621.14. No application tests or solver workload ran.

Provisional direction: architecture B **if the recovered engine/backend validate**—preserve the research engine and assess a new local renderer. Architecture A remains eligible if the existing renderer satisfies the offline geometry and performance requirements. Architecture C requires a demonstrated backend/engine defect. None is a measured winner.

## Recovery and artifacts

Required input: location or local copy of the existing source, rev.3.1, assets with provenance and representative results. Alternatively, explicit authorization to build a new project changes the current audit-only scope; it does not establish missing scientific definitions.

Created: the five requested reports, `scripts/diagnostics/phase0_probe.py`, and `docs/rebuild/phase0_environment.json`. The probe's first execution failed because its output directory did not yet exist; directory creation was added and the rerun succeeded. This was an audit-script issue, not a pre-existing project failure.

Next work is the source-recovery and baseline gate in [the roadmap](DEVELOPMENT_ROADMAP.md), not a production rewrite.

