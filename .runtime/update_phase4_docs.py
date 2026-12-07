from pathlib import Path

def update(name, replacements=(), addition=''):
    p=Path(name); s=p.read_text(encoding='utf-8')
    for a,b in replacements: s=s.replace(a,b)
    p.write_text(s+addition,encoding='utf-8')

p=Path('README.md');s=p.read_text(encoding='utf-8');a=s.index('**Current milestone:');b=s.index('\n',a)
s=s[:a]+'''**Current milestone: Phase 4 - independent topology-aware discovery.** DISCOVER adds exhaustive, conservatively filtered and budgeted LOS/static single-reflection search to validated reuse. The workstation provides genuine discovery/restoration provenance, candidate inspection and strict paired comparison. Open `/?workspace=research`. [Phase 4 report](docs/phase4/REPORT.md), [measurements](docs/phase4/MEASUREMENTS.md), [screenshots/playback](docs/phase4/SCREENSHOTS.md). Adaptive scheduling, custom incremental CUDA and coverage remain future work.'''+s[b:]
p.write_text(s,encoding='utf-8')
update('README.md', [('# Phase 3 research workspace','# Research workspace'),('and [measured pilots](docs/phase3/MEASUREMENTS.md). Phase 3 scope does not include candidate discovery.','and [measured pilots](docs/phase3/MEASUREMENTS.md) remain historical evidence. Phase 4 adds DISCOVER; see its report for exact reproduction commands.')])
update('docs/PROJECT_SPECIFICATION.md', [('2026-12-06 · Phase 3','2026-12-07 · Phase 4'),('Coverage, candidate discovery and adaptive scheduling remain future work.','Phase 4 adds independent LOS and static single-reflection DISCOVER, bounded search, restoration history and comparison metrics; see [Phase 4 evidence](phase4/REPORT.md). Coverage, adaptive scheduling and custom incremental CUDA remain future work.')])
update('docs/RESEARCH_METHODOLOGY.md',[('HOLD-K, DISCOVER and ADAPT remain planned.','HOLD-K and ADAPT remain planned. DISCOVER was implemented in Phase 4 as described below.')],'''
## Implemented Phase 4 methods

DISCOVER combines validated cached reconstruction with independent LOS and single-static-reflection enumeration, finite-face/current-visibility validation and the same independent coefficients. Exhaustive is the supported-model CPU reference; filtered adds conservative geometric rejection; bounded adds deterministic image-path-length ranking and an explicit reflection-attempt cap. It is not a time budget or complete physical multipath search. Restoration uses bounded observed history. Periodic FULL is optional; unsupported/uncertain candidates retain conservative fallback.

See [algorithm](phase4/IMPLEMENTATION.md), [event/accuracy definitions](phase4/METRICS.md), [grazing investigation](phase4/GRAZING.md) and [actual pilot](phase4/MEASUREMENTS.md). No grazing guard, electromagnetic gate or 1 mm matching gate was weakened. No novelty or general speedup is established.
''')
update('docs/ARCHITECTURE.md',addition='''
## Phase 4 extension

`discovery.py` contains the deterministic static surface catalogue and exhaustive/filtered/bounded search. The existing engine validates continuing cache entries and inserts independently accepted discoveries. Static visibility arrays are reused; moving arrays remain current. `discovery_metrics.py` is strictly post-recording evaluation and is not imported by workers. Optional catalogue inspection is CPU-only. The same leased worker, local storage and bounded frame transport are retained. Research library pages are capped at 100 records; older records are explicitly requested. See [implementation and timing boundaries](phase4/IMPLEMENTATION.md).
''')
update('docs/DATA_CONTRACTS.md',addition='''
## DISCOVER envelopes (4.0)

`DiscoverConfig` extends the method union without changing old hashed MethodConfig fields. New DISCOVER runs/frames use 4.0; existing 3.0 recordings remain readable and immutable. DiscoveryStats records mode, considered/filtered/attempted/visible/accepted/duplicate/rejected counts, truncation, skipped/discarded work, bounded diagnostics and history evictions. PathAudit optionally adds first-observed/last-active/discovery-frame/type/rank; independent committed discoveries have `state=discovered`, validated geometry and NumPy coefficient provenance. FULL refresh counts remain separate.

FrameComparison adds explicit reference kind (FULL by default; REFIT permitted only against DISCOVER), discoveries/restorations, apparent reference births/misses, null-aware precision/recall, search timing and truncation. `SurfaceCatalogueData` exposes authoritative face identity/primitives/normal/AABB for optional selected-candidate inspection. See [precise metrics](phase4/METRICS.md). Regenerate schemas with the existing export-contracts and npm contracts commands; do not rewrite old raw recordings.
''')
update('docs/DEVELOPMENT_ROADMAP.md',[('The current request authorizes Phase 3 and ends at its report. No further milestone has been started.','Phase 3 was accepted. The current authorization is Phase 4, stopping before Phase 5.'),('The next milestone should investigate candidate discovery on controlled birth cases and address grazing/reflection support before adaptive scheduling or custom CUDA acceleration. No later phase has been started.','Phase 4 subsequently implemented candidate discovery and characterized grazing discrepancies; see phase4/REPORT.md.')],'''
## Phase 4 completion and recommended next milestone

Independent LOS/reflection discovery, conservative filtering, deterministic bounded search, bounded restoration history, candidate inspection and paired event metrics are implemented and evaluated. The 67-run pilot includes 1,139 frames, three alternating repeats for two workloads and a frozen held-out urban trajectory. The grazing guard remains unchanged. See [Phase 4 report](phase4/REPORT.md).

Recommended Phase 5, not started: design and validate adaptive refresh/search policies against the frozen exhaustive/FULL references; then benchmark batched visibility/finite-face kernels against this CPU reference before deciding whether custom CUDA pays off. Preserve adverse grazing/budget-zero cases and separate transfer/setup costs. No implementation of Phase 5 is authorized by this report.
''')
update('docs/EXPERIMENTS.md',[('The current tests are compatibility and software correctness checks, not the experiment families above.','The initial Phase 0 tests were compatibility and software correctness checks, not the experiment families above.')],'''
## Phase 4 pilot evidence

[67 runs / 1,139 frames](phase4/validation-20261206T181430Z/validation.json) cover five controlled birth/restoration cases, coplanar seam, two-receiver motion, urban LOS, adverse urban grazing and development/held-out urban reflections. FULL, REFIT off/K4, DISCOVER exhaustive/filtered/K4 and bounded budgets 0/1/8 are included. Two scenarios have three alternating main-method repeats. No held-out parameter tuning was performed. The held-out trajectory shares the same urban scene and is not an independent-city test. Event recovery, accuracy, per-component costs and variability are in [measurements](phase4/MEASUREMENTS.md); negative cases remain visible. This is a manageable pilot, not a publication-scale ablation or physical validation.
''')
update('docs/ENVIRONMENT.md',addition='''
## Phase 4 environment

The existing pinned Windows environment runs DISCOVER with NumPy CPU candidate search and Sionna CUDA FULL initialization/fallback. No packages were added or upgraded. Actual physics, baseline, 67-run discovery, software and Chrome evidence is linked from [Phase 4 report](phase4/REPORT.md). API imports and catalogue inspection remain CPU-only; the worker retains the GPU lease and reference-file read guard. Custom incremental CUDA, offline nvcc/MSVC and LLVM CPU tracing remain unimplemented/unverified. The browser and solver GPU adapters are recorded independently.
''')
