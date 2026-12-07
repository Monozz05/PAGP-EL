# WAVE TWIN — Implementation matrix
Date: 2026-12-06. Scope: the supplied folder, which had zero entries before this audit.

Status meanings: **VERIFIED** = executed tests or inspected reproducible evidence; **IMPLEMENTED BUT UNVERIFIED** = code exists without adequate correctness evidence; **PARTIAL** = incomplete code; **MISSING** = implementation absent from this folder; **BROKEN** = reproducible implementation failure.

“MISSING” below means unavailable in this folder, not absent from the user's original project. No scientific subsystem can be classified VERIFIED, PARTIAL or BROKEN without its implementation. Method IDs alone do not define their algorithms.

| Component | Status | Evidence / verification required |
|---|---|---|
| M0 full-recomputation reference | MISSING | No integration. Recover exact reference configuration; Sionna output is a simulation reference, not physical ground truth. |
| M1 | MISSING | Recover rev.3.1 definition, implementation and matching-reference tests. |
| M2 | MISSING | Same requirement; do not infer behavior from ID. |
| M3 | MISSING | Same requirement. |
| M4a | MISSING | Same requirement. |
| M4b | MISSING | Same requirement. |
| M4c | MISSING | Same requirement. |
| U0 | MISSING | Recover uncertainty definition and validation. |
| U1 | MISSING | Recover uncertainty definition and validation. |
| Topology cache and reuse | MISSING | Need identity/lifetime rules and path birth/death evidence. |
| LOS/reflection geometry validation | MISSING | Need NumPy references, degeneracy handling and numerical tests. |
| Physics-aware coefficient updates | MISSING | Need equations, units, material/frequency semantics and comparisons. |
| Candidate discovery / selective refinement | MISSING | Need discovery, invalidation and selective-Sionna behavior tests. |
| Refresh safeguards / uncertainty scheduling | MISSING | Need triggers, budgets and full-refresh guarantees. |
| CUDA kernels / CuPy integration | MISSING | Need kernels, CPU equivalence tests and worker-owned execution. |
| Worker lifecycle / GPU lease | MISSING | Need process, crash, cancellation, release and concurrent-ownership tests. |
| Independent research CLI | MISSING | Need frontend-free invocation and deterministic output contract. |
| E1, E2, E3, E4, E5, E6 | MISSING | Definitions and stored experiment outputs absent. |
| Reference matching, seeds, warm-up, INIT, nulls | MISSING | Recover rev.3.1 rules and test export/aggregation semantics. |
| Backend API / WebSocket / data contracts | MISSING | Need schema validation and version/sequence tests. |
| Authoritative street-canyon, B1, B2 geometry | MISSING | Need source meshes, coordinate frames, bounds and materials. |
| Bengaluru provenance / heights | MISSING | Need footprint licenses and per-height measured/inferred/unknown attribution. |
| Vehicles, receivers, ray lifecycle and replay | MISSING | Need engine frame records and frame-consistent visualization tests. |
| Coverage jobs / numerical cache / texture display | MISSING | Need genuine solver output, selected-frame keys and async lifecycle. |
| Workstation UI / renderer / presets | MISSING | No components or manifest available to retain or replace. |
| Environment inventory diagnostic | VERIFIED (execution only) | phase0_probe.py ran successfully; JSON contains management and metadata observations. No solver validation implied. |

There are no existing tests to count and no research output to validate. The applicable retain/repair/replace policy is: preserve recovered scientific code and data; test before changing; repair demonstrated defects; evaluate frontend replacement using the same authoritative scene. No removal decision is justified.

