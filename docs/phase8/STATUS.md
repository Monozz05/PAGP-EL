# Phase 8 status

Complete and verified on 7 December 2026. Phase 9 has not begun.

B2 is a genuine cached OpenStreetMap Bengaluru scene: 3,157 buildings, 562 road segments, 41,406 RF triangles, 13,676 additional visual surface triangles and 19,818 connected planar RF surfaces. Whole-building extent is 1279 x 1278 m; the central analysis region is 1 km square. Rebuilding from cached geography reproduces the physical scene and object metadata exactly. B1 remains intact.

Completed: spatially chunked R3F city, facade detail visibility, scaled cameras, scene selection and disposal, expanded validated motion workloads, intersection and obstruction recordings, unchanged conservative research methods on B2, CPU/CUDA scaling, million-cell native coverage, two-transmitter maps, locked moving snapshots, live job responsiveness, cache reuse and recovery checks.

- Software: 176 Python tests, 44 frontend tests, lint, types, dependency consistency and production build pass. See [final verification](verification-20261207T060509Z/verification.json).
- Browser: all 28 distinct checks pass across the full run and corrected targeted reruns; no skips. See [per-test evidence](browser-final-summary.json) and [verification ledger](VERIFICATION.md).
- Numerical: 23 CPU/CUDA pairs / 115 matched frames have zero differences in checked scientific outputs. Independent catalogue and predicate checks pass. Short pilots retain all FULL fallback and slower-GPU cases.
- Capacity: 64 receivers / eight vehicles tested; 64/16 are application caps, not measured hardware maxima. Native maps through 1,000,000 cells completed.
- Visuals: 25 actual numbered screenshots inspected; actual replay WebM decoded and inspected. See [visual evidence](SCREENSHOTS.md).
- Integrity: 12,583 pre-phase artifacts and the 9,138-file historical subset unchanged; all 321 checkpoint files verified. See preservation-verification.json and source-inventory.json.

No unresolved blocker remains for the tested Phase 8 scope. Limitations remain substantial: estimated heights/materials, finite boundaries, mostly mandatory reflective FULL fallback, stochastic coverage, short pilots, expensive scene initialization, no field calibration, no general GPU crossover and no claimed 128-256-receiver capacity. These are recorded rather than hidden.

Read [the report](REPORT.md) for measurements, sources, scope and exact launch/reproduction commands. The recommended next milestone is separately authorized application refinement and longer controlled evaluation of setup costs and fallback; no Phase 9 implementation was started. No Git/GitHub or previous-project changes were used.
