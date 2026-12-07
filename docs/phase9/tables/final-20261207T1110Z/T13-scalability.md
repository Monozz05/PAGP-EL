# Receiver-population and B1/B2 scalability (complete workers)

Population cells are exact receiver subsets of one 64-receiver realization (timing repeats at r16/n=5). Device memory is sampled device-wide; RSS is launcher-sampled, not a peak.

| Realization | Scene | Receivers | Vehicles | Method | Backend | n | Frames | Process s mean | Process s SD | First frame s | Steady frame s | Outside-frame s | FULL calls | Channel NMSE mean | Max sampled GPU MB (device-wide) | Max sampled worker RSS B | Max custom buffer B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| p9-scale-r1 | B-1200 | 1 | 8 | FULL | CPU | 1 | 5 | 55.92 | undefined | 3.728 | 2.255 | 43.17 | 5 | 0 | 221 | 4.4237e+06 | 0 |
| p9-scale-r1 | B-1200 | 1 | 8 | ADAPT-b6 | CPU | 1 | 5 | 39.81 | undefined | 3.558 | 0.2381 | 35.3 | 1 | 3.8105e-06 | 221 | 4.4237e+06 | 0 |
| p9-scale-r1 | B-1200 | 1 | 8 | ADAPT-b6 | CUDA | 1 | 5 | 41.62 | undefined | 3.022 | 0.2064 | 37.77 | 1 | 3.8105e-06 | 225 | 4.4155e+06 | 3.0711e+06 |
| p9-scale-r4 | B-1200 | 4 | 8 | FULL | CPU | 1 | 5 | 44.31 | undefined | 2.908 | 2.301 | 32.2 | 5 | 0 | 255 | 4.4196e+06 | 0 |
| p9-scale-r4 | B-1200 | 4 | 8 | ADAPT-b6 | CPU | 1 | 5 | 50.27 | undefined | 3.21 | 2.756 | 36.04 | 5 | 0 | 259 | 4.4278e+06 | 0 |
| p9-scale-r4 | B-1200 | 4 | 8 | ADAPT-b6 | CUDA | 1 | 5 | 52.14 | undefined | 4.209 | 2.709 | 37.1 | 5 | 0 | 259 | 4.4196e+06 | 3.0711e+06 |
| p9-scale-r8 | B-1200 | 8 | 8 | FULL | CPU | 1 | 5 | 44.83 | undefined | 3.682 | 2.39 | 31.58 | 5 | 0 | 255 | 4.4319e+06 | 0 |
| p9-scale-r8 | B-1200 | 8 | 8 | ADAPT-b6 | CPU | 1 | 5 | 43.84 | undefined | 3.105 | 2.28 | 31.62 | 5 | 0 | 259 | 4.4483e+06 | 0 |
| p9-scale-r8 | B-1200 | 8 | 8 | ADAPT-b6 | CUDA | 1 | 5 | 48.37 | undefined | 3.469 | 2.51 | 34.86 | 5 | 0 | 259 | 4.4155e+06 | 3.0711e+06 |
| p9-scale-r16 | B-1200 | 16 | 8 | FULL | CPU | 5 | 5 | 46.28 | 2.149 | 3.299 | 2.449 | 33.19 | 5 | 0 | 255 | 4.4524e+06 | 0 |
| p9-scale-r16 | B-1200 | 16 | 8 | ADAPT-b6 | CPU | 5 | 5 | 45.46 | 1.54 | 3.129 | 2.514 | 32.27 | 5 | 0 | 259 | 4.4483e+06 | 0 |
| p9-scale-r16 | B-1200 | 16 | 8 | ADAPT-b6 | CUDA | 5 | 5 | 45.04 | 0.6287 | 2.923 | 2.439 | 32.36 | 5 | 0 | 259 | 4.4524e+06 | 3.0711e+06 |
| p9-scale-r32 | B-1200 | 32 | 8 | FULL | CPU | 1 | 5 | 47.27 | undefined | 3.239 | 2.512 | 33.98 | 5 | 0 | 319 | 4.4114e+06 | 0 |
| p9-scale-r32 | B-1200 | 32 | 8 | ADAPT-b6 | CPU | 1 | 5 | 45.03 | undefined | 3.113 | 2.508 | 31.88 | 5 | 0 | 319 | 4.4196e+06 | 0 |
| p9-scale-r32 | B-1200 | 32 | 8 | ADAPT-b6 | CUDA | 1 | 5 | 46.04 | undefined | 3.198 | 2.565 | 32.59 | 5 | 0 | 323 | 4.4237e+06 | 3.0711e+06 |
| p9-scale-r64 | B-1200 | 64 | 8 | FULL | CPU | 1 | 5 | 49.42 | undefined | 3.609 | 2.818 | 34.53 | 5 | 0 | 387 | 4.4196e+06 | 0 |
| p9-scale-r64 | B-1200 | 64 | 8 | ADAPT-b6 | CPU | 1 | 5 | 46.95 | undefined | 3.255 | 2.897 | 32.11 | 5 | 0 | 383 | 4.4524e+06 | 0 |
| p9-scale-r64 | B-1200 | 64 | 8 | ADAPT-b6 | CUDA | 1 | 5 | 52.09 | undefined | 4.011 | 3.795 | 32.9 | 5 | 0 | 387 | 4.4524e+06 | 3.0711e+06 |
| p9-geometry-b1 | B-300 | 4 | 2 | FULL | CPU | 5 | 9 | 7.149 | 0.2691 | 0.5665 | 0.2113 | 4.892 | 9 | 0 | 221 | 4.4442e+06 | 0 |
| p9-geometry-b1 | B-300 | 4 | 2 | ADAPT-b6 | CPU | 5 | 9 | 7.565 | 0.3952 | 0.5702 | 0.2142 | 5.281 | 9 | 0 | 383 | 4.4810e+06 | 0 |
| p9-geometry-b1 | B-300 | 4 | 2 | ADAPT-b6 | CUDA | 5 | 9 | 7.955 | 0.7039 | 0.5545 | 0.212 | 5.705 | 9 | 0 | 255 | 4.4524e+06 | 1.8756e+05 |
| p9-geometry-b2 | B-1200 | 4 | 2 | FULL | CPU | 5 | 9 | 54.94 | 6.501 | 2.921 | 2.251 | 34.01 | 9 | 0 | 259 | 4.4483e+06 | 0 |
| p9-geometry-b2 | B-1200 | 4 | 2 | ADAPT-b6 | CPU | 5 | 9 | 50.82 | 1.492 | 2.569 | 2.036 | 31.96 | 9 | 0 | 259 | 4.4278e+06 | 0 |
| p9-geometry-b2 | B-1200 | 4 | 2 | ADAPT-b6 | CUDA | 5 | 9 | 54.07 | 6.107 | 2.733 | 2.083 | 34.68 | 9 | 0 | 259 | 4.4278e+06 | 3.0659e+06 |
| p9-heldout-3 | B-1200 | 16 | 8 | FULL | CPU | 5 | 41 | 175.6 | 7.487 | 4.387 | 3.231 | 41.95 | 41 | 0 | 257 | 4.4524e+06 | 0 |
| p9-heldout-3 | B-1200 | 16 | 8 | ADAPT-b6 | CPU | 5 | 41 | 179.2 | 8.741 | 4.245 | 3.358 | 40.65 | 41 | 0 | 261 | 4.4524e+06 | 0 |
| p9-heldout-3 | B-1200 | 16 | 8 | ADAPT-b6 | CUDA | 5 | 41 | 173.6 | 6.263 | 3.84 | 3.242 | 40.09 | 41 | 0 | 261 | 4.4892e+06 | 3.0711e+06 |
