# Held-out movement realizations (41 frames each, existing geography)

Frozen before inspection; no retuning. Not held-out-city generalization. 41 correlated frames per run are not 41 samples.

| Family | Scene | Receivers | Method | Backend | n | Channel NMSE mean | Channel NMSE max | Missing path-frames total | Recall mean | FULL calls mean | Process s mean |
|---|---|---|---|---|---|---|---|---|---|---|---|
| p9-heldout-0 | dynamic-reflection | 3 | REFIT | CPU | 5 | 1.1317e-09 | 1.5276e-09 | 0 | 1 | 1 | 5.68 |
| p9-heldout-0 | dynamic-reflection | 3 | DISCOVER-b6 | CPU | 5 | 1.1317e-09 | 1.5276e-09 | 0 | 1 | 1 | 5.939 |
| p9-heldout-0 | dynamic-reflection | 3 | RR-b6 | CPU | 5 | 1.0472e-09 | 1.4152e-09 | 0 | 1 | 4 | 5.72 |
| p9-heldout-0 | dynamic-reflection | 3 | ADAPT-b6 | CPU | 5 | 1.0472e-09 | 1.4152e-09 | 0 | 1 | 4 | 5.031 |
| p9-heldout-0 | dynamic-reflection | 3 | ADAPT-b6 | CUDA | 5 | 1.0472e-09 | 1.4152e-09 | 0 | 1 | 4 | 6.129 |
| p9-heldout-1 | dynamic-obstruction | 1 | REFIT | CPU | 5 | 0.8561 | 0.8667 | 125 | 0.1439 | 1 | 4.933 |
| p9-heldout-1 | dynamic-obstruction | 1 | DISCOVER-b6 | CPU | 5 | 4.8285e-09 | 1.5818e-08 | 0 | 1 | 1 | 5.108 |
| p9-heldout-1 | dynamic-obstruction | 1 | RR-b6 | CPU | 5 | 4.3112e-09 | 1.4123e-08 | 0 | 1 | 4 | 5.282 |
| p9-heldout-1 | dynamic-obstruction | 1 | ADAPT-b6 | CPU | 5 | 4.3112e-09 | 1.4123e-08 | 0 | 1 | 4 | 5.224 |
| p9-heldout-1 | dynamic-obstruction | 1 | ADAPT-b6 | CUDA | 5 | 4.3112e-09 | 1.4123e-08 | 0 | 1 | 4 | 5.624 |
| p9-heldout-2 | B-300 | 3 | REFIT | CPU | 5 | 2.7722e-05 | 9.9092e-05 | 6 | 0.9962 | 1 | 7.487 |
| p9-heldout-2 | B-300 | 3 | DISCOVER-b6 | CPU | 5 | 6.6866e-06 | 1.6726e-05 | 4 | 0.9975 | 1 | 8.363 |
| p9-heldout-2 | B-300 | 3 | RR-b6 | CPU | 5 | 2.7721e-05 | 9.9091e-05 | 6 | 0.9962 | 4 | 8.762 |
| p9-heldout-2 | B-300 | 3 | ADAPT-b6 | CPU | 5 | 1.9531e-05 | 4.8829e-05 | 2 | 0.9987 | 4 | 8.981 |
| p9-heldout-2 | B-300 | 3 | ADAPT-b6 | CUDA | 5 | 1.9531e-05 | 4.8829e-05 | 2 | 0.9987 | 4 | 8.898 |
| p9-heldout-3 | B-1200 | 16 | ADAPT-b6 | CPU | 5 | 0 | 0 | 0 | 1 | 41 | 179.2 |
| p9-heldout-3 | B-1200 | 16 | ADAPT-b6 | CUDA | 5 | 0 | 0 | 0 | 1 | 41 | 173.6 |
