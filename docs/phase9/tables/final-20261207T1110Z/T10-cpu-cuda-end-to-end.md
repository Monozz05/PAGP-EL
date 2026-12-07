# Same-method CPU/CUDA pairs: complete-process time

All 80 pairs (1640 frames) checked; pairs with any scientific-output mismatch: 0. Zero-custom-work pairs get no speedup ratio. Workstation not isolated.

| Family | Method | Receivers | Pairs | Custom-kernel frames | Zero-work pairs | CPU mean s | CUDA mean s | CPU/CUDA geo-mean (work pairs) | Boot. 2.5% | Boot. 97.5% |
|---|---|---|---|---|---|---|---|---|---|---|
| p9-geometry-b1 | ADAPT-b6 | 4 | 5 | 40 | 0 | 7.565 | 7.955 | 0.9526 | 0.8864 | 1.018 |
| p9-geometry-b2 | ADAPT-b6 | 4 | 5 | 40 | 0 | 50.82 | 54.07 | 0.9439 | 0.8692 | 0.9937 |
| p9-heldout-0 | ADAPT-b6 | 3 | 5 | 185 | 0 | 5.031 | 6.129 | 0.8325 | 0.7262 | 0.9567 |
| p9-heldout-1 | ADAPT-b6 | 1 | 5 | 185 | 0 | 5.224 | 5.624 | 0.9308 | 0.8718 | 0.9821 |
| p9-heldout-2 | ADAPT-b6 | 3 | 5 | 185 | 0 | 8.981 | 8.898 | 1.007 | 0.9233 | 1.103 |
| p9-heldout-3 | ADAPT-b6 | 16 | 5 | 200 | 0 | 179.2 | 173.6 | 1.032 | 0.9968 | 1.068 |
| p9-scale-r1 | ADAPT-b6 | 1 | 1 | 4 | 0 | 39.81 | 41.62 | 0.9566 | undefined | undefined |
| p9-scale-r16 | ADAPT-b6 | 16 | 5 | 20 | 0 | 45.46 | 45.04 | 1.009 | 0.9838 | 1.037 |
| p9-scale-r32 | ADAPT-b6 | 32 | 1 | 4 | 0 | 45.03 | 46.04 | 0.978 | undefined | undefined |
| p9-scale-r4 | ADAPT-b6 | 4 | 1 | 4 | 0 | 50.27 | 52.14 | 0.9641 | undefined | undefined |
| p9-scale-r64 | ADAPT-b6 | 64 | 1 | 4 | 0 | 46.95 | 52.09 | 0.9014 | undefined | undefined |
| p9-scale-r8 | ADAPT-b6 | 8 | 1 | 4 | 0 | 43.84 | 48.37 | 0.9063 | undefined | undefined |
| p9-scheduling-0 | ADAPT-b6 | 3 | 5 | 75 | 0 | 5.196 | 6.217 | 0.8294 | 0.7023 | 0.955 |
| p9-scheduling-0 | DISCOVER-b6 | 3 | 5 | 80 | 0 | 4.779 | 5.673 | 0.8354 | 0.7762 | 0.9187 |
| p9-scheduling-0 | REFIT | 3 | 5 | 80 | 0 | 4.553 | 5.484 | 0.8306 | 0.7992 | 0.8633 |
| p9-scheduling-0 | RR-b6 | 3 | 5 | 75 | 0 | 4.522 | 5.45 | 0.8393 | 0.683 | 0.9913 |
| p9-scheduling-1 | ADAPT-b6 | 3 | 5 | 75 | 0 | 7.185 | 7.688 | 0.935 | 0.8982 | 0.9612 |
| p9-scheduling-1 | DISCOVER-b6 | 3 | 5 | 80 | 0 | 6.911 | 7.516 | 0.9196 | 0.8987 | 0.9463 |
| p9-scheduling-1 | REFIT | 3 | 5 | 80 | 0 | 7.324 | 7.192 | 1.006 | 0.9418 | 1.127 |
| p9-scheduling-1 | RR-b6 | 3 | 5 | 75 | 0 | 6.999 | 8.307 | 0.8465 | 0.7874 | 0.91 |
