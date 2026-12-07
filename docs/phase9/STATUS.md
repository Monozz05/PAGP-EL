# Phase 9 status

**Complete.** Accepted evidence is summarized in `REPORT.md`. Phase 10 has not started.

## Execution

| Study | Result |
|---|---|
| Main matrix v2 | 418/418 sealed and verified, 9,026 frames, 0 failures, 0 retries |
| HOLD-4 | 10/10 |
| Native coverage | 27/27 |
| Kernel benchmark | completed in a002; a001's pre-measurement failure is preserved |

v1 and the pilot are preserved but excluded from inference.

## Analysis

- Matrix analysis `processed/matrix-20261207T105135Z` (sha256 `ca3e10a7…`) is published in `analysis-pointer.json`.
- Final tables `tables/final-20261207T1140Z`: T00–T19 in MD, CSV and LaTeX.
- 32 published figures are bound to the analysis sha256 in `publication/p9-final-v2.json`.

## Verification

- `scripts/verify.py` → `verification-20261207T115402Z`: ruff, 195 pytest, pip check, typecheck, eslint, 44 vitest and build all pass.
- Browser: full Playwright suite 32/32, plus a 4/4 experiment-spec rerun for the final screenshots (`regression/final/`).
- Preservation audit: see `INVENTORY.md` and `preservation-verification.json`.

## Servers left running

- GET-only evidence server, port 8017: `scripts/phase8_readonly_server.py`.
- Built UI preview, port 4173.
- No WAVE TWIN workers or supervisors are running.
