# Phase 5 verification evidence

All listed acceptance checks passed. Tests use fixtures only where labelled as such; the main numerical matrix, selective/HOLD probes, profile, CLI smoke and live browser recordings used genuine leased Sionna sessions.

| Check | Exact command | Outcome/evidence |
|---|---|---|
| Final Python suite | `.venv\Scripts\python.exe -m pytest -q --junitxml=docs/phase5/final-python-20261206T193442Z/python-tests.xml` | 141 passed; final-python-20261206T193442Z/python-tests.txt and checks.json |
| Final Python lint | `.venv\Scripts\python.exe -m ruff check src tests` | Exit 0; same final-python directory |
| Dependency integrity | `.venv\Scripts\python.exe -m pip check` | Exit 0; verification-20261206T193142Z/logs/pip-check.txt |
| Frontend types | `npm.cmd run typecheck` | Exit 0; same software evidence directory |
| Frontend lint | `npm.cmd run lint` | Exit 0 |
| Frontend unit/contract tests | `npm.cmd test` | 35 passed |
| Production build | `npm.cmd run build` | Exit 0; retained vendor bundle-size warning |
| Full browser regression | `npm.cmd run test:browser` | 18 passed; browser-full-regression-passed.json |
| Final adaptive visual/live worker | `npm.cmd run test:browser --workspace frontend -- adaptive.spec.ts` | 2 passed after final camera/chart/layout fixes; browser-all-tests.json |
| Frozen main pilot | `.venv\Scripts\python.exe scripts/phase5_validate.py` | 79 runs / 1,343 frames; validation-20261206T190810Z/validation.json |
| Fresh baseline | `.venv\Scripts\python.exe scripts/phase5_baseline.py` | 12 runs / 204 frames; baseline-20261206T185519Z/baseline.json |
| GPU smoke | `.venv\Scripts\python.exe scripts/phase5_validate.py --smoke` | 2 runs / 34 frames; smoke-20261206T190702Z |
| Selective/HOLD workers | `.venv\Scripts\python.exe scripts/phase5_auxiliary.py` | Four subprocesses exit 0; 56 subset solves plus warm-ups and two 17-frame HOLD-4 outputs |
| Owned worker profile | command recorded in profile-20261206T192329Z/execution.json | 17 genuine frames; exit 0; worker.pstats/profile.txt |
| Public ADAPT CLI | command recorded in cli-20261206T193135Z/execution.json | 17 genuine frames; frozen policy loaded; exit 0 |
| Prior evidence preservation | SHA-256 comparison against preserved-evidence.json | 3,849 files unchanged; preservation-verification.json |
| Source checkpoint | Every archived entry hashed against inventory.json | 232 entries verified in backups/before-phase5-20261206T185447Z |

Software-run orchestration: `.venv\Scripts\python.exe scripts/verify.py`; exact argument arrays, exits, logs and environment metadata are in verification-20261206T193142Z/verification.json. That complete pass had 140 Python tests; a subsequently added late-grazing/discard-accounting test brought the final complete Python suite to 141. The final change was a test, not a production algorithm change. Frozen engine/scheduler/EM source hash tests pass.

The first adaptive browser attempt had one passing live-worker test and one timeout caused by the scheduler inspector collapsing when a frame was replaced. The fix preserves user expansion state in the parent workspace. Failure JSON, screenshot and trace remain in browser-attempt1.json and browser-attempt1/. Final visual review additionally corrected carried entity camera focus, chart label overlap and compact-button clipping; the two adaptive checks were rerun after those fixes. The full 18-test regression already passed before these small presentation fixes. Earlier tests were retained, with old screenshot output paths redirected under phase5/regression and recording-library pagination adapted to the larger library.

Python retains the pre-existing Starlette/httpx TestClient deprecation warning. Build retains the Three.js/vendor chunk-size warning. Neither caused a check failure; dependencies were not upgraded. Browser rendering used the measured AMD ANGLE adapter while Sionna used NVIDIA CUDA. Dedicated workers and GPU lease boundaries were preserved. No Phase 6 custom kernels were implemented.
