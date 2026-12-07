# Phase 5 implementation

The CPU ADAPT reference and ROUND_ROBIN share the existing canonical surfaces, reconstruction, finite-face checks, visibility, 0.1 m finite-slab coefficients and LOS discovery. There is no new electromagnetic formula or custom CUDA implementation. The Sionna FULL callback still runs in an owned, GPU-leased worker. Numerical agreement is not field validation.

## Methods and budget

FULL, REFIT, DISTANCE and DISCOVER retain their prior definitions and configuration hashes. ROUND_ROBIN and ADAPT use research envelope 5.0 and SchedulerConfig; only receiver allocation differs for otherwise matched policies. ROUND_ROBIN gives additional attempts to the least-allocated eligible receiver. ADAPT gives the next extra attempt to maximum R/(allocated+1), with deterministic rotating ID ties. A global count B limits reflected candidate reconstruction attempts, including duplicates. It is not a time budget. Filtering/enumeration, cached-path validation, LOS and FULL are outside B and explicitly accounted for.

HOLD-K is implemented separately in scripts/phase5_auxiliary.py: its own FULL session solves frames 0,4,8,12,16; between solves it holds the previous complex channel components and absolute delays. It does not manufacture current geometry or enter active-path replay. The channel-only export has less validation/serialization work than path-producing methods, so report its latency scope separately. It is an executable research baseline, not a workstation path method.

## Observable risk

Each normalized feature is clipped to [0,1]. R=sum(w*f)/sum(w); nonnegative weights are configurable. All-zero weights yield zero, with minimum service still active. The uniform-risk ablation forces the decision score to one; component diagnostics retain the underlying weighted feature contributions and therefore need not sum to the overridden score. Missing required scalar input normalizes conservatively to one; nonfinite values/invalid scales raise. Frames that bypass search have null scores with reasons, not artificially zero risk. Feature extraction has no reference-reader or comparison input.

| Feature | Definition and default saturation |
|---|---|
| motion | max(receiver displacement, largest transmitter displacement) since previous frame / 1 m |
| full_motion | receiver displacement since owned FULL / 5 m |
| turn | (1-cos(previous,current displacement))/2; zero if either displacement is negligible |
| obstacle | max obstacle displacement/[1+receiver distance/10 m], divided by 1 m |
| churn | absolute validated path-population count change / max(1,previous count), or observed LOS flip, whichever larger |
| boundary | max(1-distance from current reflection point to connected-face boundary/0.5 m,0) |
| incidence | max((0.5-abs(direction dot normal))/0.3,0), clipped; cannot override cos(theta)>=0.2 |
| age | frames since allocated reflection service / 4 |
| backlog | pending currently eligible surface identities / total static pair identities |
| refresh_age | frames since FULL / maximum refresh age (12) |

Weights: 2,1,0.5,2,2,1,1,1,0.5,0.5 in table order. No expensive unseen-ray visibility predictor or calibrated probability is claimed. Motion scales are per recorded frame, so changing the clock changes their meaning. FULL path IDs and canonical cache IDs use different namespaces; churn deliberately compares population counts, not raw identifiers. Boundary/incidence apply only to currently valid cached reflections. The score omits potential power-change and invalidated-surface features rather than inventing measurements.

## Fairness and continuation

Reserve up to one attempt per receiver with pending eligible candidates, capped by queue length and maximum allocation (16). If B is insufficient, serve oldest last-service frame first, with frame-rotated sorted IDs breaking ties. Redistribution uses risk weights or equal allocation. For positive B, continuously eligible receivers get rotating attention; B=0 provides no possible service guarantee and is reported as insufficient. Mandatory FULL interruptions and receivers without eligible reflection candidates are outside that guarantee. Raw service age can therefore reach 16 in LOS-only/grazing cases without indicating unfair allocation. FULL is separately reported and does not reset reflection-search service age.

A bounded set of (transmitter,surface) identities per receiver continues each search cycle. Every frame re-filters identities against current endpoints; selected identities are reconstructed, visibility-checked and electromagnetically evaluated against the current state. No old vertices, coefficients or visibility flags live in a deferred queue. Once pending work is exhausted, the next frame starts a new cycle. A surface rejected earlier in a cycle that becomes eligible later can wait until the next cycle: this is an explicit source of birth latency. Cycle completion across moving states is never single-frame exhaustiveness. Diagnostics record cycle start, remaining identities, completed cycles, oldest pending-cycle age, allocations and selected identities (up to 64). Catalogue/scenario/config mutation clears queues/cache and requires a new session. Scenario receiver and catalogue size bound memory; no historical geometry queue is introduced.

## Refresh and provenance

Immediate initialization, explicit/periodic requests, unsupported configurations/cache, and known uncertainty bypass discretionary search. Current cached paths are validated even with zero risk or zero B. LOS is independently checked. Default quality safeguards are maximum FULL age 12 and score >=0.65 for two consecutive searched frames, with four-frame cooldown after any FULL. Cooldown never suppresses mandatory fallback. The maximum-age guard remains enabled in the no-sustained-risk-refresh ablation. Late uncertainty/capacity failure replaces all tentative paths with one FULL result; discarded work is timed and never counted as committed reuse/discovery.

Scheduler refresh_kind distinguishes mandatory/quality/both. The legacy discovery search-skipped prefix `mandatory_full` means the shared engine already decided FULL; consult scheduler.refresh_kind for its Phase 5 classification. At most one FULL per frame. Candidate counts are distinct from actual CPU/Sionna/end-to-end elapsed time.

## Timing and rendering

Risk extraction/scoring, allocation, candidate ranking, continuation maintenance, catalogue filtering and history updates have explicit timers. scheduler_candidate_filtering includes identity-queue enumeration and current conservative filtering. scheduled_search_total contains the shared LOS/reflection stages; discovery_total also includes cache insertion. Engine, compute/write and end-to-end totals are nested, not additive. Discarded-work is an explanatory subtotal. Missing stage timers on skipped frames mean no execution, not an unavailable GPU measurement. FULL synchronizes Dr.Jit; these host times are not CUDA-event kernel telemetry.

The API stays CPU-only. History charts are explicit reads of terminal recordings, bounded to 240 compact points, rather than an automatic frame broadcast. Existing three-frame browser cache, two-frame response and 4 MiB frame limits remain. Strict FULL comparison is default; explicit REFIT/DISCOVER/ROUND_ROBIN versus ADAPT comparisons are labelled incomplete-method differences. Risk rings use blue/gold/purple with text thresholds and gray nulls; paths are neutral in risk mode, while existing provenance/kind/gain/delay modes remain. One active legend, one selected candidate surface, collapsed advanced policy and scheduler panels keep the central city clear.

## Scientific limits

Preserve cos(theta)>=0.2, 1 mm path matching and Phase 3 numerical gates. Original grazing workload still requires global FULL every frame, with no independent grazing reuse. No moving-reflector discovery/reuse, multibounce, diffraction, scattering, transmission, Doppler, coverage, new geography or novelty claim. A count-based scheduler need not improve wall time or recover all births. See MEASUREMENTS.md for the negative urban result.
