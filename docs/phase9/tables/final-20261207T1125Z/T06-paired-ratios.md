# Paired run-level ratios (exact scenario hash and repeat)

Ratio >1 means the first method has larger error/time. Exploratory paired percentile bootstrap (seed 901, 4,000 resamples) only for >=5 defined pairs; zero-valued errors make a ratio undefined and are excluded with count. Not significance tests.

| Family | Metric | Ratio | Pairs | Defined | Excluded | Geometric mean | Boot. 2.5% | Boot. 97.5% | CI note |
|---|---|---|---|---|---|---|---|---|---|
| p9-physics-planar | channel_nmse | DISTANCE / REFIT | 5 | 5 | 0 | 8.142e+04 | 5.465e+04 | 1.3064e+05 |  |
| p9-physics-planar | matched_coefficient_nmse | DISTANCE / REFIT | 5 | 5 | 0 | 8.183e+04 | 5.417e+04 | 1.3193e+05 |  |
| p9-physics-free | channel_nmse | DISTANCE / REFIT | 1 | 1 | 0 | 0.9332 | undefined | undefined | Fewer than five defined independent pairs |
| p9-physics-free | matched_coefficient_nmse | DISTANCE / REFIT | 1 | 1 | 0 | 0.9332 | undefined | undefined | Fewer than five defined independent pairs |
| p9-physics-urban | channel_nmse | DISTANCE / REFIT | 5 | 5 | 0 | 2.9015e+05 | 2.6680e+05 | 3.1893e+05 |  |
| p9-physics-urban | matched_coefficient_nmse | DISTANCE / REFIT | 5 | 5 | 0 | 2.8722e+05 | 2.5894e+05 | 3.1838e+05 |  |
| p9-scheduling-0 | channel_nmse | ADAPT-b1 / RR-b1 | 5 | 5 | 0 | 1 | 1 | 1 |  |
| p9-scheduling-0 | process_wall_s | ADAPT-b1 / RR-b1 | 5 | 5 | 0 | 1.086 | 1.017 | 1.159 |  |
| p9-scheduling-0 | channel_nmse | ADAPT-b6 / RR-b6 | 5 | 5 | 0 | 1 | 1 | 1 |  |
| p9-scheduling-0 | process_wall_s | ADAPT-b6 / RR-b6 | 5 | 5 | 0 | 1.122 | 0.9622 | 1.341 |  |
| p9-scheduling-0 | channel_nmse | ADAPT-b24 / RR-b24 | 5 | 5 | 0 | 1 | 1 | 1 |  |
| p9-scheduling-0 | process_wall_s | ADAPT-b24 / RR-b24 | 5 | 5 | 0 | 1.052 | 1.016 | 1.099 |  |
| p9-scheduling-1 | channel_nmse | ADAPT-b1 / RR-b1 | 5 | 5 | 0 | 1 | 1 | 1 |  |
| p9-scheduling-1 | process_wall_s | ADAPT-b1 / RR-b1 | 5 | 5 | 0 | 0.9844 | 0.9524 | 1.027 |  |
| p9-scheduling-1 | channel_nmse | ADAPT-b6 / RR-b6 | 5 | 5 | 0 | 12.34 | 1 | 918.1 |  |
| p9-scheduling-1 | process_wall_s | ADAPT-b6 / RR-b6 | 5 | 5 | 0 | 1.025 | 0.9497 | 1.12 |  |
| p9-scheduling-1 | channel_nmse | ADAPT-b24 / RR-b24 | 5 | 5 | 0 | 0.01875 | 3.4101e-04 | 1 |  |
| p9-scheduling-1 | process_wall_s | ADAPT-b24 / RR-b24 | 5 | 5 | 0 | 1.029 | 0.9968 | 1.072 |  |
| p9-heldout-0 | channel_nmse | ADAPT-b6 / RR-b6 | 5 | 5 | 0 | 1 | 1 | 1 |  |
| p9-heldout-0 | process_wall_s | ADAPT-b6 / RR-b6 | 5 | 5 | 0 | 0.8924 | 0.7098 | 1.083 |  |
| p9-heldout-1 | channel_nmse | ADAPT-b6 / RR-b6 | 5 | 5 | 0 | 1 | 1 | 1 |  |
| p9-heldout-1 | process_wall_s | ADAPT-b6 / RR-b6 | 5 | 5 | 0 | 0.9972 | 0.9156 | 1.079 |  |
| p9-heldout-2 | channel_nmse | ADAPT-b6 / RR-b6 | 5 | 5 | 0 | 0.9056 | 0.654 | 1.136 |  |
| p9-heldout-2 | process_wall_s | ADAPT-b6 / RR-b6 | 5 | 5 | 0 | 1.024 | 0.9241 | 1.122 |  |
| p5-urban-multi-historical-reproduction | channel_nmse | ADAPT-b6 / RR-b6 | 1 | 1 | 0 | 3.97 | undefined | undefined | Fewer than five defined independent pairs |
| p5-urban-multi-historical-reproduction | process_wall_s | ADAPT-b6 / RR-b6 | 1 | 1 | 0 | 0.9881 | undefined | undefined | Fewer than five defined independent pairs |
| p5-heldout-urban-historical-reproduction | channel_nmse | ADAPT-b6 / RR-b6 | 1 | 1 | 0 | 3.995 | undefined | undefined | Fewer than five defined independent pairs |
| p5-heldout-urban-historical-reproduction | process_wall_s | ADAPT-b6 / RR-b6 | 1 | 1 | 0 | 0.896 | undefined | undefined | Fewer than five defined independent pairs |
