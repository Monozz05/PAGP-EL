# Auxiliary HOLD-4 (channel-only) versus paired FULL

HOLD-4 holds the previous FULL channel for 3 of every 4 frames. No path geometry, recall or reflection metrics exist for it. Process time comes from an independent Sionna session.

| Realization | Frames | HOLD-4 channel NMSE | FULL calls | Process s | Initialization s | Paired FULL process s | FULL calls (FULL run) | REFIT NMSE (same realization) | RR-b6 NMSE | ADAPT-b6 NMSE |
|---|---|---|---|---|---|---|---|---|---|---|
| p9-physics-planar-0 | 17 | 1.954 | 5 | 5.282 | 3.511 | 4.071 | 17 | 3.2906e-09 | undefined | undefined |
| p9-physics-planar-1 | 17 | 1.677 | 5 | 5.408 | 3.659 | 4.002 | 17 | 4.3830e-09 | undefined | undefined |
| p9-physics-planar-2 | 17 | 2.024 | 5 | 5.324 | 3.542 | 4.698 | 17 | 6.0545e-09 | undefined | undefined |
| p9-physics-planar-3 | 17 | 0.2432 | 5 | 4.792 | 2.835 | 4.672 | 17 | 1.9539e-09 | undefined | undefined |
| p9-physics-planar-4 | 17 | 1.747 | 5 | 4.608 | 2.912 | 4.681 | 17 | 4.4674e-09 | undefined | undefined |
| p9-scheduling-1-0 | 17 | 0.7376 | 5 | 7.776 | 5.106 | 9.086 | 17 | 0.001018 | 1.6663e-04 | 1.6663e-04 |
| p9-scheduling-1-1 | 17 | 0.7262 | 5 | 7.365 | 4.646 | 9.021 | 17 | 0.001232 | 1.7622e-04 | 0.001054 |
| p9-scheduling-1-2 | 17 | 0.7409 | 5 | 7.106 | 4.404 | 9.175 | 17 | 0.001448 | 1.1235e-08 | 5.3678e-04 |
| p9-scheduling-1-3 | 17 | 0.6549 | 5 | 7.081 | 4.379 | 9.051 | 17 | 0.001262 | 3.5547e-04 | 3.5547e-04 |
| p9-scheduling-1-4 | 17 | 0.6962 | 5 | 7.329 | 4.587 | 9.122 | 17 | 0.001204 | 3.3884e-04 | 3.3884e-04 |
