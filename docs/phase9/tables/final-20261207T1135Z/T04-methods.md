# Frozen method definitions

Budgets count reflected reconstruction attempts, not time; LOS, validation and FULL are outside the budget.

| Method | Definition |
|---|---|
| FULL | Fresh finite-budget Sionna solve each frame (native CUDA); numerical reference, not field truth |
| DISTANCE | Distance-based coefficient approximation with existing validity/fallback rules |
| REFIT | Physics-aware supported LOS/single planar reflection reconstruction; no birth search |
| DISCOVER-* | REFIT plus exhaustive, filtered or bounded (b1/b6) supported candidate search |
| RR-bB | Round-robin allocation of fixed total reflection-attempt budget B |
| ADAPT-bB | Frozen Phase 5 observable-risk allocation of budget B (no retuning) |
| ADAPT-no-age / no-quality | Ablations: age weight zero / discretionary quality refresh disabled |
| HOLD-4 | Auxiliary channel-only baseline: FULL every 4th frame, channel held; no active geometry |
| CPU / CUDA | Custom visibility backend only; FULL always Sionna CUDA; coefficients/scheduling on CPU |
