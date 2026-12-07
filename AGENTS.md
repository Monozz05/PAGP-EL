# WAVE TWIN development rules

- Work only in this new project. Do not modify the previous WAVE TWIN project.
- Do not run Git or GitHub operations, create commits/branches, or publish remotely.
- Develop in verified milestones. Report results and blockers before the next major phase.
- Before replacing substantial existing production components, make a local backup with a file/hash inventory. Never delete datasets, experiments, or evidence as incidental cleanup.
- This is an independent design. Historical docs/rebuild reports are evidence of the initially empty folder, not current specifications. No rev.3.1 or old method IDs apply.
- Preserve an independent Python engine and CLI; the browser is a consumer of authoritative scene and simulation state.
- All CUDA/Sionna/Dr.Jit/CuPy initialization belongs in dedicated worker processes under the GPU lease. API imports, health checks, and test collection must not initialize CUDA.
- Use meters and local right-handed ENU coordinates. Render (E,N,U) as (E,U,-N). Use stable object/material/primitive identities and versioned, validated contracts.
- Distinguish electromagnetic geometry from visual-only decoration. Document geographic sources, licenses, and measured/estimated/unknown heights.
- Never fabricate production paths, power, telemetry, research results, or benchmarks. Test fixtures must be unmistakably labeled and segregated from research outputs.
- Validate a full-recomputation baseline before incremental algorithms. Numerical agreement is not physical-world validation. Do not claim novelty without literature evidence.
- Record seeds, solver settings, scene/config hashes, versions, warm-up, initialization, steady-state timings, and unavailable-value reasons. Separate rendering FPS from solver throughput.
- Keep coverage asynchronous and explicitly requested; cache numerical results. Never recompute high-resolution coverage automatically on every frame.
- Bound frame buffers; implement transport backpressure; dispose rendering resources. Performance presets change rendering only, never physics.
- Pin and verify compatible dependencies in isolated environments. Do not blanket-upgrade dependencies or silently substitute CPU/mock results for a failed GPU solver.
- Use existing tests plus meaningful checks for every major change. Record exact commands and actual outcomes; fix reproducible failures within the milestone.
- All core operation is local, without paid APIs, imagery services, access tokens, or external infrastructure.
- Keep documentation concise and implementation-oriented. Consult docs/DEVELOPMENT_ROADMAP.md for phase scope.
- Phase 1 canonical assets are in data/scenes and raw OSM evidence in data/raw. Never edit a scene beneath an existing scene hash; preserve/version changed scientific inputs and results.
- The static worker is the validated full-recomputation baseline. Keep its LOS/specular controls, absolute delays, carrier-baseband coefficients and primitive/source mappings intact when adding later methods.
- Use ports 8010 (API) and 5174 (development UI); other local projects may occupy 8000/5173. Never stop unrelated processes to free a port.
- Phase 2 recordings use data/dynamic-runs and schema 2.0 envelopes around unchanged Phase 0/1 scenes and frames. Preserve committed frame files, hashes and partial failed/cancelled recordings.
- Reconstruct scientific motion from the scenario clock, never browser time. Full recomputation at every timestamp is the dynamic reference; observed topology correspondence is not path reuse.
- Dynamic pause/cancel are cooperative frame-boundary requests. Do not claim an in-flight native trace is paused. Process timeout/shutdown termination must be reported separately.
- Exact replay keeps poses and paths from the same frame. Visual-only interpolation must be labeled and hide computed paths; never interpolate channels or path existence as science.
- Keep pull transport bounded, with no historical frame broadcast queue. Preserve the three-frame browser cache, two-frame response limit and 4 MiB per-frame budget unless measured evidence justifies a change.
- Preserve the Windows transient file-sharing retry around atomic metadata replacement. It does not authorize overwriting immutable scientific frames.
- Phase 3 research recordings use schema 3.0 and data/research-runs. FULL, REFIT and DISTANCE are implemented; Phase 2 schema 2.0 remains FULL-only. Preserve all earlier datasets and evidence.
- REFIT supports LOS and one static planar slab reflection, global vertical isotropic antennas, finite-face and current-obstacle validation. Moving reflectors, multibounce and numerical uncertainty require explicit FULL fallback. Never count discarded reuse attempts as output reuse.
- Serialized b already includes carrier phase. Use frequency offsets when evaluating channels; do not apply carrier phase twice. Consult docs/phase3/ELECTROMAGNETICS.md before changing coefficient conventions or tolerance gates.
- Reuse cannot discover new path births. Keep no-refresh failures and urban grazing fallback visible. DISCOVER adds independent supported static candidate search in Phase 4; adaptive scheduling/custom CUDA remain future milestones.
- Never expose paired reference recordings to the evaluated algorithm. Keep post-recording comparison separate; retain the worker read guard and test it. Null/undefined metrics require reasons.


- Phase 4 DISCOVER recordings use schema 4.0; preserve old MethodConfig hashes and schema 3.0 raw recordings. Never add discovery defaults to old hashed configurations.
- Keep exhaustive/filtered/bounded search semantics explicit. A reflection-attempt budget is not a time budget; LOS is checked separately. Safe filtering and heuristic ranking must remain distinguishable.
- Only accepted validated candidates enter active paths. Candidate diagnostics and attempts discarded before FULL must never count as committed discovery/reuse.
- Bound candidate diagnostics (64/frame), render one selected search candidate, and bound active/inactive topology history. Restoration means previously observed within retained history, not a physical-world birth claim.
- Preserve cos(incidence)>=0.2 and the 1 mm comparison gate. Phase 4 diagnosed coordinate-scaled Sionna ray offsets; no grazing expansion or empirically fitted correction was validated. Read docs/phase4/GRAZING.md before changing these guards.
- Strict FULL pairing is the default. Explicit REFIT-versus-DISCOVER is a labeled difference from an incomplete method; unmatched discoveries are not automatically invalid. Keep adjacent-event metrics evaluation-only.
- The accepted Phase 4 boundary excludes ADAPT, custom incremental CUDA, moving-reflector discovery/reuse, multibounce, diffraction, Doppler, coverage and scene expansion. Read docs/phase4/REPORT.md and stop before Phase 5 unless authorized.

## Phase 5 continuation rules

- Phase 5 was explicitly authorized after Phase 4. ADAPT and ROUND_ROBIN now use schema 5.0; old 3.0/4.0 recordings and method hashes remain immutable. Read docs/phase5/REPORT.md and IMPLEMENTATION.md before extending them.
- The scheduler uses observable state only. Reference channels/errors belong exclusively to offline evaluation; retain the worker recording-read guard. Risk is not a calibrated probability or RF power.
- Count budgets limit reflected reconstruction attempts, not mandatory validation/LOS/FULL or wall time. Retain oldest-service minimum reservation, caps, deterministic tie-breaks, null skipped-risk reasons and actual execution accounting.
- Deferred queues contain identities only; reconstruct against the current authoritative state. A moving-state search cycle is not exhaustive for one frame. Configuration changes clear scheduling state and require a fresh session.
- Mandatory uncertainty/unsupported fallback overrides risk, budget and cooldown. At most one global FULL per frame. Never count discarded tentative paths as committed reuse/discovery.
- Frozen Phase 5 policy and held-out routes are historical evaluation evidence. Do not retune on those errors and call the same scenarios unbiased held-out evaluation. The B=6 urban negative results must remain visible.
- Selective Sionna receiver management passed the limited static probe, but production selective refinement is not validated and showed little urban batch-time reduction. Keep global FULL until separately justified.
- HOLD-K means holding the previous channel, never stale geometry as active current paths. The Phase 5 executable baseline exports channel-only results separately from path-producing recordings.
- Preserve the cos(incidence)>=0.2 guard and 1 mm matching gate. No custom incremental CUDA, new physics or scene expansion was authorized in Phase 5. Stop after Phase 5; Phase 6 requires new authorization.

## Phase 6 continuation rules

- Phase 6 is explicitly authorized after Phase 5. Read docs/phase6/REPORT.md, IMPLEMENTATION.md and MEASUREMENTS.md before extending custom acceleration. Stop before Phase 7 without authorization.
- Scientific methods and execution backends are independent. Preserve the frozen ADAPT policy and its B6 urban negative result; never change budgets or ordering to manufacture hardware gains.
- Keep scalar topology/visibility and independent EM references. CUDA currently accelerates float64 segment/triangle predicates; canonical CPU ambiguity/endpoint resolution is required. No CUDA coefficients/reflection reconstruction or all-GPU pipeline is claimed.
- Preserve REFIT segment-first obstruction ordering and DISCOVER/scheduled whole-static-then-dynamic ordering. Do not globally trim endpoints or ignore entire reflection objects.
- Initialize custom CUDA only in a dedicated worker with the acquired machine GPU lease. Keep explicit stream completion before CPU consumption/FULL; no unverified CuPy/Dr.Jit zero-copy or concurrent execution.
- Bound device pools, pair capacities, static/dynamic caches and diagnostics. Device memory is additional to Sionna. Record actual completed kernel work; strict failures remain failures and explicit CPU fallback must identify its reason/backend.
- Compare same-method matched CPU/CUDA and original/vectorized CPU outputs. Keep FULL independently numerical, not physical ground truth. Include every fallback frame in complete-run metrics and disclose setup/cache/warm-up/transfer/resolution costs.
- Zero custom-work cells have no custom CUDA speedup ratio. Microbenchmark throughput and complete-frame ratios are different. AUTO remains unavailable absent a validated crossover rule.
- Preserve docs/phase1 through docs/phase5 and all prior datasets/recordings. Redirect future verification/browser outputs into the newly authorized phase. Keep local source/hash checkpoints and immutable scientific prefixes.


## Phase 7 continuation rules

- Phase 7 coverage is explicitly authorized. Read docs/phase7/REPORT.md and IMPLEMENTATION.md before extending it. Stop before Phase 8.
- Native RadioMapSolver estimates noncoherent spatial cell averages for an ideal polarization-matched receiver. Do not call them coherent vertical-SISO point channels or incremental-method acceleration.
- Keep coverage GPU imports in leased workers. Preserve independent CLI execution, bounded asynchronous queues, cancellation at native-call boundaries and immutable raw arrays. CLI and API supervisors must not own the same recording root simultaneously.
- Preserve raw linear gain. RSS is watts; convert power once. Never sum dBm values. Undefined logarithms and zero estimates have explicit meanings; no fabricated hit counts or confidence intervals.
- ENU grid rows increase north, columns east; renderer mapping is (E,U,-N). Round requested dimensions upward; use actual solver cell centers and document requested-region eligibility.
- Reject coplanar transmitters and sources on RF faces. Preserve the rejected exploratory artifacts as exclusions, not validation evidence. Preserve the validated 0.1 m transmitter-plane separation gate unless separately investigated.
- Coverage changes require fresh numerical jobs only for scientific settings. Opacity, palette, range and ground projection are display settings. Snapshot maps are locked to their recorded source state; never masquerade a static map as another playback frame.
- Outdoor masking excludes footprint-intersecting cells by analysis choice; it is not a propagation prediction. Zero-valued Monte Carlo/SBR estimates do not establish physical absence. No SINR without an explicit validated model.
- Preserve all phase1 through phase6 evidence, the Phase 5 negative result, and immutable Phase 7 completed artifacts. Use fresh IDs and timestamped verification directories.


## Phase 8 continuation rules

- Phase 8 is explicitly authorized; stop before Phase 9. Preserve the 12,583 pre-phase artifacts and the 9,138 historical subset. Use fresh outputs and the verified 321-file checkpoint; no Git/GitHub or previous-project access.
- B1 is immutable. B2 canonical ID is bengaluru-indiranagar-1200; raw OSM is under data/raw/indiranagar-b2. Central analysis is 1000 m square, RF selection 1200 m square, whole-building extent 1279 x 1278 m. The boundary sidecar corrects inherited metadata without rewriting the initial raw scene artifact.
- Solver-loaded coordinates must exactly equal expected float32 casts with a 1 mm ceiling. The change addresses representable ULP spacing beyond 512 m; it does not weaken the 1 mm path-matching gate, grazing guard or coefficients.
- Visual chunks, facade LOD, quality, fog and camera settings never alter RF geometry. Keep full building shells and stable picking identities. Report callback intervals separately from visible display FPS.
- Point-link production remains single-transmitter. Native coverage retains independently powered transmitters and noncoherent matched-receiver semantics; no interference or network claims.
- The 64 receiver / 16 vehicle contract cap is an application safety boundary, not a measured GPU hardware maximum. Preserve strict capacity errors and full fallback. No automatic backend crossover rule or retuned ADAPT is introduced.
- Do not start a normal API supervisor over CLI-owned recording roots. The phase8_readonly_server helper is GET-only and does not start/recover workers; it is for evidence/replay during CLI evaluation, not job submission.
- ASCII PLY vertex serialization casts canonical coordinates to float32 before nine-significant-digit formatting; formatting float64 first can cross float32 midpoints. Preserve the exact loaded-coordinate check and midpoint regression.

## Phase 9 continuation rules

- Phase 9 is explicitly authorized after accepted Phase 8; stop before Phase 10. Preserve the 63,187-file pre-phase inventory and the 12,583 historical subset. Verified source checkpoint: backups/before-phase9-20261207T062732Z (354 files).
- Freeze scientific source, versions, physical scenarios, method/backend settings and execution order before final or held-out evaluation. Do not retune ADAPT or weaken existing physics gates for favorable results.
- Experiments use data/experiments with isolated recording roots, immutable checksummed plans, numbered retry attempts and sealed completed artifacts. Verify compatibility and checksums before resuming; never silently restart or overwrite accepted trials.
- Statistical units are declared scenario realizations or independent run repetitions, never correlated frames. Keep timing-only repetitions distinct from physical diversity; held-out movement on B1/B2 is not held-out-city generalization.
- Keep HOLD-4 channel-only and native coverage separate from incremental point links. Preserve zero/missing/undefined metrics, negative scheduling outcomes, fallback and complete process costs.
- Redirect verification and browser outputs to docs/phase9 before running them. Do not invoke old scripts that rewrite historical evidence. Final evaluation is incomplete while required groups remain unexecuted.
- Phase 9 is complete (docs/phase9/REPORT.md); Phase 10 requires new authorization. The p9-final-v2 analysis, final tables, published figure directories and `docs/phase9/publication/p9-final-v2.json` are immutable; write any revision to fresh stamped directories and a new manifest.
- Before starting the normal API, confirm no CLI supervisor runs and all historical runs/jobs are terminal; startup recovery rewrites nonterminal ones. Recording libraries are bounded pages (offset); never return unbounded lists.

## Phase 10 continuation rules

- Phase 10 (application integration) is complete. Read docs/phase10/REPORT.md, APPLICATION_GUIDE.md and DESIGN_SYSTEM.md before changing the frontend. Phase 11 (literature, paper, publication) requires new authorization.
- The shell (frontend/src/shell) owns navigation, deep links, connection/mode state and immersive mode. Keep the legacy `?workspace=static|studio|simulation` aliases working. Immersive mode must use grid longhands, never the `grid-template` shorthand.
- `/api/app/*` is GET-only:
  - It must never initialize CUDA or start workers.
  - Library and comparison-group pages stay bounded (≤ 50).
  - Experiment facet filters apply before pagination.
- Read-only mode comes from `/api/app/status`. POST-dependent features stay disabled with an explanation. When the API is offline, show the error and never substitute placeholder data.
- Preferences (`wave-twin.preferences.v1`, under 1 KB) change rendering or interface only. They never change solver settings, RF geometry or results.
- Scientific presentation rules:
  - Quote claims verbatim from docs/phase9/CLAIMS_REGISTER.md.
  - Comparisons follow strict FULL pairing; labelled differences only where the research rules allow them.
  - Kernel ratios stay operation-level, and zero-work rows have no ratio.
  - AUTO stays unavailable. Never auto-select ADAPT.
- scripts/launch.ps1 must:
  - never change the execution policy;
  - stop only verified processes it started;
  - reuse matching servers;
  - refuse ports held by other programs;
  - refuse Simulation mode while supervisors run or `scripts/phase10_preflight.py` reports nonterminal states.
- Phase 10 evidence lives in docs/phase10 (screenshots/final manifest, performance before/after, logs). `scripts/phase10_inventory.py` verifies preservation and writes only docs/phase10.
- The browser regression suite runs real jobs and adds recordings with fresh IDs. Run it only when no CLI supervisor owns the recording roots, and count those recordings as test-created.
