# Demonstration guide

Open **Overview → Demonstrations** (`/?workspace=demos`).

Each card checks first that its recording exists and is completed:
- library search for runs and maps;
- `/api/scenes` for scenes;
- `/api/experiments` and the publication index for results.

A card shows "Recording available" before offering **Open**. A missing recording is reported, and nothing is substituted. No card starts a computation. All 11 cards passed this check in the Phase 10 browser test (`e2e/shell.spec.ts`).

| # | Demonstration | Opens | Evidence | What to point out |
|---|---|---|---|---|
| 1 | B1 Indiranagar scene | Scene Studio, B1 | `bengaluru-indiranagar-300` | Material, height source (37 from levels, 160 default, 0 tagged) and stable identities |
| 2 | B2 aerial overview | Scene Studio, B2, top camera | `bengaluru-indiranagar-1200` | 3,157 buildings and 41,406 RF triangles. Visual chunks and quality never change RF geometry. |
| 3 | B2 street level | Scene Studio, B2, street camera | same scene | Camera modes, Fit/Reset, immersive view (Esc exits) |
| 4 | Recorded static B2 solve | Scene Studio, B2, run | `p8-b2-static-verified` | LOS/reflected paths, absolute delays, source primitives |
| 5 | Dynamic replay at a B2 intersection | Simulation Lab, dynamic | `p8-b2-intersection-recorded` | Playback replays recorded frames; interpolation is visual-only and hides paths |
| 6 | LOS blockage and restoration | Simulation Lab, research | `p3-los-obstruction-refit-k4-20261206T164652Z` (reference `…full-20261206T164652Z`) | Validation failures and refresh frames labelled as FULL fallback |
| 7 | Reflection birth found by DISCOVER | research | `p4-p4-reflection-entry-discover-k4-r0-20261206T181430Z` | Bounded candidate diagnostics; only validated candidates become paths |
| 8 | B1 urban reflections with REFIT | research | `p3-urban-reflections-refit-k4-20261206T164652Z` | Reused against recomputed paths; the grazing guard forces FULL |
| 9 | ADAPT scheduling on B1 urban routes | research | `p5-p5-urban-multi-adapt-b6-r0-20261206T190810Z` | Risk is a scheduling score. ADAPT is not better overall (C7: urban B6 was worse). |
| 10 | B2 multi-transmitter coverage map | Coverage | `p8-coverage-multi-20261207T053548Z` (5 m cells, 2 transmitters) | Display settings never recompute; noncoherent cell averages; zero cells do not prove absence |
| 11 | Final evaluation results | Results | `p9-final-v2` publication | Findings with claims, figures and tables. Kernel speedups are operation-level (C10); application latency was not reduced (C11). |

## Read-only notes

Cards 6–9 name a FULL reference. On the evidence server the recording opens, but the per-frame overlay against FULL needs the normal API because it is computed by POST. The card states this.

## Suggested ten-minute route

1. Overview
2. Card 2 → Street → immersive view
3. Card 5 (play, then step frames)
4. Card 7
5. Method Comparison: the LOS blockage group (strict pairing; a DISTANCE reference is rejected)
6. Card 10
7. Results → CPU and custom CUDA
8. GPU Profiler

Caveats to repeat:
- FULL is a numerical reference, not field truth.
- No physical-world accuracy, unseen-city generalization or novelty is claimed.
