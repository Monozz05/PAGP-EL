# Visual evidence

All screenshots are actual local browser captures by Playwright (Chrome), taken against the real experiment manifests and published artifacts. No mock research data is shown.

- Results views: the GET-only evidence server or the normal API on 8017, with the built preview on 4173.
- Final captures: `screenshots/final/`, written by `frontend/e2e/experiments.spec.ts`.
- The full browser suite passed 32/32: `regression/final/browser-all-tests-attempt2.json`.
- After that run, the published figure was switched from lazy to eager loading, because a full-page capture had shown it blank. The experiment spec was then rerun and recaptured all final screenshots: `regression/final/browser-experiments-final-screenshots.json`, 4/4 passed.

## Final set (`screenshots/final/`)

| File | Content | Underlying figure / table |
|---|---|---|
| 01-experiment-selection | Frozen plans p9-final-v2, v1 (excluded) and pilot | — |
| 02-experiment-configuration | Actual trial configuration and execution record | — |
| 03-actual-progress | Completed matrix progress (418/418) | — |
| 05-method-results | Results table filtered to DISTANCE, with paired cost chart | — |
| 07-obstruction-results | Obstruction family results | — |
| 15-recorded-b2-city | Sealed B2 trial t0253, exact frame 1 (0.50 s, FULL), recorded 3D city beside results | — |
| 16-final-matrix-summary | Published channel-NMSE figure plus experiment groups | 08 / T01 |
| 17-electromagnetic-accuracy | DISTANCE vs REFIT coefficients | 04 / T05 |
| 18-path-discovery | Reflection-birth timeline | 06 / T09 |
| 19-adapt-vs-round-robin | Budget curve (scheduling-1) and missing path-frames | 11 / T07 |
| 20-cpu-cuda-performance | Paired complete-process ratios | 16 / T10 |
| 21-receiver-scalability | Receiver population | 17 / T13 |
| 22-b1-b2-scalability | B1 vs B2 scene cost | 18 / T13 |
| 23-accuracy-cost | Observed Pareto (scheduling-1) | 10 / T11 |
| 24-ablations | ADAPT ablations | 24 / T08 |
| 25-held-out | Held-out heldout-2 | 25 / T15 |
| 26-kernel-benchmark | Kernel microbenchmark | 15 / T12 |
| 27-coverage-study | Coverage runtime vs resolution | 26 / T17 |

I inspected 01, 15 and 19. They show real data:

- 01 shows the frozen plans.
- 15 shows the recorded B2 city with a computed path.
- 19 shows the scheduling-1 budget curve and the T07 rows, including the urban B6 negative result (ADAPT 14 against RR 6).

## Preserved interim set (`screenshots/`)

01–03 are Codex-era captures taken during execution. `05-interim-method-results`, `07-interim-obstruction-results` and `15-recorded-b2-city` show the incomplete matrix. They are preserved unchanged as interim evidence.

## Figures

Every published figure (32 PNG/SVG/PDF sets, listed in `publication/p9-final-v2.json`) was visually inspected before publication. Defects found by inspection were fixed in fresh directories; see `EXPERIMENT_PROTOCOL.md` and `INVENTORY.md`. Browser FPS in the regression evidence is rendering only (AMD integrated adapter, 165 Hz cap), not solver throughput.
