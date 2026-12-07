# Claims register — final Phase 9

| Status | Meaning |
|---|---|
| Supported | Holds within the tested conditions stated. |
| Conditional | Holds in some tested families only. |
| Contradicted | Contradicted by Phase 9 evidence. |
| Not supported | The evidence does not support the claim. |
| Not evaluated | No Phase 9 evidence. |

Evidence references point to `tables/final-20261207T1140Z` (T00–T19) and `RESULTS.md`. FULL is a finite-budget numerical reference, not field truth.

| # | Claim | Status | Scope and evidence |
|---|---|---|---|
| C1 | The frozen 418-trial matrix executed completely and reproducibly | Supported | 418/418 sealed and verified, 0 failed, 0 retried (T00). v1 is excluded; the pilot was used for planning only. |
| C2 | REFIT reproduces FULL on unchanged geometry | Supported | E01: NMSE ≤ 5.5e-9, 0 missing paths, ≤ 63 µm reflection-point error (T05). |
| C3 | Physics-aware REFIT has lower coefficient error than DISTANCE on identical supported reflected paths | Supported (planar, B1 urban; n=5 each) | Geometric-mean ratios 8.1e4 and 2.9e5, both bootstrap intervals far from 1 (T06). Not supported in LOS-only free space (ratio 0.93, n=1). |
| C4 | REFIT alone recovers restored or newly available reflections | Contradicted (by design) | Misses all 5/5 episodes in obstruction-0/1 and discovery-0, and 15/15 in heldout-1 (T09). |
| C5 | DISCOVER recovers apparent births and restorations relative to FULL | Supported in the tested controlled families; conditional in urban | 0-frame delay, 0 missing in obstruction/discovery families. In heldout-2 (urban), DISCOVER-b6 recovered 2 of 4 births and left 4 missing path-frames (T09, T15). |
| C6 | Bounded discovery can match exhaustive discovery with fewer attempts | Supported for discovery-0 only | b1: 42 attempts against 80 exhaustive, identical outputs (T09). One family only. |
| C7 | Frozen ADAPT is better than ROUND_ROBIN at equal budget | Not supported (mixed, including a contradiction) | Urban B6: 14 against 6 missing path-frames; ADAPT worse in 2 pairs, tied in 3. B24: 2 against 6, ADAPT better. heldout-2 B6: 2 against 6, ADAPT better. B1 and planar: ties (T06, T07). The Phase 5 negative result is reproduced (4 against 1, twice). |
| C8 | ADAPT age weighting and discretionary quality refresh change outcomes | Not supported in tested cases | Both ablations are identical to ADAPT-b6 (T08, figure 24). |
| C9 | Custom CUDA visibility preserves all scientific outputs and decisions | Supported (tested population) | 80 pairs, 1,640 frames, 0 mismatches, 0 zero-work pairs (T10). The kernel microbenchmark showed 0 categorical mismatches (T12). |
| C10 | Custom CUDA predicates are faster than optimized CPU for nontrivial batches | Supported (microbenchmark only) | 1.35×–13.1× call-wall time including transfers. One-time 2.5 s context and 0.29 s NVRTC are excluded (T12). |
| C11 | Custom CUDA reduces complete application latency | Not supported | Complete-process CPU/CUDA geometric means 0.83–1.03. CUDA was slower in most cells, on a non-isolated workstation (T10). |
| C12 | Incremental methods scale on B2 multi-receiver workloads | Not supported in the tested domain | Every B2 workload with more than 1 receiver fell back to FULL on every frame through the preserved cos ≥ 0.2 grazing guard (T18). Only scale-r1 reused paths (T13). |
| C13 | Incremental methods reduce complete-process time against FULL | Conditional | B1 urban families without grazing fallback: FULL/method ratios 1.1–1.9. Planar/controlled families: ~0.9–1.2. All-FULL workloads, where incremental methods add overhead: B1 geometry-b1 0.90–0.95; B2 multi-receiver ~0.85–1.08 (T11). |
| C14 | HOLD-4 is an accurate cheap substitute | Contradicted | Channel NMSE 0.24–2.02. In planar cases it was not faster than FULL (T16). |
| C15 | Native coverage is a working separate capability with numerical convergence | Supported (numerical) | 27/27 completed. Convergence 3e-4 → 3e-5 (B1) and 1.7e-3 → 2.7e-4 (B2) (T17). Not physical accuracy and not accelerated by custom CUDA. |
| C16 | Coverage solver seeds provide sampling replicates | Not supported | Seed effect ~1e-14 relative (T19). Seeds are timing repeats only. |
| C17 | Results generalize to unseen cities or geographies | Not evaluated | Held-out runs change movement only, on B1/B2 and the controlled scenes. |
| C18 | Physical-world accuracy | Not evaluated | No field measurements. |
| C19 | Research novelty | Not evaluated | No literature review was performed in Phase 9. |
| C20 | A CPU/CUDA crossover or AUTO backend threshold exists | Not supported | No validated rule (figure 19). AUTO remains unavailable. |
