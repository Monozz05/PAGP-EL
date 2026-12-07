# Phase 9 handover status

Created 2026-12-07 16:05 IST (10:35 UTC) by Claude Code, continuing after the Codex usage-limit stop. Final update: ~17:40 IST. **Phase 9 is complete; Phase 10 has not started.**

## Discovered state at handover

Codex's interruption did **not** stop its local processes. Still alive at handover (started 7 Dec, IST):

| PID (venv launcher → interpreter) | Command | Role |
|---|---|---|
| 50532 → 4048 (14:20) | `python -m wave_twin.evaluation_runner data/experiments/p9-final-v2` | Primary matrix supervisor; holds `runner.lock` |
| child of 4048 | `python -m wave_twin.research_worker --root data\experiments\p9-final-v2\runs --run-id tNNNN-a001` | One leased GPU worker at a time (`gpu-0.lock` FileLock) |
| 7996 → 67232 (14:37) | `scripts/phase9_hold.py --wait-for-matrix` | Starts 10 HOLD-4 cases after matrix `completed` |
| 65092 → 70436 (14:43) | `scripts/phase9_coverage.py --wait-for-hold` | Starts 27 coverage cases after HOLD `completed` |
| 59060 → 69280 (14:45) | `scripts/phase9_kernel_queue.py` | Runs unchanged kernel benchmark after coverage `completed` |
| 72080 → 58708 (14:59) | `scripts/phase9_auxiliary_analysis.py --wait` | HOLD/coverage offline analysis after coverage `completed` |
| 74592 → 53228 (15:12) | `scripts/phase9_postprocess.py` | Final matrix analysis/figures after matrix `completed` |
| 71156 → 71048 (14:50) | `scripts/phase8_readonly_server.py` | GET-only evidence server (port 8017) |
| 14228 (14:32) | `vite preview --port 4173` | Built UI preview |

Unrelated processes (ports 8000/5173/3000/3100/5199, other projects) are not ours; never stop them.

At 16:01 IST: 411/418 trials completed, t0410 running, 6 not started (all E10/E06 held-out `p9-heldout-3-{2,3,4}`, ~3 min each). Frozen plan/HOLD/coverage/kernel fingerprints verified to match current source.

## Progress log

- 10:51:31 UTC: matrix runner state `completed`; 418/418 trials, 9,026 frames, zero failed/cancelled, no retry attempts (all `-a001`). HOLD-4 queue started automatically; postprocessor started final analysis concurrently (CPU overlap with HOLD timings — disclose).
- Claude Code additions (outside fingerprint scope): `scripts/phase9_final_outputs.py` (tables/summaries/figures 15, 22, 26, 27, S1), `scripts/phase9_publish_final.py` (publication manifest), `scripts/phase9_inventory.py` (preservation audit), read-only publication endpoints in `src/wave_twin/evaluation_api.py`, `frontend/src/ExperimentPublication.tsx`, publication browser test; final screenshots go to `docs/phase9/screenshots/final/`. Checkpoint: `backups/claude-handover-phase9-20261207T1045Z` (398 files, verified). Stat snapshot of pre-handover evidence: `handover-evidence-snapshot.json`.

## Do-not-touch rule while the queue runs

`phase9_hold.py`, `phase9_coverage.py` and `phase9_kernel_queue.py` assert `fingerprint()` equality before each stage (see `SCIENTIFIC_FILES` in `src/wave_twin/evaluation.py`, plus `src/wave_twin/gpu/**`, `coverage*.py`, `scripts/phase9_hold.py`, `scripts/phase5_auxiliary.py`, `scripts/phase9_kernels.py`, `scripts/phase9_coverage.py`). Editing any of them, or changing packages, before the kernel benchmark finishes would abort the queue. Avoid heavy CPU/GPU work during measured runs.

## Live status sources

- Matrix: `data/experiments/p9-final-v2/progress.json` (state `running`→`completed`).
- Postprocess: `docs/phase9/postprocess-status.json` → `matrix-analysis-completed` with `processed/matrix-*` and `figures/matrix-*`.
- HOLD: `data/experiments/p9-hold-v1/progress.json`; coverage: `data/experiments/p9-coverage-v1/progress.json`.
- Kernel: `docs/phase9/kernel-execution.json`, log `docs/phase9/logs/kernel-worker.log`.
- Auxiliary analysis: `docs/phase9/auxiliary-analysis-status.json` → `processed/auxiliary-*`.

## Safe resume commands (only if the corresponding process has died)

Check processes first: `Get-CimInstance Win32_Process | ? Name -match python | select ProcessId,CommandLine`.

```powershell
# Matrix (locks reject a duplicate supervisor; completed sealed trials are reused)
.venv\Scripts\python.exe -m wave_twin.evaluation_runner data/experiments/p9-final-v2 --retry-failed
# Auxiliary stages: each refuses to start if its progress.json exists (inspect/preserve first)
.venv\Scripts\python.exe scripts/phase9_hold.py
.venv\Scripts\python.exe scripts/phase9_coverage.py
.venv\Scripts\python.exe scripts/phase9_kernel_queue.py   # opens kernel-plan.json with mode "x": already exists -> needs a new configuration name
.venv\Scripts\python.exe scripts/phase9_auxiliary_analysis.py
```

## Remaining work after the queue (done; kept for the record)

1. Verify final matrix analysis (`processed/matrix-*`), CPU/CUDA equivalence totals, figures.
2. Run performance/context figures, final tables (MD/CSV/LaTeX), statistics per group E01–E10.
3. Final RESULTS, CLAIMS_REGISTER, LIMITATIONS, REPORT, INVENTORY, SCREENSHOTS.
4. Results-workspace final-snapshot display; full regression (`scripts/verify.py`, frontend, browser) after measured runs.
5. Preservation audit (12,583 historical / 63,187 pre-phase) and changed-file inventory.

## Final state (superseding the queue sections above)

All queues finished, and none of the processes listed above is still running.

- **Matrix:** 418/418 at 10:51:31 UTC.
- **HOLD-4:** 10/10 by 16:22:39 IST.
- **Coverage:** 27/27, 16:22:41–16:32:36 IST.
- **Kernel:**
  - a001 failed in 0.08 s with a SyntaxError from a mis-encoded BOM. No measurement was taken, and its plan, log and execution record are preserved.
  - The BOM was restored and the queue gained `--attempt`. a002 then completed at 16:33:38 IST.
- **Auxiliary analysis:** completed at 16:32:42 IST.
- **Postprocessor:** `matrix-analysis-completed` at 16:26:39 IST. It overlapped HOLD-4 and the first 16 coverage cases, which is disclosed.

Claude Code then completed the remaining work:

- **Final outputs:** tables and figures, with defective figure sets regenerated into fresh directories (superseded sets preserved), plus the publication manifest.
- **Frontend:** the publication UI and endpoints, and dynamic recording paging.
- **Verification:** the regression fixes listed in the protocol, `verify.py` (195/44 passing), the full browser suite (32/32) and the preservation audit.
- **Documentation:** the final docs.

Port 8017 was briefly served by the normal API, for the full browser suite only, after confirming every historical run was terminal. It now serves the GET-only evidence server again.

Phase 9 is **complete**. Phase 10 has not started.
