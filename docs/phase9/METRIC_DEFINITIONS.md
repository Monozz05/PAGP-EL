# Metrics and scopes

For baseband offsets `[-10, -5, 0, 5, 10] MHz`, evaluate `H(df) = sum_p b_p exp(-j 2 pi df tau_p)`. Serialized `b` already contains carrier phase. Never apply it twice.

Run channel NMSE is the sum of squared channel differences over all frames, links and offsets divided by the corresponding sum of FULL channel energy. It is not the average of per-frame NMSE ratios. Matched-coefficient NMSE uses only uniquely matched paths and must be reported alongside missing/additional paths and all-path NMSE. A zero denominator produces null with a reason.

Topology identity precedes the unchanged 1 mm geometric matching gate. Precision/recall here mean agreement with a finite-budget numerical reference; additional method paths are not automatically physically invalid. Apparent births and restoration episodes use adjacent reference frames, with recovery limited to the same reference episode. Unrecovered episodes have null delay, never zero delay.

Complete process time includes launch, imports, initialization, all incremental work, all FULL fallback, serialization and shutdown. A dedicated waiter observes process exit independently of telemetry polling. It remains an OS scheduling observation, not a hardware clock measurement. First-frame and subsequent-frame totals are separate. Named stage timers may nest and must not be summed into an artificial total.

GPU monitoring is device-wide. Worker RSS is sampled, not a guaranteed memory peak. Browser FPS is not simulation throughput. CUDA comparisons require identical scenario, repeat and method plus output/decision equality checks. A zero-custom-work cell cannot establish custom-kernel speedup.

Paired ratios and speed:

- Paired ratios use the exact scenario sha256 and repeat index.
- FULL/method time ratios greater than 1 mean the method's complete process was faster.
- CPU/CUDA ratios are computed only where the pair performed custom-kernel work.
- Kernel microbenchmark ratios use the median CUDA call wall time, including transfers, against optimized CPU. One-time context and NVRTC costs are excluded.

Discovery events: an episode recovered on its first reference frame has delay 0. An unrecovered episode has undefined delay and is counted separately.

Coverage:

- Coverage reports native linear gain per cell over outdoor cells. Cells intersecting building footprints are excluded as an analysis choice.
- Convergence is the relative squared difference against the 1 M-sample estimate with the same seed.
- Seed spread is the mean per-cell seed variance divided by the mean energy.
- Positive and zero cell counts are reported as observed. Zero estimates are not treated as physical absence.

HOLD-4 channel NMSE uses the same pooled-energy definition and offsets as the matrix.
