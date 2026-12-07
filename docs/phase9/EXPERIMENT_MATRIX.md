# Frozen experiment matrix (executed)

- Plan: the authoritative runner copy is `data/experiments/p9-final-v2/plan.json`, sha256 `eee2cf40…a248e7d1d`, matching `plan.sha256` and `progress.json`. The plan hash and the source/dependency fingerprint were checked before every worker. `docs/phase9/configurations/final-plan-v2.json` is the documentation copy written at freeze time.
- Ordering seed: 9009.
- Execution: **418/418 path-producing workers completed and verified, 9,026 frames**, with 0 failures and 0 retries.
- Group membership overlaps deliberately, so group counts must not be summed. Group questions and methods are listed in table T01.

| Group | Question | Completed trials | Frames |
|---|---|---:|---:|
| E01 | Static stability | 6 | 102 |
| E02 | EM accuracy, REFIT vs DISTANCE | 33 | 561 |
| E03 | Obstruction, invalidation, restoration | 30 | 510 |
| E04 | Reflection discovery, exhaustive vs bounded | 28 | 476 |
| E05 | ADAPT vs ROUND_ROBIN (B1/B6/B24) | 156 | 2,652 |
| E06 | Same-method CPU vs custom CUDA | 315 | 7,275 |
| E07 | Receiver population 1–64 (B2, 8 vehicles, fixed total B6) | 30 | 150 |
| E08 | B1/B2 geometry, matched central trajectories | 30 | 270 |
| E09 | Ablations: ADAPT features, search modes, coefficient model | 241 | 4,097 |
| E10 | Held-out movement on existing geography (41 frames) | 105 | 4,305 |

## Auxiliary studies (separate plans, separately frozen)

| Study | Plan | Cases | Outcome |
|---|---|---:|---|
| HOLD-4 channel-only baseline | `data/experiments/p9-hold-v1/hold-plan.json` | 10 (5 planar + 5 urban) | 10/10 completed; evaluated against exact FULL pairs |
| Native coverage | `data/experiments/p9-coverage-v1/coverage-plan.json` | 27 (B1/B2; samples 100k/500k/1M × 3 seeds; height; multi-transmitter; 2/10 m cells; snapshots) | 27/27 completed |
| Custom-kernel microbenchmark | `docs/phase9/configurations/kernel-plan-a002.json` | 8 rows (B1/B2 × 0/1/8/32 segments) | a002 completed; a001 failed before measurement (preserved) |

## Excluded or planning-only plans

- `p9-final-v1`: 11 trials completed and 1 cancelled, then excluded for timing instrumentation (`configurations/final-v1-exclusion.json`).
- `p9-timing-pilot-v1`: 9/9 trials, used for planning only.

The pilot extrapolated 1.92 hours. v2 actually ran from 08:50:52 to 10:51:31 UTC, about 2.0 hours (`data/experiments/p9-final-v2/progress.json`).
