# Frozen methods

The executable definitions are in `data/experiments/p9-final-v2/plan.json` (sha256 `eee2cf40…a248e7d1d`). Its hash and the source/dependency fingerprint were checked before every worker. `configurations/final-plan-v2.json` is the documentation copy. No physics, numerical gate, scheduler policy or CUDA kernel was changed for Phase 9.

| Method | Meaning |
|---|---|
| FULL | Fresh finite-budget Sionna solve every frame, including native CUDA |
| DISTANCE | Historical distance-based coefficient approximation with existing validity/fallback rules |
| REFIT | Existing physics-aware supported LOS/static planar reconstruction and validation; no birth search |
| DISCOVER | REFIT plus existing exhaustive, filtered or bounded supported candidate search |
| ROUND_ROBIN | Existing cyclic allocation of a fixed reflection-attempt budget |
| ADAPT | Frozen Phase 5 observable-risk allocation; mandatory fallback retained |
| HOLD-4 | Independent channel-only baseline: FULL every fourth frame, previous channel held otherwise, no active geometry. Evaluated separately (`p9-hold-v1`) |

CPU/CUDA selects the custom visibility backend, not whether FULL uses CUDA. CUDA remains hybrid: canonical ambiguity resolution, coefficients and scheduling remain CPU operations. Budgets 1, 6 and 24 count reconstruction attempts, not milliseconds. LOS, mandatory validation and FULL calls are outside those budgets.

The age ablation sets only the age feature weight to zero. The quality-refresh ablation disables only discretionary refresh. Neither removes mandatory uncertainty/unsupported fallback or the maximum refresh-age safeguard. No new method novelty is claimed.

Auxiliary, outside the incremental methods:

- Native coverage uses Sionna's RadioMapSolver (noncoherent matched-receiver cell averages, `p9-coverage-v1`).
- The kernel microbenchmark times the unchanged Phase 6 float64 visibility predicates in isolation.
