# Unchanged custom CUDA visibility microbenchmark (median of repetitions)

Device NVIDIA GeForce RTX 3060 Laptop GPU; float64; block 128; one-time initialization excluded from rows (cuda_context 2.485 s, nvrtc_compile_or_cache_load 0.2878 s). Microbenchmark of attempt a002 (a001 failed before measurement); not complete-frame speedup.

| Scene | Triangles | Segments | Pairs | Reps | Warm-ups | Kernel s | H2D s | D2H s | CUDA call wall s | Optimized CPU s | CPU/CUDA | Categorical mismatches | Geometry bytes | Pool bytes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Indiranagar | 2510 | 0 | 0 | 7 | 2 | undefined | undefined | undefined | 7.0012e-07 | 1.2000e-06 | undefined | 0 | 180720 | 180736 |
| Indiranagar | 2510 | 1 | 2510 | 7 | 2 | 4.0960e-05 | 3.7920e-05 | 4.4864e-05 | 1.6990e-04 | 2.2930e-04 | 1.35 | 0 | 180720 | 183808 |
| Indiranagar | 2510 | 8 | 20080 | 7 | 2 | 7.1680e-05 | 4.5056e-05 | 2.8672e-05 | 2.0800e-04 | 0.001364 | 6.556 | 0 | 180720 | 204800 |
| Indiranagar | 2510 | 32 | 80320 | 7 | 2 | 1.8944e-04 | 5.9392e-05 | 4.9152e-05 | 4.2670e-04 | 0.005605 | 13.14 | 0 | 180720 | 285184 |
| B2 | 41406 | 0 | 0 | 7 | 2 | undefined | undefined | undefined | 7.0012e-07 | 1.1001e-06 | undefined | 0 | 2981232 | 3266560 |
| B2 | 41406 | 1 | 41406 | 7 | 2 | 1.1981e-04 | 4.5056e-05 | 4.5056e-05 | 2.7880e-04 | 8.8800e-04 | 3.185 | 0 | 2981232 | 3266560 |
| B2 | 41406 | 8 | 331248 | 7 | 2 | 5.7958e-04 | 8.2816e-05 | 1.5379e-04 | 9.3630e-04 | 0.004814 | 5.142 | 0 | 2981232 | 3597824 |
| B2 | 41406 | 32 | 1324992 | 7 | 2 | 0.002082 | 8.4832e-05 | 5.2717e-04 | 0.002894 | 0.02162 | 7.472 | 0 | 2981232 | 4922880 |
