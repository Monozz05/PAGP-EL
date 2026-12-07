# Phase 9 preservation audit and file inventory

The audit is produced by `.venv\Scripts\python.exe scripts/phase9_inventory.py` (log: `logs/inventory-run-2.log`, exit 0). It writes three files:

- `preservation-verification.json`;
- `source-inventory.json`, with per-file sha256 and status since Phase 9 start and since handover;
- `evidence-inventory.json`, hashing 66,770 files under `data/experiments` and `docs/phase9`.

## Preservation results

| Check | Result |
|---|---|
| `backups/before-phase9-20261207T062732Z` (zip vs inventory) | 354/354 verified |
| `backups/claude-handover-phase9-20261207T1045Z` | 398/398 verified |
| Historical subset (`docs/phase8/preserved-evidence.json`) | 12,583/12,583 unchanged |
| Pre-phase inventory (`docs/phase9/preserved-evidence.json`) | 63,187/63,187 unchanged |
| Handover evidence stat snapshot (11,671 files) | 0 missing, 0 unexplained alterations, 13 explained |

The 13 explained alterations are recorded with their reasons in `handover_evidence_explained`:

- **Twelve Phase 9 Markdown documents**, intentionally rewritten after handover. Their interim versions are held in the verified handover checkpoint.
- **`data/experiments/p9-final-v2/runs/t0413-a001/run.json`.** The stat snapshot was taken at about 10:39:50 UTC, while t0413 was running. The `active` exclusion list was based on the 16:01 IST status, which still named t0410 as running.
  - The runner wrote frames 37–40, the final `run.json` (10:39:54 UTC) and the seal (10:39:55 UTC).
  - All 42 sealed hashes verify.
  - The snapshot predates the seal completion time.

The handover-time file set in active paths (progress, the then-running trial, postprocess status, analysis pointer) and the `.lock` files were excluded by design.

## Frozen code

- Current source equals the implementation fingerprint in `data/experiments/p9-final-v2/plan.json`.
- No `SCIENTIFIC_FILES` module and no `src/wave_twin/gpu/**` file changed after handover.
- `scripts/phase9_kernels.py` differs from the handover copy only because its mis-encoded BOM, the cause of the a001 failure, was restored. It matches `script_sha256` in `configurations/kernel-plan-a002.json`.

## Changed and created files since handover

There are 116 entries; see `source-inventory.json` for hashes and the since-Phase-9-start status.

- **Python (presentation and API only):**
  - `src/wave_twin/dynamic_api.py`: bounded recording-library offset paging.
  - `src/wave_twin/evaluation_api.py`: GET-only publication endpoints.
  - `src/wave_twin/evaluation_publication.py` and `src/wave_twin/evaluation_performance_figures.py`: figure layout fixes and a labeled display-only dodge.
- **Tests:** `tests/test_dynamic.py` (bounded paging test) and `tests/test_evaluation_analysis.py`.
- **Frontend:**
  - `frontend/src/ExperimentPublication.tsx` (new);
  - `frontend/src/ExperimentResults.tsx`, `experiments.css`, `dynamic-api.ts` and `DynamicWorkspace.tsx`;
  - e2e specs `experiments`, `dynamic` and `workspace`.
- **Scripts:**
  - `phase9_final_outputs.py`, `phase9_publish_final.py`, `phase9_inventory.py` and `phase9_pareto_summary.py` (new);
  - `phase9_context_figures.py` and `verify.py` (per-run pytest temp root);
  - `phase9_kernel_queue.py` (`--attempt`) and `phase9_kernels.py` (BOM restore).
- **Docs:**
  - `AGENTS.md` and `docs/DEVELOPMENT_ROADMAP.md`: Phase 9 completion lines;
  - all `docs/phase9/*.md`, including the new `REPORT.md` and this file;
  - `figures/matrix-20261207T105135Z/summary.md`;
  - table Markdown under `tables/final-*`.

Generated evidence outside this list, all new and preserved:

- `processed/{auxiliary-20261207T110238Z,final-*,pareto-20261207T115713Z}`;
- the figure directories below;
- `publication/p9-final-v2.json`;
- `kernels-20261207T110333Z`;
- the `verification-*` runs;
- `regression/final/`, `screenshots/final/` and `logs/`.

## Published versus superseded outputs

Published, as bound in `publication/p9-final-v2.json`:

- figures: `context-v2`, `focused-final-20261207T1112Z`, `performance-final-20261207T1113Z` and `final-20261207T1140Z`;
- tables: `final-20261207T1140Z`.

Superseded outputs are preserved unchanged, because inspection found layout defects or they were earlier iterations:

- figures: `context-v1`, `focused-final-20261207T1150Z`, `performance-final-20261207T1150Z` and `final-20261207T{1110Z,1125Z,1135Z}`;
- the Codex postprocessor sets `matrix-20261207T105135Z` and `performance-matrix-20261207T105135Z`;
- tables and processed outputs: `final-20261207T{1110Z,1125Z,1135Z}`;
- interim development evidence: `interim-00{1..4}`, `focused-interim-004{,-v2}` and `performance-interim-004`.

The `T1110Z`–`T1150Z` suffixes are ordering labels, not wall-clock times; the directories were created between 11:04 and 11:07 UTC. Two transient, unpublished directories of my own (`focused-final-20261207T1111Z` and an earlier `1112Z` attempt) were removed before regeneration. No Codex or scientific artifact was deleted.

## Not changed

- The leftover `.runtime/pytest/pytest-of-Manjo`, unreadable and Codex-era, was neither deleted nor re-permissioned.
- The supervisor `.lock` files in `data/*` are left in place.
