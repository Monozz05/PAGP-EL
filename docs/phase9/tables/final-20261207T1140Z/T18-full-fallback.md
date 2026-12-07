# FULL calls and recorded refresh reasons per family and method

Every FULL call is counted, including the initial solve. near_grazing_outside_verified_reuse_domain is the preserved cos(incidence)>=0.2 guard; it was not relaxed.

| Family | Method | Backend | Runs | Frames | FULL calls | FULL fraction | Reasons (counts over runs) |
|---|---|---|---|---|---|---|---|
| p5-heldout-urban-historical-reproduction | ADAPT-b6 | CPU | 1 | 17 | 2 | 0.1176 | initial_full_solve=1; quality_max_refresh_age=1 |
| p5-heldout-urban-historical-reproduction | RR-b6 | CPU | 1 | 17 | 2 | 0.1176 | initial_full_solve=1; quality_max_refresh_age=1 |
| p5-urban-multi-historical-reproduction | ADAPT-b6 | CPU | 1 | 17 | 2 | 0.1176 | initial_full_solve=1; quality_max_refresh_age=1 |
| p5-urban-multi-historical-reproduction | RR-b6 | CPU | 1 | 17 | 2 | 0.1176 | initial_full_solve=1; quality_max_refresh_age=1 |
| p9-discovery-0 | DISCOVER-b1 | CPU | 5 | 85 | 5 | 0.05882 | initial_full_solve=5 |
| p9-discovery-0 | DISCOVER-exhaustive | CPU | 5 | 85 | 5 | 0.05882 | initial_full_solve=5 |
| p9-discovery-0 | REFIT | CPU | 5 | 85 | 5 | 0.05882 | initial_full_solve=5 |
| p9-discovery-1 | DISCOVER-b1 | CPU | 1 | 17 | 1 | 0.05882 | initial_full_solve=1 |
| p9-discovery-1 | DISCOVER-exhaustive | CPU | 1 | 17 | 1 | 0.05882 | initial_full_solve=1 |
| p9-discovery-1 | REFIT | CPU | 1 | 17 | 1 | 0.05882 | initial_full_solve=1 |
| p9-discovery-2 | DISCOVER-b1 | CPU | 1 | 17 | 1 | 0.05882 | initial_full_solve=1 |
| p9-discovery-2 | DISCOVER-exhaustive | CPU | 1 | 17 | 1 | 0.05882 | initial_full_solve=1 |
| p9-discovery-2 | REFIT | CPU | 1 | 17 | 1 | 0.05882 | initial_full_solve=1 |
| p9-geometry-b1 | ADAPT-b6 | CPU | 5 | 45 | 45 | 1 | initial_full_solve=5; near_grazing_outside_verified_reuse_domain=40 |
| p9-geometry-b1 | ADAPT-b6 | CUDA | 5 | 45 | 45 | 1 | initial_full_solve=5; near_grazing_outside_verified_reuse_domain=40 |
| p9-geometry-b2 | ADAPT-b6 | CPU | 5 | 45 | 45 | 1 | initial_full_solve=5; near_grazing_outside_verified_reuse_domain=40 |
| p9-geometry-b2 | ADAPT-b6 | CUDA | 5 | 45 | 45 | 1 | initial_full_solve=5; near_grazing_outside_verified_reuse_domain=40 |
| p9-heldout-0 | ADAPT-b6 | CPU | 5 | 205 | 20 | 0.09756 | initial_full_solve=5; quality_max_refresh_age=15 |
| p9-heldout-0 | ADAPT-b6 | CUDA | 5 | 205 | 20 | 0.09756 | initial_full_solve=5; quality_max_refresh_age=15 |
| p9-heldout-0 | DISCOVER-b6 | CPU | 5 | 205 | 5 | 0.02439 | initial_full_solve=5 |
| p9-heldout-0 | REFIT | CPU | 5 | 205 | 5 | 0.02439 | initial_full_solve=5 |
| p9-heldout-0 | RR-b6 | CPU | 5 | 205 | 20 | 0.09756 | initial_full_solve=5; quality_max_refresh_age=15 |
| p9-heldout-1 | ADAPT-b6 | CPU | 5 | 205 | 20 | 0.09756 | initial_full_solve=5; quality_max_refresh_age=15 |
| p9-heldout-1 | ADAPT-b6 | CUDA | 5 | 205 | 20 | 0.09756 | initial_full_solve=5; quality_max_refresh_age=15 |
| p9-heldout-1 | DISCOVER-b6 | CPU | 5 | 205 | 5 | 0.02439 | initial_full_solve=5 |
| p9-heldout-1 | REFIT | CPU | 5 | 205 | 5 | 0.02439 | initial_full_solve=5 |
| p9-heldout-1 | RR-b6 | CPU | 5 | 205 | 20 | 0.09756 | initial_full_solve=5; quality_max_refresh_age=15 |
| p9-heldout-2 | ADAPT-b6 | CPU | 5 | 205 | 20 | 0.09756 | initial_full_solve=5; quality_max_refresh_age=15 |
| p9-heldout-2 | ADAPT-b6 | CUDA | 5 | 205 | 20 | 0.09756 | initial_full_solve=5; quality_max_refresh_age=15 |
| p9-heldout-2 | DISCOVER-b6 | CPU | 5 | 205 | 5 | 0.02439 | initial_full_solve=5 |
| p9-heldout-2 | REFIT | CPU | 5 | 205 | 5 | 0.02439 | initial_full_solve=5 |
| p9-heldout-2 | RR-b6 | CPU | 5 | 205 | 20 | 0.09756 | initial_full_solve=5; quality_max_refresh_age=15 |
| p9-heldout-3 | ADAPT-b6 | CPU | 5 | 205 | 205 | 1 | initial_full_solve=5; near_grazing_outside_verified_reuse_domain=200 |
| p9-heldout-3 | ADAPT-b6 | CUDA | 5 | 205 | 205 | 1 | initial_full_solve=5; near_grazing_outside_verified_reuse_domain=200 |
| p9-obstruction-0 | DISCOVER-filtered | CPU | 5 | 85 | 5 | 0.05882 | initial_full_solve=5 |
| p9-obstruction-0 | REFIT | CPU | 5 | 85 | 5 | 0.05882 | initial_full_solve=5 |
| p9-obstruction-1 | DISCOVER-filtered | CPU | 5 | 85 | 5 | 0.05882 | initial_full_solve=5 |
| p9-obstruction-1 | REFIT | CPU | 5 | 85 | 5 | 0.05882 | initial_full_solve=5 |
| p9-physics-free | DISTANCE | CPU | 1 | 17 | 1 | 0.05882 | initial_full_solve=1 |
| p9-physics-free | REFIT | CPU | 1 | 17 | 1 | 0.05882 | initial_full_solve=1 |
| p9-physics-planar | DISTANCE | CPU | 5 | 85 | 5 | 0.05882 | initial_full_solve=5 |
| p9-physics-planar | REFIT | CPU | 5 | 85 | 5 | 0.05882 | initial_full_solve=5 |
| p9-physics-urban | DISTANCE | CPU | 5 | 85 | 5 | 0.05882 | initial_full_solve=5 |
| p9-physics-urban | REFIT | CPU | 5 | 85 | 5 | 0.05882 | initial_full_solve=5 |
| p9-scale-r1 | ADAPT-b6 | CPU | 1 | 5 | 1 | 0.2 | initial_full_solve=1 |
| p9-scale-r1 | ADAPT-b6 | CUDA | 1 | 5 | 1 | 0.2 | initial_full_solve=1 |
| p9-scale-r16 | ADAPT-b6 | CPU | 5 | 25 | 25 | 1 | initial_full_solve=5; near_grazing_outside_verified_reuse_domain=20 |
| p9-scale-r16 | ADAPT-b6 | CUDA | 5 | 25 | 25 | 1 | initial_full_solve=5; near_grazing_outside_verified_reuse_domain=20 |
| p9-scale-r32 | ADAPT-b6 | CPU | 1 | 5 | 5 | 1 | initial_full_solve=1; near_grazing_outside_verified_reuse_domain=4 |
| p9-scale-r32 | ADAPT-b6 | CUDA | 1 | 5 | 5 | 1 | initial_full_solve=1; near_grazing_outside_verified_reuse_domain=4 |
| p9-scale-r4 | ADAPT-b6 | CPU | 1 | 5 | 5 | 1 | initial_full_solve=1; near_grazing_outside_verified_reuse_domain=4 |
| p9-scale-r4 | ADAPT-b6 | CUDA | 1 | 5 | 5 | 1 | initial_full_solve=1; near_grazing_outside_verified_reuse_domain=4 |
| p9-scale-r64 | ADAPT-b6 | CPU | 1 | 5 | 5 | 1 | initial_full_solve=1; near_grazing_outside_verified_reuse_domain=4 |
| p9-scale-r64 | ADAPT-b6 | CUDA | 1 | 5 | 5 | 1 | initial_full_solve=1; near_grazing_outside_verified_reuse_domain=4 |
| p9-scale-r8 | ADAPT-b6 | CPU | 1 | 5 | 5 | 1 | initial_full_solve=1; near_grazing_outside_verified_reuse_domain=4 |
| p9-scale-r8 | ADAPT-b6 | CUDA | 1 | 5 | 5 | 1 | initial_full_solve=1; near_grazing_outside_verified_reuse_domain=4 |
| p9-scheduling-0 | ADAPT-b1 | CPU | 5 | 85 | 10 | 0.1176 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-0 | ADAPT-b24 | CPU | 5 | 85 | 10 | 0.1176 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-0 | ADAPT-b6 | CPU | 5 | 85 | 10 | 0.1176 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-0 | ADAPT-b6 | CUDA | 5 | 85 | 10 | 0.1176 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-0 | ADAPT-no-age-b6 | CPU | 5 | 85 | 10 | 0.1176 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-0 | ADAPT-no-quality-b6 | CPU | 5 | 85 | 10 | 0.1176 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-0 | DISCOVER-b6 | CPU | 5 | 85 | 5 | 0.05882 | initial_full_solve=5 |
| p9-scheduling-0 | DISCOVER-b6 | CUDA | 5 | 85 | 5 | 0.05882 | initial_full_solve=5 |
| p9-scheduling-0 | REFIT | CPU | 5 | 85 | 5 | 0.05882 | initial_full_solve=5 |
| p9-scheduling-0 | REFIT | CUDA | 5 | 85 | 5 | 0.05882 | initial_full_solve=5 |
| p9-scheduling-0 | RR-b1 | CPU | 5 | 85 | 10 | 0.1176 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-0 | RR-b24 | CPU | 5 | 85 | 10 | 0.1176 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-0 | RR-b6 | CPU | 5 | 85 | 10 | 0.1176 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-0 | RR-b6 | CUDA | 5 | 85 | 10 | 0.1176 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-1 | ADAPT-b1 | CPU | 5 | 85 | 10 | 0.1176 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-1 | ADAPT-b24 | CPU | 5 | 85 | 10 | 0.1176 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-1 | ADAPT-b6 | CPU | 5 | 85 | 10 | 0.1176 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-1 | ADAPT-b6 | CUDA | 5 | 85 | 10 | 0.1176 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-1 | ADAPT-no-age-b6 | CPU | 5 | 85 | 10 | 0.1176 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-1 | ADAPT-no-quality-b6 | CPU | 5 | 85 | 10 | 0.1176 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-1 | DISCOVER-b6 | CPU | 5 | 85 | 5 | 0.05882 | initial_full_solve=5 |
| p9-scheduling-1 | DISCOVER-b6 | CUDA | 5 | 85 | 5 | 0.05882 | initial_full_solve=5 |
| p9-scheduling-1 | REFIT | CPU | 5 | 85 | 5 | 0.05882 | initial_full_solve=5 |
| p9-scheduling-1 | REFIT | CUDA | 5 | 85 | 5 | 0.05882 | initial_full_solve=5 |
| p9-scheduling-1 | RR-b1 | CPU | 5 | 85 | 10 | 0.1176 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-1 | RR-b24 | CPU | 5 | 85 | 10 | 0.1176 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-1 | RR-b6 | CPU | 5 | 85 | 10 | 0.1176 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-1 | RR-b6 | CUDA | 5 | 85 | 10 | 0.1176 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-static | REFIT | CPU | 3 | 51 | 3 | 0.05882 | initial_full_solve=3 |
