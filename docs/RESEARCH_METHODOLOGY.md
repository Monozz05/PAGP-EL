# Research methodology
Fresh design · Phase 0 · Hypotheses, not novelty or speedup claims

## Research question and prior work

Can reusing validated propagation topology reduce dynamic-scene computation while bounding error and recovering newly available paths?

Sionna RT's technical report describes a combination of shooting/bouncing rays, image-method refinement and duplicate elimination; radio maps use a distinct computation. It motivates separate path and coverage workloads. [Sionna RT technical report](https://nvlabs.github.io/sionna/rt/tech-report/).

Dynamic ray tracing already extrapolates multipath geometry for moving environments. Topology reuse alone is therefore not a novelty claim. [Bilibashi, Vitucci and Degli-Esposti](https://arxiv.org/abs/2205.00237). A broader literature comparison and explicit distinction from existing extrapolation/caching approaches are required before paper novelty claims.

## Initial physical scope

Start with SISO isotropic aligned antennas, fixed carrier and deterministic trajectories. First validate free-space LOS, then single planar dielectric reflection, then finite-face reflection and obstruction transitions. Extend to multiple specular bounces only after the one-bounce tests pass. Initially exclude diffuse scattering, diffraction and transmission from **both** reference and incremental methods. They are future extensions, not silently missing terms in the comparison.

Use full Sionna recomputation per authoritative frame as a numerical reference, with declared interaction depth, ray/sample budget, seed, deterministic mode, array settings, geometry, materials and frequency. The finite ray budget means this reference may also miss paths; run convergence checks and report sensitivity. It is not physical ground truth.

## Candidate method family

| ID | Algorithm | Purpose / implementation gate |
|---|---|---|
| FULL | Full Sionna recomputation every frame | Static and dynamic references implemented; Phase 2 retains a persistent scene and computes every timestamp |
| HOLD-K | Refresh every K frames; hold previous channel between refreshes | Explicit stale-channel baseline; never present stale geometry as a current valid path |
| REFIT | Cache interaction sequences; re-solve reflection points and visibility; update physical coefficients; fixed full-refresh interval | Isolates reuse value, admits missed births between refreshes |
| DISCOVER | REFIT plus budgeted candidate discovery and deduplication | Tests recovery of births; compare equal time/sample budgets |
| ADAPT | DISCOVER with risk-based per-link discovery/refresh scheduling and a hard maximum refresh interval | Hypothesis to evaluate, not an established uncertainty estimator |

For cached specular paths, retain ordered stable object/face identities. Recompute image-method reflection locations for current endpoint and surface poses; require points inside finite faces, valid reflection directions, positive segment lengths and clear segments against current EM geometry. Reject invalid topology. Refresh coefficients from current length, angles, polarization, materials and antenna response; never simply move the endpoints of a stale ray.

Custom coefficient updates need independent CPU references and agreement with Sionna under the same assumptions. Do not depend on undocumented injection of cached paths into Sionna internals. First assess supported APIs. A supported selective solve may be link/receiver-group granularity; account for scene updates, copying, scheduling and full calls. Do not call full scene recomputation “selective” to improve claims.

Candidate discovery starts conservatively with periodic full solves. Later examine visible-face candidates and targeted per-link solves, measuring missed-path energy and birth detection latency. Risk scores may combine motion, proximity to occlusion boundaries, rejected-cache fraction and age; calibrate thresholds on development scenarios only. Describe scores as heuristic until calibration demonstrates otherwise.

Ablate coefficient refresh, visibility checks (diagnostic invalid variant only), discovery, adaptive scheduling and CPU/GPU implementation. Failed/invalid variants remain labeled experimental.

## Quantities and metrics

Let b_l be the complex baseband path coefficient at carrier f_c, with absolute delay tau_l. Then H(delta_f) = sum_l b_l exp(-j 2 pi delta_f tau_l). Carrier phase is already in b_l and must not be applied twice. Keep antenna and polarization conventions fixed. Sionna documents this passband-to-baseband distinction. [Paths API](https://nvlabs.github.io/sionna/rt/api/paths.html).

- Channel NMSE = sum over links/frames/frequency bins of |H_method-H_ref|^2 divided by sum |H_ref|^2. Also report per-link/frame distributions. Zero reference energy yields null with reason; do not insert an undisclosed epsilon.
- Delay-resolved gain G_sum = sum |b_l|^2; coherent narrowband gain G_coh = |sum b_l|^2. Received power is P_tx times the explicitly chosen gain in watts. Path loss = -10 log10(G) only for declared normalized antenna conventions. Zero power has no finite dBm value; preserve zero watts with unavailable log value/reason.
- Mean delay = sum w_l tau_l / sum w_l; RMS delay spread = sqrt(sum w_l (tau_l-mean)^2 / sum w_l), w_l=|b_l|^2. No-path statistics are null. Compute errors on paired valid samples and report excluded/outage counts.
- Path precision/recall use matched transmitter/receiver and ordered interaction IDs, followed by declared geometric/delay tolerances; merge coplanar triangle identity where appropriate. Fix tolerances before held-out evaluation. Report missed reference energy in addition to counts, because weak paths can dominate count metrics.
- Reuse rate = accepted prior topologies / eligible prior topologies. Validity precision = reused paths independently confirmed valid / reused paths tested. Zero denominators are null. Report discovered births, invalidations, false acceptance and detection delay separately.
- End-to-end frame latency includes authoritative geometry update, validation, discovery, coefficient work, transfers and aggregation. Kernel duration is synchronized CUDA-event timing and is reported separately. Speedup uses paired total FULL latency / paired method latency for identical workloads, with setup/warm-up reported separately and amortized totals also shown.

Phase 0 implements only free-space CPU references and compatibility probes. No incremental method, research speedup or physical calibration is established.

## Implemented Phase 1 evidence

The static FULL engine uses deterministic Sionna RT 2.2.1, 3.5 GHz by default, one isotropic V transmitter and two configured receivers, depth two, 100,000 candidates/samples, LOS and specular reflection only. Each exported interaction is checked against its canonical triangle and specular law; delay is checked against geometric length. Controlled free-space, finite-wall image-source and opaque-blocking tests pass. Reflected amplitude has not been checked against an independent dielectric Fresnel reference; only reflection geometry, identity, length and delay are claimed here.

A 100k/200k/500k sampling pilot at one seed found eight matched paths at every budget, with common-path coefficient relative L2 differences below 0.0004 and coherent-power changes below 0.01 dB. An independent 100k worker reproduced the original coefficient set exactly. This is limited numerical stability evidence, not proof of completeness, material accuracy or field validation. See [raw pilot](phase1/sampling-20261206T132504Z/comparison.json).

## Implemented Phase 2 evidence

Eight 17-frame demonstrations provide controlled receiver motion, finite reflection validity, moving obstruction and urban multi-entity recordings. Free-space amplitude/complex coefficient/delay are checked analytically; blocker LOS is checked using independent CPU oriented-box intersection; finite-wall reflection checks use image sources and reject out-of-surface interaction points. Urban transforms are checked against loaded solver vertices and paths against current triangles. [Raw validation](phase2/validation-20261206T140205Z/validation.json).

Path correspondence uses endpoint plus ordered object/primitive topology, labels one-to-many ambiguity and retains triangulation-seam limitations. It describes observations from full recomputation only. Vehicles use homogeneous ITU metal cuboids; no measured material calibration, independent reflected-amplitude match, Doppler, traffic-law accuracy, path-completeness proof or incremental research result is claimed. See [conventions](phase2/IMPLEMENTATION.md).


## Implemented Phase 3 methods

FULL, REFIT and the explicitly approximate DISTANCE baseline are implemented. REFIT independently updates supported LOS/one-static-planar-reflection coefficients and validates current visibility; it cannot discover new births between refreshes. HOLD-K and ADAPT were subsequently implemented in Phase 5; see the later implementation section. DISCOVER was implemented in Phase 4 as described below. Exact equations, support guards, null-aware metrics and measured limitations are in phase3/ELECTROMAGNETICS.md, phase3/IMPLEMENTATION.md and phase3/MEASUREMENTS.md.

## Implemented Phase 4 methods

DISCOVER combines validated cached reconstruction with independent LOS and single-static-reflection enumeration, finite-face/current-visibility validation and the same independent coefficients. Exhaustive is the supported-model CPU reference; filtered adds conservative geometric rejection; bounded adds deterministic image-path-length ranking and an explicit reflection-attempt cap. It is not a time budget or complete physical multipath search. Restoration uses bounded observed history. Periodic FULL is optional; unsupported/uncertain candidates retain conservative fallback.

See [algorithm](phase4/IMPLEMENTATION.md), [event/accuracy definitions](phase4/METRICS.md), [grazing investigation](phase4/GRAZING.md) and [actual pilot](phase4/MEASUREMENTS.md). No grazing guard, electromagnetic gate or 1 mm matching gate was weakened. No novelty or general speedup is established.


## Phase 5 adaptive reference

ADAPT and fair ROUND_ROBIN are implemented with a shared independent discovery/EM engine. Count-based allocation, age-aware minimum service, identity-only continuation and quality/mandatory refresh separation are defined in phase5/IMPLEMENTATION.md. The frozen 79-run pilot measures negative as well as positive trade-offs; ADAPT B=6 misses more urban path-frames than equal allocation. Do not claim calibrated risk, field correctness, completeness or general speedup. The original HOLD-K semantics are implemented as an owned channel-only HOLD-4 baseline, separately exported without stale active geometry. Selective Sionna is a measured feasibility probe, not a production refinement feature. Custom incremental CUDA remains future work.


## Phase 6 continuation

Phase 6 evaluates hardware acceleration independently of method changes. Float64 CUDA visibility predicates retain CPU resolution of ambiguous cases and unchanged coefficient, boundary, grazing and scheduling semantics. Same-method CPU/CUDA and original/vectorized CPU equality are checked separately from FULL numerical comparison. Kernel speedup is not end-to-end speedup; zero custom-work cases do not receive a custom CUDA ratio. See [measured negative and positive results](phase6/MEASUREMENTS.md).


## Phase 7 continuation

Native spatial coverage is a separate noncoherent cell-average experiment with an ideal polarization-matched receiver. It is not the existing vertical-SISO point channel and is not accelerated by incremental methods. Independent cell quadrature, slab field-norm reference, power scaling, seed/sample study and authoritative vehicle snapshots establish the declared numerical scope. See phase7/MEASUREMENTS.md.


## Phase 8 scaling pilot

Keep scientific algorithms, grazing/fallback policy and numerical tolerances fixed. Compare paired backend recordings, then compare with separately recorded FULL; workers never read reference results. Separate geometry-size pairs, receiver populations, declared LOS-only ablation, and native spatial maps. Cold initialization, mandatory FULL, custom predicates, transfers and end-to-end costs remain distinct. Short non-isolated pilots support descriptive findings, not robust speedup or novelty claims. See phase8/AUDIT.md.
