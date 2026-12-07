# Runtime decomposition: per-run mean of named stage totals (s)

Named stages may nest and are NOT additive; compare columns, do not sum them. Outside-frame time = process minus recorded frame totals (imports, initialization, shutdown). Conditional no-fallback frame time is secondary to complete-run time.

| Family | Method | Backend | n | Process | Outside frames | FULL (geom+trace+extract) | Visibility | Coefficients | Discovery | Risk+allocation | Authoritative state | Discarded before FULL | Median no-fallback frame s | No-fallback frames |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| p9-scale-r16 | FULL | CPU | 5 | 46.28 | 33.19 | 12.48 | 0 | 0 | 2.4601e-06 | 0 | 0.5507 | 0 | undefined | 0 |
| p9-scale-r16 | ADAPT-b6 | CPU | 5 | 45.46 | 32.27 | 12.45 | 0.08826 | 0.006322 | 0.00151 | 0 | 0.5548 | 0.133 | undefined | 0 |
| p9-scale-r16 | ADAPT-b6 | CUDA | 5 | 45.04 | 32.36 | 11.93 | 0.123 | 0.006846 | 0.001365 | 0 | 0.531 | 0.1673 | undefined | 0 |
| p9-geometry-b1 | FULL | CPU | 5 | 7.149 | 4.892 | 2.128 | 0 | 0 | 4.8400e-06 | 0 | 0.06244 | 0 | undefined | 0 |
| p9-geometry-b1 | ADAPT-b6 | CPU | 5 | 7.565 | 5.281 | 2.116 | 0.01078 | 0.002914 | 0.00146 | 0 | 0.06493 | 0.0352 | undefined | 0 |
| p9-geometry-b1 | ADAPT-b6 | CUDA | 5 | 7.955 | 5.705 | 2.076 | 0.01629 | 0.00355 | 0.001485 | 0 | 0.06193 | 0.04344 | undefined | 0 |
| p9-geometry-b2 | FULL | CPU | 5 | 54.94 | 34.01 | 19.8 | 0 | 0 | 4.8800e-06 | 0 | 1.066 | 0 | undefined | 0 |
| p9-geometry-b2 | ADAPT-b6 | CPU | 5 | 50.82 | 31.96 | 17.62 | 0.04479 | 0.003866 | 0.001689 | 0 | 1.086 | 0.07904 | undefined | 0 |
| p9-geometry-b2 | ADAPT-b6 | CUDA | 5 | 54.07 | 34.68 | 18.15 | 0.07204 | 0.004183 | 0.001623 | 0 | 1.069 | 0.1081 | undefined | 0 |
| p9-scheduling-1 | FULL | CPU | 5 | 9.091 | 5.206 | 3.542 | 0 | 0 | 8.3799e-06 | 0 | 0.187 | 0 | undefined | 0 |
| p9-scheduling-1 | ADAPT-b6 | CPU | 5 | 7.185 | 5.486 | 0.8968 | 0.2694 | 0.0349 | 0.2468 | 0.01708 | 0.1803 | 2.0016e-04 | 0.04872 | 75 |
| p9-scheduling-1 | ADAPT-b6 | CUDA | 5 | 7.688 | 6.073 | 0.8838 | 0.2236 | 0.03497 | 0.2166 | 0.01652 | 0.1626 | 2.4512e-04 | 0.04556 | 75 |
| p9-scheduling-1 | RR-b6 | CPU | 5 | 6.999 | 5.299 | 0.9218 | 0.2688 | 0.0353 | 0.2422 | 0.01691 | 0.1689 | 2.1208e-04 | 0.04747 | 75 |
| p9-heldout-3 | FULL | CPU | 5 | 175.6 | 41.95 | 126.6 | 0 | 0 | 2.5320e-05 | 0 | 6.263 | 0 | undefined | 0 |
| p9-heldout-3 | ADAPT-b6 | CPU | 5 | 179.2 | 40.65 | 129.6 | 1.145 | 0.09674 | 0.01484 | 0 | 6.439 | 1.763 | undefined | 0 |
| p9-heldout-3 | ADAPT-b6 | CUDA | 5 | 173.6 | 40.09 | 124.6 | 1.397 | 0.1018 | 0.01512 | 0 | 6.241 | 2.035 | undefined | 0 |
