# Reproduction and safe continuation

Use the pinned `.venv` (Python 3.12.10) and the npm lockfile, and do not upgrade dependencies. No Git operation is needed. Every output directory below must be new; scripts refuse to overwrite existing outputs.

## Execution, as run

```powershell
# Main matrix (completed). Locks reject duplicate supervisors; sealed trials are reused after verification.
.venv\Scripts\python.exe -m wave_twin.evaluation_runner data/experiments/p9-final-v2
#   --retry-failed (new attempt IDs), --resume-cancelled, --cancel (cooperative, frame boundary)

# Auxiliary queues. Each asserts fingerprint() equality and waits for the previous stage.
.venv\Scripts\python.exe scripts/phase9_hold.py --wait-for-matrix
.venv\Scripts\python.exe scripts/phase9_coverage.py --wait-for-hold
.venv\Scripts\python.exe scripts/phase9_kernel_queue.py --attempt a002   # a001 is preserved and failed
.venv\Scripts\python.exe scripts/phase9_auxiliary_analysis.py --wait
.venv\Scripts\python.exe scripts/phase9_postprocess.py
```

## Analysis, tables, figures and publication, as run

```powershell
# Final tables T00-T19 (MD/CSV/LaTeX), summary, and figures 15/22/26/27/S1
.venv\Scripts\python.exe scripts/phase9_final_outputs.py --stamp final-20261207T1140Z

# Focused figures 03-14, 24, 25 and performance figures 11, 16-21, 23 from the published analysis
.venv\Scripts\python.exe -c "import sys;sys.path.insert(0,'src');from pathlib import Path;from wave_twin.evaluation_publication import figures;figures(Path('docs/phase9/processed/matrix-20261207T105135Z/results.json'),Path('docs/phase9/figures/focused-final-20261207T1112Z'))"
.venv\Scripts\python.exe src/wave_twin/evaluation_performance_figures.py docs/phase9/processed/matrix-20261207T105135Z/results.json docs/phase9/figures/performance-final-20261207T1113Z

# Context figures 01 (footprints) and 02 (schematic)
.venv\Scripts\python.exe scripts/phase9_context_figures.py docs/phase9/figures/context-v2

# Checksum-bound publication manifest (refuses to overwrite)
.venv\Scripts\python.exe scripts/phase9_publish_final.py docs/phase9/figures/context-v2 docs/phase9/figures/focused-final-20261207T1112Z docs/phase9/figures/performance-final-20261207T1113Z docs/phase9/figures/final-20261207T1140Z --tables docs/phase9/tables/final-20261207T1140Z
```

Two caveats about these commands:

- The figure generators are presentation code outside the frozen fingerprint. Rerunning them with today's source reproduces the published figures. The data are unchanged; only the image bytes may differ across matplotlib builds.
- For a fresh offline re-analysis, use a new unused ID:

  ```powershell
  .venv\Scripts\python.exe -m wave_twin.evaluation_analysis data/experiments/p9-final-v2 docs/phase9/processed/NEW-ID
  ```

## Verification, as run

```powershell
.venv\Scripts\python.exe scripts/verify.py
#   -> docs/phase9/verification-<UTC stamp>: ruff, pytest, pip check, typecheck, eslint, vitest, build

.venv\Scripts\python.exe scripts/phase9_inventory.py
#   -> preservation-verification.json, source-inventory.json, evidence-inventory.json
```

Browser tests (from `frontend/`) need explicitly started servers:

- API on 8017: `python -m wave_twin serve --port 8017` for the full suite, or `scripts/phase8_readonly_server.py` for experiment-only views.
- Preview on 4173.

```bash
WAVE_TWIN_EXTERNAL_SERVERS=1 PLAYWRIGHT_JSON_OUTPUT_NAME=../docs/phase9/regression/final/<name>.json npx playwright test --reporter=line,json
```

Before starting the normal API, confirm three things:

- No CLI supervisor is running.
- Every historical run and job is in a terminal state; startup recovery rewrites nonterminal ones.
- The full suite adds new recordings with fresh IDs in `data/runs`, `data/dynamic-runs`, `data/research-runs` and `data/coverage-runs`.

Never stop unrelated services on 8000, 5173, 3000 or 5199.

## Viewing

The GET-only evidence server is `.venv\Scripts\python.exe scripts/phase8_readonly_server.py` on port 8017. The built UI preview is on port 4173. The results workspace is at `/?workspace=experiments` → `p9-final-v2`; the final figures and tables are under "Final figures and tables".
