# Frozen experiment groups (overlapping membership)

Groups overlap deliberately; do not sum trial counts across groups. All listed trials are sealed and verified.

| Group | Research question | Completed trials | Frames | Families | Method/backend |
|---|---|---|---|---|---|
| E01 | Static stability: does REFIT reproduce FULL on unchanged geometry? | 6 | 102 | p9-static | FULL/CPU, REFIT/CPU |
| E02 | Moving-receiver EM accuracy: REFIT versus DISTANCE on identical supported paths | 33 | 561 | p9-physics-free, p9-physics-planar, p9-physics-urban | DISTANCE/CPU, FULL/CPU, REFIT/CPU |
| E03 | Dynamic obstruction, invalidation and restoration | 30 | 510 | p9-obstruction-0, p9-obstruction-1 | DISCOVER-filtered/CPU, FULL/CPU, REFIT/CPU |
| E04 | Newly available reflected-path discovery (exhaustive versus bounded) | 28 | 476 | p9-discovery-0, p9-discovery-1, p9-discovery-2 | DISCOVER-b1/CPU, DISCOVER-exhaustive/CPU, FULL/CPU, REFIT/CPU |
| E05 | Adaptive versus fixed-budget (round-robin) scheduling | 156 | 2652 | p5-heldout-urban-historical-reproduction, p5-urban-multi-historical-reproduction, p9-scheduling-0, p9-scheduling-1 | ADAPT-b1/CPU, ADAPT-b24/CPU, ADAPT-b6/CPU, ADAPT-b6/CUDA, ADAPT-no-age-b6/CPU, ADAPT-no-quality-b6/CPU, DISCOVER-b6/CPU, DISCOVER-b6/CUDA, FULL/CPU, REFIT/CPU, REFIT/CUDA, RR-b1/CPU, RR-b24/CPU, RR-b6/CPU, RR-b6/CUDA |
| E06 | Custom CUDA visibility versus optimized CPU (identical methods) | 315 | 7275 | p9-geometry-b1, p9-geometry-b2, p9-heldout-0, p9-heldout-1, p9-heldout-2, p9-heldout-3, p9-scale-r1, p9-scale-r16, p9-scale-r32, p9-scale-r4, p9-scale-r64, p9-scale-r8, p9-scheduling-0, p9-scheduling-1 | ADAPT-b1/CPU, ADAPT-b24/CPU, ADAPT-b6/CPU, ADAPT-b6/CUDA, ADAPT-no-age-b6/CPU, ADAPT-no-quality-b6/CPU, DISCOVER-b6/CPU, DISCOVER-b6/CUDA, FULL/CPU, REFIT/CPU, REFIT/CUDA, RR-b1/CPU, RR-b24/CPU, RR-b6/CPU, RR-b6/CUDA |
| E07 | Receiver-population scalability (B2, 8 vehicles, fixed total B6) | 30 | 150 | p9-scale-r1, p9-scale-r16, p9-scale-r32, p9-scale-r4, p9-scale-r64, p9-scale-r8 | ADAPT-b6/CPU, ADAPT-b6/CUDA, FULL/CPU |
| E08 | B1/B2 urban geometry scalability (matched central trajectories) | 30 | 270 | p9-geometry-b1, p9-geometry-b2 | ADAPT-b6/CPU, ADAPT-b6/CUDA, FULL/CPU |
| E09 | Ablations (ADAPT features, discovery search modes, coefficient model) | 241 | 4097 | p9-discovery-0, p9-discovery-1, p9-discovery-2, p9-obstruction-0, p9-obstruction-1, p9-physics-free, p9-physics-planar, p9-physics-urban, p9-scheduling-0, p9-scheduling-1 | ADAPT-b1/CPU, ADAPT-b24/CPU, ADAPT-b6/CPU, ADAPT-b6/CUDA, ADAPT-no-age-b6/CPU, ADAPT-no-quality-b6/CPU, DISCOVER-b1/CPU, DISCOVER-b6/CPU, DISCOVER-b6/CUDA, DISCOVER-exhaustive/CPU, DISCOVER-filtered/CPU, DISTANCE/CPU, FULL/CPU, REFIT/CPU, REFIT/CUDA, RR-b1/CPU, RR-b24/CPU, RR-b6/CPU, RR-b6/CUDA |
| E10 | Held-out movement/configuration realizations on existing geography | 105 | 4305 | p9-heldout-0, p9-heldout-1, p9-heldout-2, p9-heldout-3 | ADAPT-b6/CPU, ADAPT-b6/CUDA, DISCOVER-b6/CPU, FULL/CPU, REFIT/CPU, RR-b6/CPU |
