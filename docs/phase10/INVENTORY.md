# Phase 10 preservation and file inventory

**Tool:** `scripts/phase10_inventory.py`. It is read-only on all evidence, writes only to `docs/phase10`, and uses no version control.

**Outputs:**
- `docs/phase10/preservation-verification.json`: results.
- `docs/phase10/source-inventory.json`: every source and doc file with its sha256 and its status since the Phase 10 checkpoint.

**Logs:**
- `logs/inventory-1.log`: the first run's assertion failed (see "Phase 9 evidence inventory" below).
- `logs/inventory-2.log`: final run (17:39 UTC), exit 0, 6 differences explained and 0 unexplained.

The sha256 values recorded for REPORT.md, INVENTORY.md and HANDOVER_STATUS.md predate their final wording edits.

## Preservation results

| Check | Result |
|---|---|
| Phase 10 source checkpoint `backups/before-phase10-20261207T123228Z` | 477 files; zip contents match the hash inventory (0 bad) |
| Historical evidence set (`docs/phase8/preserved-evidence.json`) | 12,583 / 12,583 unchanged |
| Expanded evidence set (`docs/phase9/preserved-evidence.json`) | 63,187 / 63,187 unchanged |
| Phase 9 evidence inventory (`docs/phase9/evidence-inventory.json`: all of `data/experiments` and `docs/phase9`) | 66,770 recorded files. Every file under `data/experiments` is unchanged and none was added. Six `docs/phase9` differences, all explained below. |
| Sealed publication `docs/phase9/publication/p9-final-v2.json` | 52 / 52 figures and tables match their sha256; analysis and plan hashes match |
| Frozen implementation fingerprint | Matches `p9-final-v2/plan.json["implementation"]`. Canonical sha256 `2d1fe3466cc32ea9a160892870a7a2b59f5fab6a3e3193506be5d0540970fb0a`. |
| Source files removed since the checkpoint | 0 |

### Phase 9 evidence inventory: the six differences

Phase 9 wrote `evidence-inventory.json` while it was still producing its final documents. The audit accepts a difference only under two checked rules:
- (a) the file was last written before the Phase 10 checkpoint, and is unchanged since it if the checkpoint holds a copy;
- (b) the file is an append-only log whose recorded content is intact as a prefix.

Anything else fails the audit.

| File | Last written (UTC) | Rule | Explanation |
|---|---|---|---|
| `docs/phase9/preservation-verification.json` | 12:16:51 | a | Written by Phase 9's inventory run after it hashed the previous copy |
| `docs/phase9/source-inventory.json` | 12:16:51 | a | Same |
| `docs/phase9/logs/inventory-run-2.log` | 12:16:51 | a | Was 0 bytes while Phase 9's run was still writing it |
| `docs/phase9/REPORT.md` | 12:17:22 | a | Phase 9 final report edit; identical to the Phase 10 checkpoint copy |
| `docs/phase9/INVENTORY.md` (added) | 12:17:23 | a | Phase 9 inventory document; identical to the Phase 10 checkpoint copy |
| `docs/phase9/logs/readonly-server-claude-2.log` | 13:03:45 | b | Access log of the GET-only evidence server started in Phase 9 and still running when Phase 10 began. It appended HTTP request lines (7,217 → 27,875 bytes) while that server was used for the Phase 10 audit, until it was replaced by a server logging to `docs/phase10/logs`. The recorded 7,217 bytes are intact. |

The appended log is the only change inside `docs/phase9` during Phase 10. No scientific artifact, recording, table, figure, analysis or claim changed.

## Data added since the checkpoint

These 22 recording directories are not in the preserved sets. All were created by the two full browser regression runs (16:28–16:38 and 16:59–17:09 UTC), which run real jobs against the normal API.

| Kind | Directories | Content |
|---|---|---|
| Static solves (`data/runs`) | 6 | 4 completed and 2 cancelled by the cancellation test |
| Dynamic (`data/dynamic-runs`) | 4 | 2 completed "Controlled · moving receivers"; 2 "Indiranagar · multiple entities" cancelled by the pause/resume/cancel test |
| Research (`data/research-runs`) | 8 | Per run: 2 ADAPT three-receiver routes, 1 DISCOVER near-link reflection, 1 REFIT free space |
| Coverage (`data/coverage-runs`) | 4 | 2 small maps (9 files each) and 2 B2 maps (3,167 files each) from the coverage regression specs |

- They have fresh IDs and are completed or cancelled (terminal).
- No existing recording was modified.
- They are not used by any Phase 9 statistic.
- They appear in the Project Library like any recording; see REPORT.md item 29.

## Changed files since the Phase 10 checkpoint

Scope: root files, `src`, `tests`, `frontend` (excluding node_modules, dist and test output), `scripts`, `contracts`, and `docs/*.md`.

**New (38):**

| Area | Files |
|---|---|
| Docs | `docs/phase10/`: APPLICATION_GUIDE, DEMONSTRATION_GUIDE, DESIGN_SYSTEM, HANDOVER_STATUS, INVENTORY, PERFORMANCE, REPORT, SCREENSHOTS, UI_AUDIT |
| Shell (`frontend/src/shell/`) | `AppShell.tsx`, `app-api.ts`, `context.ts`, `evidence.ts`, `format.ts`, `router.ts`, `shell.css`, `ui.tsx`, `useLoad.ts` |
| Workspaces (`frontend/src/workspaces/`) | `Comparison.tsx`, `Demonstrations.tsx`, `GpuWorkspace.tsx`, `Library.tsx`, `Overview.tsx`, `Results.tsx`, `Settings.tsx`, `workspaces.css` |
| Other frontend source | `frontend/src/preferences.ts`, `gpu-evidence.ts`, `shell.test.ts` |
| Browser tests | `frontend/e2e/shell.spec.ts` |
| Frontend tools | `frontend/tools/phase10-audit.mjs`, `phase10-perf.mjs`, `phase10-screenshots.mjs` |
| Scripts | `scripts/launch.ps1`, `phase10_preflight.py`, `phase10_inventory.py` |
| Backend and tests | `src/wave_twin/app_api.py`, `tests/test_app_api.py` |

**Modified (37):**

| Area | Files and change |
|---|---|
| Root docs | `AGENTS.md`, `README.md`, `docs/DEVELOPMENT_ROADMAP.md`: Phase 10 sections |
| Backend | `src/wave_twin/api.py` mounts the app router. `src/wave_twin/evaluation_api.py` adds facet filters before pagination. `scripts/phase8_readonly_server.py` sets the read-only flag. None is fingerprinted. |
| Frontend workspaces | `App.tsx`, `CityViewport.tsx`, `CityWorkspace.tsx`, `CoverageWorkspace.tsx`, `DynamicWorkspace.tsx`, `ExperimentWorkspace.tsx`, `GpuProfiler.tsx`, `ResearchWorkspace.tsx`, `ValidationWorkspace.tsx` |
| Frontend styles | `coverage.css`, `dynamic.css`, `experiments.css`, `research.css` |
| Frontend config | `eslint.config.js`; `playwright.config.ts`, whose outputs were redirected to `docs/phase10` |
| Browser tests (16 inherited specs) | Output paths redirected to `docs/phase10/browser/...`. Selectors updated for the shell (labels moved to the shell toolbar). Waits made deterministic. No assertion weakened. |

No file under `src/wave_twin` that the frozen fingerprint covers was modified.
